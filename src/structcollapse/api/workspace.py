"""Rute API ruang kerja proyek: keputusan, checklist, revisi, berbagi, ringkasan.

Semua data ruang kerja hanya dapat diubah/dibaca pemilik proyek yang sedang
masuk. Proyek anonim Fase 1 tetap dapat dibaca profilnya, tetapi penyimpanan
ruang kerja memerlukan akun agar kepemilikan dan riwayat revisi jelas. Tautan
berbagi hanya memberi akses baca-saja ke ringkasan proyek.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from structcollapse import DISCLAIMER_ID
from structcollapse.api.auth import current_user_id
from structcollapse.api.dexter import ProjectIn, ProjectOut, _project_out
from structcollapse.api.ratelimit import periksa_batas
from structcollapse.assessment.project import ProjectInput, validate_project
from structcollapse.estimate.estimate import PERKIRAAN_AWAL, estimate_material
from structcollapse.estimate.prices import DEFAULT_PRICES
from structcollapse.estimate.uncertainty import susun_rab_skenario
from structcollapse.report.summary import (
    buat_lembar_diskusi_markdown,
    buat_ringkasan_markdown,
)
from structcollapse.storage.db import (
    WorkspaceRevisionRecord,
    WorkspaceStateRecord,
    ambil_tautan_bagikan,
    baca_ruang_kerja,
    buat_tautan_bagikan,
    cabut_tautan_bagikan,
    daftar_revisi_ruang_kerja,
    daftar_tautan_bagikan,
    get_project,
    get_project_with_owner,
    is_project_demo,
    pulihkan_revisi_ruang_kerja,
    save_project,
    simpan_ruang_kerja,
)

router = APIRouter(prefix="/api", tags=["ruang-kerja"])

_BATAS_PARAMETER = 50_000
_BATAS_REVISI_TAMPIL = 50

_DATA_HILANG_DISKUSI = (
    "Data uji tanah (sondir/CPT, boring/SPT, muka air tanah) dan status bahaya dari sumber resmi.",
    "Perhitungan beban, kombinasi beban, dan parameter gempa yang berlaku.",
    "Hasil analisis struktur terverifikasi beserta gaya dalam elemen; hasil ini "
    "tidak disimpan di ruang kerja.",
    "Survei harga wilayah, sumber, dan tanggal yang berlaku untuk RAB.",
)


class _StrictModel(BaseModel):
    """Model dasar yang menolak field tak dikenal dan angka tak hingga."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class KeputusanIn(_StrictModel):
    """Satu keputusan pengguna atas usulan/temuan."""

    id: str = Field(min_length=1, max_length=120)
    judul: str = Field(min_length=1, max_length=300)
    keputusan: str = Field(min_length=1, max_length=500)
    alasan: str = Field(default="", max_length=1000)
    status: Literal["diterapkan", "ditolak", "catatan"] = "catatan"


class TahapIn(_StrictModel):
    """Satu butir checklist tahap proyek."""

    kode: str = Field(min_length=1, max_length=40)
    label: str = Field(min_length=1, max_length=200)
    selesai: bool = False
    catatan: str = Field(default="", max_length=500)


def _validasi_parameter(value: dict[str, Any]) -> dict[str, Any]:
    try:
        teks = json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    except (TypeError, ValueError) as exc:
        raise ValueError("parameters harus JSON yang valid tanpa NaN/Infinity.") from exc
    if len(teks.encode("utf-8")) > _BATAS_PARAMETER:
        raise ValueError("parameters terlalu besar; maksimal 50 KB.")
    return value


class RuangKerjaData(_StrictModel):
    """Isi ruang kerja yang dapat disimpan/diekspor."""

    decisions: list[KeputusanIn] = Field(default_factory=list, max_length=100)
    timeline: list[TahapIn] = Field(default_factory=list, max_length=50)
    parameters: dict[str, Any] = Field(default_factory=dict)

    @field_validator("parameters")
    @classmethod
    def _cek_parameters(cls, value: dict[str, Any]) -> dict[str, Any]:
        return _validasi_parameter(value)


class RuangKerjaIn(RuangKerjaData):
    """Permintaan simpan ruang kerja beserta catatan revisi opsional."""

    catatan: str = Field(default="", max_length=500)


class RuangKerjaOut(_StrictModel):
    """Keadaan ruang kerja proyek."""

    project_id: int
    decisions: list[KeputusanIn]
    timeline: list[TahapIn]
    parameters: dict[str, Any]
    updated_at: datetime | None
    nomor_revisi: int
    tersimpan: bool
    label: str = PERKIRAAN_AWAL


