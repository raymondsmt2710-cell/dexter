"""Rute API kawasan multi-unit: data tapak, unit, zona, koneksi, peta, ekspor.

Semua endpoint kawasan wajib login (401) dan hanya dapat diakses pemiliknya
(404 untuk id pengguna lain). Setiap unit tetap proyek Dexter biasa; modul ini
hanya mengelola wadah kawasan, zona, koneksi antarzona, dan ringkasan agregat
yang selalu berlabel perkiraan awal dengan harga contoh bawaan.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from structcollapse import DISCLAIMER_ID
from structcollapse.api.auth import current_user_id
from structcollapse.api.dexter import ProjectIn, ProjectOut, _project_out
from structcollapse.api.ratelimit import periksa_batas
from structcollapse.api.workspace import KeputusanIn, RuangKerjaData, TahapIn
from structcollapse.assessment.kawasan import (
    KawasanInput,
    ZonaInput,
    ZonaKoneksiInput,
    validate_kawasan,
    validate_zona,
    validate_zona_koneksi,
)
from structcollapse.assessment.project import ProjectInput, validate_project
from structcollapse.estimate.estimate import PERKIRAAN_AWAL
from structcollapse.report.kawasan import (
    RingkasanKawasan,
    RingkasanZona,
    buat_ringkasan_kawasan_markdown,
    gambar_peta_kawasan_svg,
    hitung_ringkasan_kawasan,
    hitung_ringkasan_per_zona,
)
from structcollapse.storage.db import (
    KawasanRecord,
    ProjectMeta,
    ZonaKoneksiRecord,
    baca_ruang_kerja,
    delete_kawasan,
    delete_koneksi,
    delete_zona,
    get_kawasan,
    get_project_meta,
    get_zona,
    list_kawasan_by_user,
    list_koneksi_by_kawasan,
    list_projects_meta_by_kawasan,
    list_zona_by_kawasan,
    save_kawasan,
    save_koneksi,
    save_project,
    save_zona,
    set_project_kawasan,
    set_project_zona,
    simpan_ruang_kerja,
    update_kawasan,
    update_zona,
)

router = APIRouter(prefix="/api", tags=["kawasan"])

_BATAS_UNIT = 200
_BATAS_ZONA = 100


class _StrictModel(BaseModel):
    """Model dasar yang menolak field tak dikenal dan angka tak hingga."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class KawasanIn(_StrictModel):
    """Permintaan pembuatan/ubah kawasan."""

    nama: str
    jenis: str
    alamat: str = ""
    provinsi: str
    kabupaten: str
    luas_tanah_m2: float | None = None
    catatan: str = ""


class ZonaIn(_StrictModel):
    """Permintaan pembuatan/ubah zona."""

    nama: str
    jenis: str
    luas_m2: float | None = None
    posisi_x: float | None = None
    posisi_y: float | None = None
    catatan: str = ""


class KoneksiIn(_StrictModel):
    """Permintaan pembuatan koneksi antarzona."""

    zona_a: int
    zona_b: int
    jenis: str
    catatan: str = ""


class OkOut(_StrictModel):
    """Respons operasi sederhana."""

    ok: bool = True


class ZonaOut(_StrictModel):
    """Zona kawasan beserta agregat unit di dalamnya."""

    id: int
    kawasan_id: int
    nama: str
    jenis: str
    luas_m2: float | None
    posisi_x: float | None
    posisi_y: float | None
    catatan: str
    jumlah_unit: int
    luas_lantai_m2: float
    perkiraan_rab: float


class KoneksiOut(_StrictModel):
    """Koneksi/adjacency antarzona."""

    id: int
    zona_a: int
    zona_b: int
    jenis: str
    catatan: str


class UnitRingkasOut(_StrictModel):
    """Satu unit bangunan di dalam kawasan."""

    id: int
    nama: str
    fungsi: str
    provinsi: str
    kabupaten: str
    luas_m2: float
    jumlah_lantai: int
    luas_lantai_m2: float
    perkiraan_rab: float
    zona_id: int | None = None
    zona_nama: str | None = None


class KawasanSummaryOut(_StrictModel):
    """Ringkasan kawasan untuk daftar kawasan milik pengguna."""

    id: int
    nama: str
    jenis: str
    alamat: str
    provinsi: str
    kabupaten: str
    luas_tanah_m2: float | None
    catatan: str
    dibuat_pada: datetime
    diperbarui_pada: datetime
    jumlah_unit: int
    jumlah_zona: int
    luas_lantai_total_m2: float
    perkiraan_rab_total: float
    zona: list[ZonaOut]
    label: str = PERKIRAAN_AWAL
    disclaimer: str = DISCLAIMER_ID
    peringatan: list[str]
    data_hilang: list[str]


class KawasanOut(KawasanSummaryOut):
    """Detail kawasan beserta unit dan koneksi antarzona."""

    koneksi: list[KoneksiOut]
    unit: list[UnitRingkasOut]


class ZonaEkspor(_StrictModel):
    """Data zona di berkas ekspor/impor kawasan."""

    id: int = Field(gt=0)
    nama: str
    jenis: str
    luas_m2: float | None = None
    posisi_x: float | None = None
    posisi_y: float | None = None
    catatan: str = ""


class UnitEkspor(_StrictModel):
    """Satu unit di berkas ekspor/impor kawasan."""

    proyek: ProjectIn
    ruang_kerja: RuangKerjaData | None = None
    zona: int | None = None


class KawasanEksporOut(_StrictModel):
    """Berkas JSON ekspor kawasan (format berversi)."""

    format: str = "dexter-kawasan"
    versi: int = 1
    diekspor_pada: datetime
    kawasan: KawasanIn
    zona: list[ZonaEkspor] = Field(default_factory=list)
    koneksi: list[KoneksiIn] = Field(default_factory=list)
    unit: list[UnitEkspor] = Field(default_factory=list)


class KawasanImporIn(_StrictModel):
    """Berkas JSON impor kawasan."""

    format: str = "dexter-kawasan"
    versi: int = 1
    diekspor_pada: datetime | None = None
    kawasan: KawasanIn
    zona: list[ZonaEkspor] = Field(default_factory=list)
    koneksi: list[KoneksiIn] = Field(default_factory=list)
    unit: list[UnitEkspor] = Field(default_factory=list, max_length=_BATAS_UNIT)


def _wajib_masuk(request: Request) -> int:
    user_id = current_user_id(request)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Silakan masuk terlebih dahulu.")
    return user_id


def _ambil_kawasan(request: Request, kawasan_id: int) -> tuple[int, KawasanRecord]:
    user_id = _wajib_masuk(request)
    record = get_kawasan(request.app.state.engine, kawasan_id)
    if record is None or record.user_id != user_id:
        raise HTTPException(status_code=404, detail="Kawasan tidak ditemukan.")
    return user_id, record


def _ambil_zona(request: Request, kawasan_id: int, zona_id: int) -> None:
    user_id, _ = _ambil_kawasan(request, kawasan_id)
    zona = get_zona(request.app.state.engine, zona_id)
    if zona is None or zona.user_id != user_id or zona.kawasan_id != kawasan_id:
        raise HTTPException(status_code=404, detail="Zona tidak ditemukan.")


def _kawasan_in(data: KawasanInput) -> KawasanIn:
    return KawasanIn(
        nama=data.nama,
        jenis=data.jenis,
        alamat=data.alamat,
        provinsi=data.provinsi,
        kabupaten=data.kabupaten,
        luas_tanah_m2=data.luas_tanah_m2,
        catatan=data.catatan,
    )


def _koneksi_out(record: ZonaKoneksiRecord) -> KoneksiOut:
    return KoneksiOut(
        id=record.id,
        zona_a=record.zona_a,
        zona_b=record.zona_b,
        jenis=record.jenis,
        catatan=record.catatan,
    )