class RevisiRuangKerjaOut(_StrictModel):
    """Snapshot satu revisi ruang kerja."""

    nomor: int
    catatan: str
    dibuat_pada: datetime
    decisions: list[KeputusanIn]
    timeline: list[TahapIn]
    parameters: dict[str, Any]


class TautanBagikanOut(_StrictModel):
    """Tautan baca-saja milik pemilik proyek."""

    id: int
    token: str
    tautan: str
    aktif: bool
    dibuat_pada: datetime
    dicabut_pada: datetime | None


class ProyekPublikOut(_StrictModel):
    """Data proyek yang aman ditampilkan lewat tautan baca-saja."""

    id: int
    nama: str
    fungsi: str
    provinsi: str
    kabupaten: str
    luas_m2: float
    jumlah_lantai: int
    tinggi_lantai_m: float
    sistem_struktur: str
    catatan: str


class BagikanPublikOut(_StrictModel):
    """Isi baca-saja sebuah tautan berbagi."""

    proyek: ProyekPublikOut
    ruang_kerja: RuangKerjaOut
    ringkasan_markdown: str
    diskusi_markdown: str
    dibuat_pada: datetime
    label: str = PERKIRAAN_AWAL
    disclaimer: str = DISCLAIMER_ID


class ProyekEksporOut(_StrictModel):
    """Berkas JSON ekspor proyek (format berversi)."""

    format: Literal["dexter-proyek"] = "dexter-proyek"
    versi: Literal[1] = 1
    diekspor_pada: datetime
    proyek: ProjectIn
    ruang_kerja: RuangKerjaData


class ProyekImporIn(_StrictModel):
    """Berkas JSON impor proyek (format berversi).

    ``diekspor_pada`` boleh ada agar berkas hasil ekspor dapat diimpor ulang
    apa adanya; nilainya tidak dipakai untuk mengubah data proyek.
    """

    format: Literal["dexter-proyek"] = "dexter-proyek"
    versi: Literal[1] = 1
    diekspor_pada: datetime | None = None
    proyek: ProjectIn
    ruang_kerja: RuangKerjaData | None = None


class RingkasanOut(_StrictModel):
    """Ringkasan keputusan proyek dalam bentuk JSON terstruktur."""

    project_id: int
    nama: str
    decisions: list[KeputusanIn]
    timeline: list[TahapIn]
    parameters: dict[str, Any]
    jumlah_revisi: int
    updated_at: datetime | None
    peringatan: list[str]
    data_hilang: list[str]
    label: str = PERKIRAAN_AWAL
    disclaimer: str = DISCLAIMER_ID


def _wajib_masuk(request: Request) -> int:
    user_id = current_user_id(request)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Silakan masuk terlebih dahulu.")
    return user_id