def _zona_out_list(request: Request, kawasan_id: int) -> list[ZonaOut]:
    engine = request.app.state.engine
    zona_records = list_zona_by_kawasan(engine, kawasan_id)
    meta_list = list_projects_meta_by_kawasan(engine, kawasan_id)
    per_zona = hitung_ringkasan_per_zona(
        [(z.id, z.data) for z in zona_records],
        [(m.id, m.project, m.zona_id) for m in meta_list],
    )
    peta: dict[int, RingkasanZona] = {item.id: item for item in per_zona}
    hasil: list[ZonaOut] = []
    for record in zona_records:
        agregat = peta[record.id]
        hasil.append(
            ZonaOut(
                id=record.id,
                kawasan_id=record.kawasan_id,
                nama=record.data.nama,
                jenis=record.data.jenis,
                luas_m2=record.data.luas_m2,
                posisi_x=record.data.posisi_x,
                posisi_y=record.data.posisi_y,
                catatan=record.data.catatan,
                jumlah_unit=agregat.jumlah_unit,
                luas_lantai_m2=agregat.luas_lantai_m2,
                perkiraan_rab=agregat.perkiraan_rab,
            )
        )
    return hasil


def _zona_out_satu(request: Request, kawasan_id: int, zona_id: int) -> ZonaOut:
    for item in _zona_out_list(request, kawasan_id):
        if item.id == zona_id:
            return item
    raise HTTPException(status_code=404, detail="Zona tidak ditemukan.")


def _agregat_dan_meta(
    request: Request, kawasan_id: int
) -> tuple[list[ProjectMeta], RingkasanKawasan]:
    engine = request.app.state.engine
    meta_list = list_projects_meta_by_kawasan(engine, kawasan_id)
    agregat = hitung_ringkasan_kawasan([(m.id, m.project) for m in meta_list])
    return meta_list, agregat


def _kawasan_summary(request: Request, record: KawasanRecord) -> KawasanSummaryOut:
    zona = _zona_out_list(request, record.id)
    _, agregat = _agregat_dan_meta(request, record.id)
    data = record.data
    return KawasanSummaryOut(
        id=record.id,
        nama=data.nama,
        jenis=data.jenis,
        alamat=data.alamat,
        provinsi=data.provinsi,
        kabupaten=data.kabupaten,
        luas_tanah_m2=data.luas_tanah_m2,
        catatan=data.catatan,
        dibuat_pada=record.dibuat_pada,
        diperbarui_pada=record.diperbarui_pada,
        jumlah_unit=agregat.jumlah_unit,
        jumlah_zona=len(zona),
        luas_lantai_total_m2=agregat.luas_lantai_total_m2,
        perkiraan_rab_total=agregat.perkiraan_rab_total,
        zona=zona,
        peringatan=agregat.peringatan,
        data_hilang=agregat.data_hilang,
    )


def _kawasan_out(request: Request, record: KawasanRecord) -> KawasanOut:
    summary = _kawasan_summary(request, record)
    engine = request.app.state.engine
    meta_list, agregat = _agregat_dan_meta(request, record.id)
    unit_ringkas = {unit.id: unit for unit in agregat.unit}
    unit: list[UnitRingkasOut] = []
    for meta in meta_list:
        ringkas = unit_ringkas[meta.id]
        unit.append(
            UnitRingkasOut(
                id=meta.id,
                nama=ringkas.nama,
                fungsi=ringkas.fungsi,
                provinsi=meta.project.provinsi,
                kabupaten=meta.project.kabupaten,
                luas_m2=ringkas.luas_m2,
                jumlah_lantai=ringkas.jumlah_lantai,
                luas_lantai_m2=ringkas.luas_lantai_m2,
                perkiraan_rab=ringkas.perkiraan_rab,
                zona_id=meta.zona_id,
                zona_nama=meta.zona_nama,
            )
        )
    koneksi = [_koneksi_out(item) for item in list_koneksi_by_kawasan(engine, record.id)]
    return KawasanOut(
        **summary.model_dump(),
        koneksi=koneksi,
        unit=unit,
    )