def _proyek_terbaca(request: Request, project_id: int) -> tuple[ProjectInput, int | None]:
    """Baca proyek dengan aturan kepemilikan yang sama seperti rute proyek."""
    record = get_project_with_owner(request.app.state.engine, project_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Proyek tidak ditemukan.")
    project, owner_id = record
    if owner_id is None:
        return project, None
    user_id = current_user_id(request)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Silakan masuk terlebih dahulu.")
    if user_id != owner_id:
        raise HTTPException(status_code=404, detail="Proyek tidak ditemukan.")
    return project, owner_id


def _wajib_proyek_milik(request: Request, project_id: int) -> tuple[int, ProjectInput]:
    """Pastikan pengguna masuk adalah pemilik proyek; selain itu 401/404."""
    user_id = _wajib_masuk(request)
    record = get_project_with_owner(request.app.state.engine, project_id)
    if record is None or record[1] != user_id:
        raise HTTPException(status_code=404, detail="Proyek tidak ditemukan.")
    return user_id, record[0]


def _keputusan_valid(items: list[dict[str, Any]]) -> list[KeputusanIn]:
    hasil: list[KeputusanIn] = []
    for item in items:
        try:
            hasil.append(KeputusanIn.model_validate(item))
        except ValidationError:
            continue
    return hasil


def _tahap_valid(items: list[dict[str, Any]]) -> list[TahapIn]:
    hasil: list[TahapIn] = []
    for item in items:
        try:
            hasil.append(TahapIn.model_validate(item))
        except ValidationError:
            continue
    return hasil


def _ruang_kerja_out(
    project_id: int,
    state: WorkspaceStateRecord | None,
) -> RuangKerjaOut:
    if state is None:
        return RuangKerjaOut(
            project_id=project_id,
            decisions=[],
            timeline=[],
            parameters={},
            updated_at=None,
            nomor_revisi=0,
            tersimpan=False,
        )
    return RuangKerjaOut(
        project_id=project_id,
        decisions=_keputusan_valid(state.decisions),
        timeline=_tahap_valid(state.timeline),
        parameters=state.parameters,
        updated_at=state.updated_at,
        nomor_revisi=state.nomor_revisi,
        tersimpan=True,
    )


def _revisi_out(record: WorkspaceRevisionRecord) -> RevisiRuangKerjaOut:
    return RevisiRuangKerjaOut(
        nomor=record.nomor,
        catatan=record.catatan,
        dibuat_pada=record.dibuat_pada,
        decisions=_keputusan_valid(record.decisions),
        timeline=_tahap_valid(record.timeline),
        parameters=record.parameters,
    )


def _tautan_out(record: Any) -> TautanBagikanOut:
    return TautanBagikanOut(
        id=record.id,
        token=record.token,
        tautan=f"/bagikan/{record.token}",
        aktif=record.dicabut_pada is None,
        dibuat_pada=record.dibuat_pada,
        dicabut_pada=record.dicabut_pada,
    )


def _peringatan_proyek(project: ProjectInput) -> list[str]:
    try:
        lines = estimate_material(project.luas_m2, project.jumlah_lantai)
        hasil = susun_rab_skenario(lines, list(DEFAULT_PRICES), variasi_persen=10.0)
    except ValueError:  # pragma: no cover - proyek tervalidasi
        return []
    return list(hasil.peringatan)


def _data_ringkasan(
    engine: Any,
    project_id: int,
    project: ProjectInput,
    owner_id: int | None,
) -> tuple[
    list[KeputusanIn],
    list[TahapIn],
    dict[str, Any],
    int,
    datetime | None,
    list[str],
]:
    state = baca_ruang_kerja(engine, project_id) if owner_id is not None else None
    decisions = _keputusan_valid(state.decisions) if state is not None else []
    timeline = _tahap_valid(state.timeline) if state is not None else []
    parameters = state.parameters if state is not None else {}
    jumlah_revisi = state.nomor_revisi if state is not None else 0
    updated_at = state.updated_at if state is not None else None
    peringatan = _peringatan_proyek(project)
    return decisions, timeline, parameters, jumlah_revisi, updated_at, peringatan


def _markdown_ringkasan(
    *,
    project: ProjectInput,
    decisions: list[KeputusanIn],
    timeline: list[TahapIn],
    parameters: dict[str, Any],
    jumlah_revisi: int,
    updated_at: datetime | None,
    peringatan: list[str],
) -> str:
    return buat_ringkasan_markdown(
        project=project,
        decisions=[item.model_dump() for item in decisions],
        timeline=[item.model_dump() for item in timeline],
        parameters=parameters,
        jumlah_revisi=jumlah_revisi,
        updated_at=updated_at.isoformat() if updated_at is not None else None,
        peringatan=peringatan,
    )


def _markdown_diskusi(
    project: ProjectInput,
    decisions: list[KeputusanIn],
    timeline: list[TahapIn],
    parameters: dict[str, Any],
    peringatan: list[str],
) -> str:
    return buat_lembar_diskusi_markdown(
        project=project,
        decisions=[item.model_dump() for item in decisions],
        timeline=[item.model_dump() for item in timeline],
        parameters=parameters,
        data_hilang=_DATA_HILANG_DISKUSI,
        peringatan=peringatan,
    )


@router.get("/proyek/{project_id}/ruang-kerja", response_model=RuangKerjaOut)
def get_ruang_kerja(project_id: int, request: Request) -> RuangKerjaOut:
    """Baca ruang kerja proyek milik pengguna; mengembalikan kosong bila belum ada."""
    _wajib_proyek_milik(request, project_id)
    state = baca_ruang_kerja(request.app.state.engine, project_id)
    return _ruang_kerja_out(project_id, state)


@router.put("/proyek/{project_id}/ruang-kerja", response_model=RuangKerjaOut)
def put_ruang_kerja(
    project_id: int,
    payload: RuangKerjaIn,
    request: Request,
) -> RuangKerjaOut:
    """Simpan keputusan, checklist, dan parameter; buat revisi bila berubah."""
    user_id, _ = _wajib_proyek_milik(request, project_id)
    state, _ = simpan_ruang_kerja(
        request.app.state.engine,
        project_id,
        user_id,
        decisions=[item.model_dump() for item in payload.decisions],
        timeline=[item.model_dump() for item in payload.timeline],
        parameters=payload.parameters,
        catatan=payload.catatan,
    )
    return _ruang_kerja_out(project_id, state)


@router.get(
    "/proyek/{project_id}/ruang-kerja/revisi",
    response_model=list[RevisiRuangKerjaOut],
)
def get_revisi_ruang_kerja(
    project_id: int,
    request: Request,
) -> list[RevisiRuangKerjaOut]:
    """Daftar revisi ruang kerja, terbaru lebih dulu (maksimal 50)."""
    _wajib_proyek_milik(request, project_id)
    records = daftar_revisi_ruang_kerja(request.app.state.engine, project_id)
    return [_revisi_out(item) for item in records[:_BATAS_REVISI_TAMPIL]]


@router.post(
    "/proyek/{project_id}/ruang-kerja/revisi/{nomor}/pulihkan",
    response_model=RuangKerjaOut,
)
def post_pulihkan_revisi(
    project_id: int,
    nomor: int,
    request: Request,
) -> RuangKerjaOut:
    """Pulihkan snapshot revisi sebagai keadaan baru (riwayat tidak dihapus)."""
    user_id, _ = _wajib_proyek_milik(request, project_id)
    hasil = pulihkan_revisi_ruang_kerja(request.app.state.engine, project_id, user_id, nomor)
    if hasil is None:
        raise HTTPException(status_code=404, detail="Revisi ruang kerja tidak ditemukan.")
    state, _ = hasil
    return _ruang_kerja_out(project_id, state)


@router.post("/proyek/{project_id}/bagikan", response_model=TautanBagikanOut, status_code=201)
def post_bagikan(project_id: int, request: Request) -> TautanBagikanOut:
    """Buat tautan baca-saja baru untuk proyek milik pengguna."""
    user_id, _ = _wajib_proyek_milik(request, project_id)
    periksa_batas(request, "bagikan", 120, 60.0)
    record = buat_tautan_bagikan(request.app.state.engine, project_id, user_id)
    return _tautan_out(record)


@router.get("/proyek/{project_id}/bagikan", response_model=list[TautanBagikanOut])
def get_daftar_bagikan(project_id: int, request: Request) -> list[TautanBagikanOut]:
    """Daftar tautan berbagi proyek milik pengguna, terbaru dulu."""
    user_id, _ = _wajib_proyek_milik(request, project_id)
    records = daftar_tautan_bagikan(request.app.state.engine, project_id, user_id=user_id)
    return [_tautan_out(item) for item in records]


@router.delete("/proyek/{project_id}/bagikan/{share_id}", status_code=204)
def delete_bagikan(project_id: int, share_id: int, request: Request) -> Response:
    """Cabut satu tautan berbagi milik pengguna."""
    user_id, _ = _wajib_proyek_milik(request, project_id)
    if not cabut_tautan_bagikan(request.app.state.engine, project_id, share_id, user_id):
        raise HTTPException(status_code=404, detail="Tautan bagikan tidak ditemukan.")
    return Response(status_code=204)


@router.get("/bagikan/{token}", response_model=BagikanPublikOut)
def get_bagikan_publik(token: str, request: Request) -> BagikanPublikOut:
    """Baca ringkasan proyek lewat tautan baca-saja yang masih aktif."""
    engine = request.app.state.engine
    share = ambil_tautan_bagikan(engine, token)
    if share is None:
        raise HTTPException(
            status_code=404,
            detail="Tautan bagikan tidak ditemukan atau sudah dicabut.",
        )
    project = get_project(engine, share.project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Proyek untuk tautan ini tidak ditemukan.")
    decisions, timeline, parameters, jumlah_revisi, updated_at, peringatan = _data_ringkasan(
        engine, share.project_id, project, share.user_id
    )
    state = baca_ruang_kerja(engine, share.project_id)
    return BagikanPublikOut(
        proyek=ProyekPublikOut(
            id=share.project_id,
            nama=project.nama,
            fungsi=project.fungsi,
            provinsi=project.provinsi,
            kabupaten=project.kabupaten,
            luas_m2=project.luas_m2,
            jumlah_lantai=project.jumlah_lantai,
            tinggi_lantai_m=project.tinggi_lantai_m,
            sistem_struktur=project.sistem_struktur,
            catatan=project.catatan,
        ),
        ruang_kerja=_ruang_kerja_out(share.project_id, state),
        ringkasan_markdown=_markdown_ringkasan(
            project=project,
            decisions=decisions,
            timeline=timeline,
            parameters=parameters,
            jumlah_revisi=jumlah_revisi,
            updated_at=updated_at,
            peringatan=peringatan,
        ),
        diskusi_markdown=_markdown_diskusi(project, decisions, timeline, parameters, peringatan),
        dibuat_pada=share.dibuat_pada,
    )


@router.get("/proyek/{project_id}/ekspor", response_model=ProyekEksporOut)
def ekspor_proyek(project_id: int, request: Request, response: Response) -> ProyekEksporOut:
    """Ekspor proyek dan ruang kerjanya sebagai JSON berversi."""
    project, owner_id = _proyek_terbaca(request, project_id)
    engine = request.app.state.engine
    if is_project_demo(engine, project_id):
        raise HTTPException(
            status_code=400,
            detail="Proyek bertanda data contoh tidak dapat diekspor sebagai proyek asli.",
        )
    decisions, timeline, parameters, _, _, _ = _data_ringkasan(
        engine, project_id, project, owner_id
    )
    response.headers["Content-Disposition"] = (
        f'attachment; filename="proyek-dexter-{project_id}.json"'
    )
    return ProyekEksporOut(
        diekspor_pada=datetime.now(timezone.utc),  # noqa: UP017
        proyek=ProjectIn(
            nama=project.nama,
            fungsi=project.fungsi,
            provinsi=project.provinsi,
            kabupaten=project.kabupaten,
            luas_m2=project.luas_m2,
            jumlah_lantai=project.jumlah_lantai,
            tinggi_lantai_m=project.tinggi_lantai_m,
            sistem_struktur=project.sistem_struktur,
            catatan=project.catatan,
        ),
        ruang_kerja=RuangKerjaData(
            decisions=decisions,
            timeline=timeline,
            parameters=parameters,
        ),
    )


@router.post("/proyek/impor", response_model=ProjectOut, status_code=201)
def impor_proyek(payload: ProyekImporIn, request: Request) -> ProjectOut:
    """Impor proyek dari JSON ekspor sebagai proyek baru milik pengguna."""
    user_id = _wajib_masuk(request)
    periksa_batas(request, "impor", 30, 60.0)
    try:
        project = validate_project(payload.proyek.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    engine = request.app.state.engine
    project_id = save_project(engine, project, user_id=user_id)
    if payload.ruang_kerja is not None:
        simpan_ruang_kerja(
            engine,
            project_id,
            user_id,
            decisions=[item.model_dump() for item in payload.ruang_kerja.decisions],
            timeline=[item.model_dump() for item in payload.ruang_kerja.timeline],
            parameters=payload.ruang_kerja.parameters,
            catatan="Impor proyek",
        )
    return _project_out(project_id, project)


@router.get("/proyek/{project_id}/ringkasan", response_model=RingkasanOut)
def get_ringkasan(project_id: int, request: Request) -> RingkasanOut:
    """Ringkasan keputusan proyek dalam JSON."""
    project, owner_id = _proyek_terbaca(request, project_id)
    decisions, timeline, parameters, jumlah_revisi, updated_at, peringatan = _data_ringkasan(
        request.app.state.engine, project_id, project, owner_id
    )
    return RingkasanOut(
        project_id=project_id,
        nama=project.nama,
        decisions=decisions,
        timeline=timeline,
        parameters=parameters,
        jumlah_revisi=jumlah_revisi,
        updated_at=updated_at,
        peringatan=peringatan,
        data_hilang=list(_DATA_HILANG_DISKUSI),
    )


@router.get("/proyek/{project_id}/ringkasan.md")
def get_ringkasan_markdown(project_id: int, request: Request) -> Response:
    """Unduh ringkasan keputusan proyek dalam Markdown."""
    project, owner_id = _proyek_terbaca(request, project_id)
    decisions, timeline, parameters, jumlah_revisi, updated_at, peringatan = _data_ringkasan(
        request.app.state.engine, project_id, project, owner_id
    )
    teks = _markdown_ringkasan(
        project=project,
        decisions=decisions,
        timeline=timeline,
        parameters=parameters,
        jumlah_revisi=jumlah_revisi,
        updated_at=updated_at,
        peringatan=peringatan,
    )
    return Response(
        content=teks,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="ringkasan-proyek-{project_id}.md"'},
    )


@router.get("/proyek/{project_id}/diskusi.md")
def get_lembar_diskusi(project_id: int, request: Request) -> Response:
    """Unduh lembar diskusi insinyur dalam Markdown."""
    project, owner_id = _proyek_terbaca(request, project_id)
    decisions, timeline, parameters, _, _, peringatan = _data_ringkasan(
        request.app.state.engine, project_id, project, owner_id
    )
    teks = _markdown_diskusi(project, decisions, timeline, parameters, peringatan)
    return Response(
        content=teks,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="diskusi-insinyur-{project_id}.md"'},
    )


__all__ = ["router"]