@router.post("/kawasan", response_model=KawasanOut, status_code=201)
def buat_kawasan(payload: KawasanIn, request: Request) -> KawasanOut:
    """Buat kawasan baru milik pengguna yang masuk."""
    user_id = _wajib_masuk(request)
    periksa_batas(request, "kawasan", 30, 60.0)
    try:
        data = validate_kawasan(payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    engine = request.app.state.engine
    kawasan_id = save_kawasan(engine, data, user_id)
    record = get_kawasan(engine, kawasan_id)
    if record is None:  # pragma: no cover - baru saja dibuat
        raise HTTPException(status_code=500, detail="Kawasan gagal dibuat.")
    return _kawasan_out(request, record)


@router.get("/kawasan", response_model=list[KawasanSummaryOut])
def daftar_kawasan(request: Request) -> list[KawasanSummaryOut]:
    """Daftar kawasan milik pengguna beserta ringkasan agregat."""
    user_id = _wajib_masuk(request)
    engine = request.app.state.engine
    return [_kawasan_summary(request, item) for item in list_kawasan_by_user(engine, user_id)]


def _validasi_zona_impor(
    items: list[ZonaEkspor],
) -> tuple[list[tuple[int, ZonaInput]], set[int]]:
    zona_valid: list[tuple[int, ZonaInput]] = []
    id_zona: set[int] = set()
    for item in items:
        if item.id in id_zona:
            raise ValueError("Id zona duplikat di berkas impor.")
        id_zona.add(item.id)
        zona_valid.append(
            (
                item.id,
                validate_zona(
                    {
                        "nama": item.nama,
                        "jenis": item.jenis,
                        "luas_m2": item.luas_m2,
                        "posisi_x": item.posisi_x,
                        "posisi_y": item.posisi_y,
                        "catatan": item.catatan,
                    }
                ),
            )
        )
    return zona_valid, id_zona


def _validasi_koneksi_impor(items: list[KoneksiIn], id_zona: set[int]) -> list[ZonaKoneksiInput]:
    koneksi_valid: list[ZonaKoneksiInput] = []
    pasangan: set[tuple[int, int]] = set()
    for item in items:
        koneksi = validate_zona_koneksi(item.model_dump(), id_terpakai=id_zona)
        pasangan_kunci = (koneksi.zona_a, koneksi.zona_b)
        if pasangan_kunci in pasangan:
            raise ValueError("Koneksi antarzona duplikat di berkas impor.")
        pasangan.add(pasangan_kunci)
        koneksi_valid.append(koneksi)
    return koneksi_valid


def _validasi_unit_impor(
    items: list[UnitEkspor],
    kawasan: KawasanInput,
    id_zona: set[int],
) -> list[tuple[ProjectInput, int | None, RuangKerjaData | None]]:
    unit_valid: list[tuple[ProjectInput, int | None, RuangKerjaData | None]] = []
    for item in items:
        proyek = validate_project(item.proyek.model_dump())
        if proyek.provinsi != kawasan.provinsi or proyek.kabupaten != kawasan.kabupaten:
            raise ValueError(f"Lokasi unit '{proyek.nama}' harus sama dengan lokasi kawasan.")
        if item.zona is not None and item.zona not in id_zona:
            raise ValueError("Unit merujuk zona yang tidak ada di berkas impor.")
        unit_valid.append((proyek, item.zona, item.ruang_kerja))
    return unit_valid


@router.post("/kawasan/impor", response_model=KawasanOut, status_code=201)
def impor_kawasan(payload: KawasanImporIn, request: Request) -> KawasanOut:
    """Impor kawasan dari JSON ekspor; semua data divalidasi sebelum disimpan."""
    user_id = _wajib_masuk(request)
    periksa_batas(request, "impor", 30, 60.0)
    if payload.format != "dexter-kawasan" or payload.versi != 1:
        raise HTTPException(status_code=422, detail="Format/versi berkas kawasan tidak dikenal.")
    try:
        kawasan = validate_kawasan(payload.kawasan.model_dump())
        zona_valid, id_zona = _validasi_zona_impor(payload.zona)
        koneksi_valid = _validasi_koneksi_impor(payload.koneksi, id_zona)
        unit_valid = _validasi_unit_impor(payload.unit, kawasan, id_zona)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    engine = request.app.state.engine
    kawasan_id = save_kawasan(engine, kawasan, user_id)
    peta_zona: dict[int, int] = {}
    for id_lama, zona in zona_valid:
        peta_zona[id_lama] = save_zona(engine, kawasan_id, zona, user_id)
    for koneksi in koneksi_valid:
        a, b = peta_zona[koneksi.zona_a], peta_zona[koneksi.zona_b]
        if a > b:
            a, b = b, a
        save_koneksi(
            engine,
            kawasan_id,
            user_id,
            replace(koneksi, zona_a=a, zona_b=b),
        )
    for proyek, id_zona_lama, ruang_kerja in unit_valid:
        zona_baru = None if id_zona_lama is None else peta_zona[id_zona_lama]
        project_id = save_project(
            engine,
            proyek,
            user_id=user_id,
            kawasan_id=kawasan_id,
            zona_id=zona_baru,
        )
        if ruang_kerja is not None:
            simpan_ruang_kerja(
                engine,
                project_id,
                user_id,
                decisions=[item.model_dump() for item in ruang_kerja.decisions],
                timeline=[item.model_dump() for item in ruang_kerja.timeline],
                parameters=ruang_kerja.parameters,
                catatan="Impor kawasan",
            )
    record = get_kawasan(engine, kawasan_id)
    if record is None:  # pragma: no cover
        raise HTTPException(status_code=500, detail="Kawasan gagal diimpor.")
    return _kawasan_out(request, record)


@router.get("/kawasan/{kawasan_id}", response_model=KawasanOut)
def detail_kawasan(kawasan_id: int, request: Request) -> KawasanOut:
    """Detail kawasan + unit + zona + koneksi."""
    _, record = _ambil_kawasan(request, kawasan_id)
    return _kawasan_out(request, record)


@router.put("/kawasan/{kawasan_id}", response_model=KawasanOut)
def ubah_kawasan(kawasan_id: int, payload: KawasanIn, request: Request) -> KawasanOut:
    """Ubah data kawasan; lokasi provinsi/kabupaten ikut diteruskan ke unit."""
    _, record = _ambil_kawasan(request, kawasan_id)
    try:
        data = validate_kawasan(payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    updated = update_kawasan(request.app.state.engine, record.id, data)
    if updated is None:  # pragma: no cover - sudah dicek di atas
        raise HTTPException(status_code=404, detail="Kawasan tidak ditemukan.")
    return _kawasan_out(request, updated)


@router.delete("/kawasan/{kawasan_id}", response_model=OkOut)
def hapus_kawasan(kawasan_id: int, request: Request) -> OkOut:
    """Hapus kawasan; unit tetap ada sebagai proyek mandiri."""
    _, record = _ambil_kawasan(request, kawasan_id)
    delete_kawasan(request.app.state.engine, record.id)
    return OkOut(ok=True)


def _unit_kawasan(request: Request, kawasan_id: int, project_id: int) -> ProjectMeta:
    user_id, _ = _ambil_kawasan(request, kawasan_id)
    meta = get_project_meta(request.app.state.engine, project_id)
    if meta is None or meta.user_id != user_id or meta.kawasan_id != kawasan_id:
        raise HTTPException(status_code=404, detail="Unit tidak ditemukan di kawasan ini.")
    return meta


@router.post("/kawasan/{kawasan_id}/unit", response_model=ProjectOut, status_code=201)
def buat_unit(kawasan_id: int, payload: ProjectIn, request: Request) -> ProjectOut:
    """Buat proyek unit baru di dalam kawasan dengan lokasi terkunci."""
    user_id, record = _ambil_kawasan(request, kawasan_id)
    periksa_batas(request, "kawasan", 30, 60.0)
    try:
        project = validate_project(payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if project.provinsi != record.data.provinsi or project.kabupaten != record.data.kabupaten:
        raise HTTPException(status_code=422, detail="Lokasi unit harus sama dengan lokasi kawasan.")
    engine = request.app.state.engine
    unit_ada = list_projects_meta_by_kawasan(engine, kawasan_id)
    if len(unit_ada) >= _BATAS_UNIT:
        raise HTTPException(
            status_code=400, detail=f"Kawasan sudah mencapai batas {_BATAS_UNIT} unit."
        )
    project_id = save_project(engine, project, user_id=user_id, kawasan_id=kawasan_id)
    return _project_out(
        project_id,
        project,
        kawasan_id=kawasan_id,
        kawasan_nama=record.data.nama,
    )


@router.post("/kawasan/{kawasan_id}/unit/{project_id}", response_model=ProjectOut)
def tempel_unit(kawasan_id: int, project_id: int, request: Request) -> ProjectOut:
    """Tempel proyek mandiri milik pengguna sebagai unit kawasan."""
    user_id, record = _ambil_kawasan(request, kawasan_id)
    engine = request.app.state.engine
    meta = get_project_meta(engine, project_id)
    if meta is None or meta.user_id != user_id:
        raise HTTPException(status_code=404, detail="Proyek tidak ditemukan.")
    if meta.is_demo:
        raise HTTPException(
            status_code=400,
            detail="Proyek bertanda data contoh tidak dapat dijadikan unit kawasan.",
        )
    if meta.kawasan_id is not None:
        if meta.kawasan_id == kawasan_id:
            raise HTTPException(status_code=409, detail="Proyek sudah menjadi unit kawasan ini.")
        raise HTTPException(
            status_code=409,
            detail="Proyek sudah berada di kawasan lain; lepaskan dulu dari kawasan asalnya.",
        )
    if (
        meta.project.provinsi != record.data.provinsi
        or meta.project.kabupaten != record.data.kabupaten
    ):
        raise HTTPException(
            status_code=422, detail="Lokasi proyek harus sama dengan lokasi kawasan."
        )
    if len(list_projects_meta_by_kawasan(engine, kawasan_id)) >= _BATAS_UNIT:
        raise HTTPException(
            status_code=400, detail=f"Kawasan sudah mencapai batas {_BATAS_UNIT} unit."
        )
    set_project_kawasan(engine, project_id, kawasan_id)
    return _project_out(
        project_id,
        meta.project,
        kawasan_id=kawasan_id,
        kawasan_nama=record.data.nama,
    )


@router.delete("/kawasan/{kawasan_id}/unit/{project_id}", response_model=OkOut)
def lepas_unit(kawasan_id: int, project_id: int, request: Request) -> OkOut:
    """Lepas unit dari kawasan tanpa menghapus proyeknya."""
    _unit_kawasan(request, kawasan_id, project_id)
    set_project_kawasan(request.app.state.engine, project_id, None)
    return OkOut(ok=True)


@router.get("/kawasan/{kawasan_id}/zona", response_model=list[ZonaOut])
def daftar_zona(kawasan_id: int, request: Request) -> list[ZonaOut]:
    """Daftar zona dalam kawasan beserta ringkasan per zona."""
    _, record = _ambil_kawasan(request, kawasan_id)
    return _zona_out_list(request, record.id)


@router.post("/kawasan/{kawasan_id}/zona", response_model=ZonaOut, status_code=201)
def buat_zona(kawasan_id: int, payload: ZonaIn, request: Request) -> ZonaOut:
    """Buat zona baru di dalam kawasan."""
    user_id, record = _ambil_kawasan(request, kawasan_id)
    periksa_batas(request, "kawasan", 30, 60.0)
    try:
        data = validate_zona(payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    engine = request.app.state.engine
    if len(list_zona_by_kawasan(engine, record.id)) >= _BATAS_ZONA:
        raise HTTPException(
            status_code=400, detail=f"Kawasan sudah mencapai batas {_BATAS_ZONA} zona."
        )
    zona_id = save_zona(engine, record.id, data, user_id)
    return _zona_out_satu(request, record.id, zona_id)


@router.get("/kawasan/{kawasan_id}/zona/{zona_id}", response_model=ZonaOut)
def detail_zona(kawasan_id: int, zona_id: int, request: Request) -> ZonaOut:
    """Ambil satu zona milik kawasan pengguna."""
    _ambil_zona(request, kawasan_id, zona_id)
    return _zona_out_satu(request, kawasan_id, zona_id)


@router.put("/kawasan/{kawasan_id}/zona/{zona_id}", response_model=ZonaOut)
def ubah_zona(kawasan_id: int, zona_id: int, payload: ZonaIn, request: Request) -> ZonaOut:
    """Ubah data satu zona."""
    _ambil_zona(request, kawasan_id, zona_id)
    try:
        data = validate_zona(payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    updated = update_zona(request.app.state.engine, zona_id, data)
    if updated is None:  # pragma: no cover
        raise HTTPException(status_code=404, detail="Zona tidak ditemukan.")
    return _zona_out_satu(request, kawasan_id, zona_id)


@router.delete("/kawasan/{kawasan_id}/zona/{zona_id}", response_model=OkOut)
def hapus_zona(kawasan_id: int, zona_id: int, request: Request) -> OkOut:
    """Hapus zona; unit dilepas dari zona dan koneksinya ikut hilang."""
    _ambil_zona(request, kawasan_id, zona_id)
    delete_zona(request.app.state.engine, zona_id)
    return OkOut(ok=True)


@router.post("/kawasan/{kawasan_id}/zona/{zona_id}/unit/{project_id}", response_model=OkOut)
def tempel_unit_zona(kawasan_id: int, zona_id: int, project_id: int, request: Request) -> OkOut:
    """Tempatkan unit kawasan ke zona tertentu."""
    _ambil_zona(request, kawasan_id, zona_id)
    _unit_kawasan(request, kawasan_id, project_id)
    set_project_zona(request.app.state.engine, project_id, zona_id)
    return OkOut(ok=True)


@router.delete("/kawasan/{kawasan_id}/zona/{zona_id}/unit/{project_id}", response_model=OkOut)
def lepas_unit_zona(kawasan_id: int, zona_id: int, project_id: int, request: Request) -> OkOut:
    """Lepas unit dari zona; unit tetap menjadi bagian kawasan."""
    _ambil_zona(request, kawasan_id, zona_id)
    meta = _unit_kawasan(request, kawasan_id, project_id)
    if meta.zona_id != zona_id:
        raise HTTPException(status_code=404, detail="Unit tidak berada di zona ini.")
    set_project_zona(request.app.state.engine, project_id, None)
    return OkOut(ok=True)


@router.get("/kawasan/{kawasan_id}/koneksi", response_model=list[KoneksiOut])
def daftar_koneksi(kawasan_id: int, request: Request) -> list[KoneksiOut]:
    """Daftar koneksi/adjacency antarzona dalam kawasan."""
    _, record = _ambil_kawasan(request, kawasan_id)
    engine = request.app.state.engine
    return [_koneksi_out(item) for item in list_koneksi_by_kawasan(engine, record.id)]


@router.post("/kawasan/{kawasan_id}/koneksi", response_model=KoneksiOut, status_code=201)
def buat_koneksi(kawasan_id: int, payload: KoneksiIn, request: Request) -> KoneksiOut:
    """Buat koneksi antarzona; pasangan zona_a < zona_b dan tidak boleh duplikat."""
    user_id, record = _ambil_kawasan(request, kawasan_id)
    periksa_batas(request, "kawasan", 30, 60.0)
    engine = request.app.state.engine
    id_zona = {item.id for item in list_zona_by_kawasan(engine, record.id)}
    try:
        data = validate_zona_koneksi(payload.model_dump(), id_terpakai=id_zona)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    try:
        koneksi_id = save_koneksi(engine, record.id, user_id, data)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    for item in list_koneksi_by_kawasan(engine, record.id):
        if item.id == koneksi_id:
            return _koneksi_out(item)
    raise HTTPException(status_code=404, detail="Koneksi tidak ditemukan.")


@router.delete("/kawasan/{kawasan_id}/koneksi/{koneksi_id}", response_model=OkOut)
def hapus_koneksi(kawasan_id: int, koneksi_id: int, request: Request) -> OkOut:
    """Hapus satu koneksi antarzona."""
    _, record = _ambil_kawasan(request, kawasan_id)
    if not delete_koneksi(request.app.state.engine, record.id, koneksi_id):
        raise HTTPException(status_code=404, detail="Koneksi tidak ditemukan.")
    return OkOut(ok=True)


@router.get("/kawasan/{kawasan_id}/peta.svg")
def peta_kawasan(kawasan_id: int, request: Request) -> Response:
    """Unduh peta skematis 2D kawasan sebagai SVG."""
    _, record = _ambil_kawasan(request, kawasan_id)
    engine = request.app.state.engine
    zona = list_zona_by_kawasan(engine, record.id)
    meta_list = list_projects_meta_by_kawasan(engine, record.id)
    koneksi = list_koneksi_by_kawasan(engine, record.id)
    svg = gambar_peta_kawasan_svg(
        record.data,
        [(item.id, item.data) for item in zona],
        [(item.id, item.project.nama, item.zona_id) for item in meta_list],
        [(item.zona_a, item.zona_b, item.jenis) for item in koneksi],
    )
    return Response(
        content=svg,
        media_type="image/svg+xml",
        headers={"Content-Disposition": f'inline; filename="peta-kawasan-{record.id}.svg"'},
    )


@router.get("/kawasan/{kawasan_id}/ringkasan.md")
def ringkasan_kawasan_markdown(kawasan_id: int, request: Request) -> Response:
    """Unduh ringkasan kawasan dalam Markdown."""
    _, record = _ambil_kawasan(request, kawasan_id)
    engine = request.app.state.engine
    zona = list_zona_by_kawasan(engine, record.id)
    meta_list = list_projects_meta_by_kawasan(engine, record.id)
    koneksi = list_koneksi_by_kawasan(engine, record.id)
    teks = buat_ringkasan_kawasan_markdown(
        record.data,
        [(item.id, item.project) for item in meta_list],
        zona=[(item.id, item.data) for item in zona],
        project_zona={item.id: item.zona_id for item in meta_list},
        koneksi=[(item.zona_a, item.zona_b, item.jenis) for item in koneksi],
    )
    return Response(
        content=teks,
        media_type="text/markdown; charset=utf-8",
        headers={
            "Content-Disposition": (f'attachment; filename="ringkasan-kawasan-{record.id}.md"')
        },
    )


def _ruang_kerja_ekspor(request: Request, project_id: int) -> RuangKerjaData | None:
    state = baca_ruang_kerja(request.app.state.engine, project_id)
    if state is None:
        return None
    decisions: list[KeputusanIn] = []
    for item in state.decisions:
        try:
            decisions.append(KeputusanIn.model_validate(item))
        except ValidationError:
            continue
    timeline: list[TahapIn] = []
    for item in state.timeline:
        try:
            timeline.append(TahapIn.model_validate(item))
        except ValidationError:
            continue
    return RuangKerjaData(
        decisions=decisions,
        timeline=timeline,
        parameters=state.parameters,
    )


@router.get("/kawasan/{kawasan_id}/ekspor", response_model=KawasanEksporOut)
def ekspor_kawasan(kawasan_id: int, request: Request, response: Response) -> KawasanEksporOut:
    """Ekspor kawasan, zona, koneksi, unit, dan ruang kerja tiap unit ke JSON."""
    _, record = _ambil_kawasan(request, kawasan_id)
    engine = request.app.state.engine
    zona = list_zona_by_kawasan(engine, record.id)
    meta_list = list_projects_meta_by_kawasan(engine, record.id)
    koneksi = list_koneksi_by_kawasan(engine, record.id)
    unit: list[UnitEkspor] = []
    for meta in meta_list:
        proyek = meta.project
        unit.append(
            UnitEkspor(
                proyek=ProjectIn(
                    nama=proyek.nama,
                    fungsi=proyek.fungsi,
                    provinsi=proyek.provinsi,
                    kabupaten=proyek.kabupaten,
                    luas_m2=proyek.luas_m2,
                    jumlah_lantai=proyek.jumlah_lantai,
                    tinggi_lantai_m=proyek.tinggi_lantai_m,
                    sistem_struktur=proyek.sistem_struktur,
                    catatan=proyek.catatan,
                ),
                ruang_kerja=_ruang_kerja_ekspor(request, meta.id),
                zona=meta.zona_id,
            )
        )
    response.headers["Content-Disposition"] = (
        f'attachment; filename="kawasan-dexter-{record.id}.json"'
    )
    return KawasanEksporOut(
        diekspor_pada=datetime.now(timezone.utc),  # noqa: UP017
        kawasan=_kawasan_in(record.data),
        zona=[
            ZonaEkspor(
                id=item.id,
                nama=item.data.nama,
                jenis=item.data.jenis,
                luas_m2=item.data.luas_m2,
                posisi_x=item.data.posisi_x,
                posisi_y=item.data.posisi_y,
                catatan=item.data.catatan,
            )
            for item in zona
        ],
        koneksi=[
            KoneksiIn(
                zona_a=item.zona_a,
                zona_b=item.zona_b,
                jenis=item.jenis,
                catatan=item.catatan,
            )
            for item in koneksi
        ],
        unit=unit,
    )


__all__ = ["router"]
