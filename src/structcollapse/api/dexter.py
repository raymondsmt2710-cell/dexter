"""Rute API Dexter: standar, panduan, proyek, dan estimasi material.

Semua angka di sini adalah perkiraan awal. Domain murni (guide, standards,
assessment, estimate) tidak mengimpor modul ini; lapisan ini hanya merakit
request/response.
"""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from structcollapse import DISCLAIMER_ID
from structcollapse.api.auth import current_user_id
from structcollapse.assessment.project import (
    ProjectInput,
    components_of_concern,
    validate_project,
)
from structcollapse.estimate.estimate import PERKIRAAN_AWAL, EstimateLine, estimate_material
from structcollapse.estimate.prices import DEFAULT_PRICES, validate_price
from structcollapse.estimate.rab import RabLine, susun_rab
from structcollapse.guide.content import get_article, list_articles
from structcollapse.material.calculator import (
    hitung_berat_besi,
    hitung_jumlah_bata,
    hitung_mortar,
    hitung_volume_balok,
    hitung_volume_kolom,
    hitung_volume_pelat,
    hitung_volume_pondasi,
    hitung_volume_sloof,
)
from structcollapse.report.laporan import buat_laporan_excel, buat_laporan_pdf
from structcollapse.standards.references import STANDARD_REFS
from structcollapse.storage.db import (
    get_project_with_owner,
    list_projects_by_user,
    save_project,
)

router = APIRouter(prefix="/api", tags=["dexter"])


class _StrictModel(BaseModel):
    """Model dasar yang menolak field tak dikenal dan angka tak hingga."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class StandardOut(_StrictModel):
    """Satu referensi standar SNI untuk ditampilkan."""

    kode: str
    judul: str
    edisi: str
    status_verifikasi: str
    sumber_url: str | None
    catatan: str


class FormulaOut(_StrictModel):
    """Satu rumus pada panduan."""

    name: str
    ekspresi: str
    satuan: str
    keterangan: str


class GuideSummaryOut(_StrictModel):
    """Ringkasan satu artikel panduan (untuk daftar)."""

    slug: str
    judul: str
    ringkasan: str


class GuideOut(_StrictModel):
    """Artikel panduan lengkap."""

    slug: str
    judul: str
    ringkasan: str
    gambar_url: str
    fungsi: list[str]
    rumus: list[FormulaOut]
    asumsi: list[str]
    kesalahan_umum: list[str]
    satuan: list[str]


class ProjectIn(_StrictModel):
    """Permintaan pembuatan proyek."""

    nama: str
    fungsi: str
    provinsi: str
    kabupaten: str
    luas_m2: float
    jumlah_lantai: int
    tinggi_lantai_m: float
    sistem_struktur: str
    catatan: str = ""


class KomponenOut(_StrictModel):
    """Satu komponen yang perlu diperhatikan."""

    kode: str
    judul: str
    alasan: str
    prioritas: Literal["tinggi", "sedang"]


class ProjectOut(_StrictModel):
    """Proyek tersimpan beserta komponen yang perlu diperhatikan."""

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
    komponen_perhatian: list[KomponenOut]


class ProjectSummaryOut(_StrictModel):
    """Ringkasan proyek untuk daftar proyek milik satu pengguna."""

    id: int
    nama: str
    fungsi: str
    provinsi: str
    kabupaten: str
    luas_m2: float
    jumlah_lantai: int


def _project_out(project_id: int, project: ProjectInput) -> ProjectOut:
    """Rakit ``ProjectOut`` dari data proyek tervalidasi."""
    komponen = components_of_concern(project)
    return ProjectOut(
        id=project_id,
        nama=project.nama,
        fungsi=project.fungsi,
        provinsi=project.provinsi,
        kabupaten=project.kabupaten,
        luas_m2=project.luas_m2,
        jumlah_lantai=project.jumlah_lantai,
        tinggi_lantai_m=project.tinggi_lantai_m,
        sistem_struktur=project.sistem_struktur,
        catatan=project.catatan,
        komponen_perhatian=[
            KomponenOut(kode=k.kode, judul=k.judul, alasan=k.alasan, prioritas=k.prioritas)
            for k in komponen
        ],
    )


def _ambil_proyek(request: Request, project_id: int) -> ProjectInput:
    """Ambil proyek sambil menegakkan kepemilikan sesuai sesi.

    Proyek anonim Fase 1 (tanpa pemilik) tetap dapat dibaca lewat id. Proyek
    milik pengguna hanya boleh dibaca pemiliknya: tanpa sesi -> 401, pengguna
    lain -> 404 agar keberadaan id tidak bocor.
    """
    engine = request.app.state.engine
    record = get_project_with_owner(engine, project_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Proyek tidak ditemukan.")
    project, owner_id = record
    if owner_id is None:
        return project
    user_id = current_user_id(request)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Silakan masuk terlebih dahulu.")
    if user_id != owner_id:
        raise HTTPException(status_code=404, detail="Proyek tidak ditemukan.")
    return project


class EstimateIn(_StrictModel):
    """Permintaan estimasi material."""

    luas_m2: float = Field(gt=0.0)
    jumlah_lantai: int = Field(ge=1)


class EstimateLineOut(_StrictModel):
    """Satu baris estimasi material."""

    komponen: str
    material: str
    volume: float
    satuan: str
    rumus: str
    asumsi: str


class EstimateOut(_StrictModel):
    """Respons estimasi material."""

    lines: list[EstimateLineOut]
    disclaimer: str
    perkiraan_awal: bool = True
    label: str = PERKIRAAN_AWAL


class KolomIn(_StrictModel):
    """Dimensi kolom untuk kalkulator beton."""

    b_m: float
    h_m: float
    tinggi_m: float
    jumlah: int = 1


class BalokIn(_StrictModel):
    """Dimensi balok/sloof untuk kalkulator beton."""

    b_m: float
    h_m: float
    panjang_m: float
    jumlah: int = 1


class PelatIn(_StrictModel):
    """Dimensi pelat untuk kalkulator beton."""

    luas_m2: float
    tebal_m: float


class PondasiIn(_StrictModel):
    """Dimensi pondasi telapak untuk kalkulator beton."""

    p_m: float
    l_m: float
    t_m: float
    jumlah: int = 1


class BesiIn(_StrictModel):
    """Input besi beton untuk kalkulator."""

    diameter_mm: float
    panjang_m: float
    jumlah: int = 1


class BataIn(_StrictModel):
    """Input bata untuk kalkulator (ukuran dalam mm)."""

    luas_dinding_m2: float
    panjang_bata_mm: float = 200.0
    tinggi_bata_mm: float = 100.0
    tebal_mortar_mm: float = 10.0


class MortarIn(_StrictModel):
    """Input mortar untuk kalkulator semen dan pasir."""

    volume_mortar_m3: float
    rasio_semen: float = 1.0
    rasio_pasir: float = 4.0
    faktor_kembang: float = 1.3
    berat_semen_kg_per_m3: float = 1300.0
    berat_sak_kg: float = 40.0


class KalkulatorIn(_StrictModel):
    """Permintaan kalkulator material; minimal satu kelompok diisi."""

    kolom: KolomIn | None = None
    balok: BalokIn | None = None
    pelat: PelatIn | None = None
    pondasi: PondasiIn | None = None
    sloof: BalokIn | None = None
    besi: BesiIn | None = None
    bata: BataIn | None = None
    mortar: MortarIn | None = None


class PriceIn(_StrictModel):
    """Satu harga satuan material beserta jejak wilayah, sumber, tanggal."""

    material: str
    satuan: str
    wilayah: str
    harga: float
    sumber: str
    tanggal: str


class RabIn(_StrictModel):
    """Permintaan RAB: luas, jumlah lantai, dan harga satuan opsional."""

    luas_m2: float = Field(gt=0.0)
    jumlah_lantai: int = Field(ge=1)
    prices: list[PriceIn] | None = None


class RabLineOut(_StrictModel):
    """Satu baris RAB pada respons API."""

    material: str
    volume: float
    satuan: str
    harga: float
    subtotal: float
    sumber: str
    wilayah: str
    tanggal: str
    rumus: str
    asumsi: str


class RabOut(_StrictModel):
    """Respons RAB: baris, total, dan label perkiraan awal."""

    lines: list[RabLineOut]
    total: float
    disclaimer: str
    perkiraan_awal: bool = True
    label: str = PERKIRAAN_AWAL


@router.get("/standar", response_model=list[StandardOut])
def get_standar() -> list[StandardOut]:
    """Daftar referensi standar SNI beserta status verifikasinya."""
    return [
        StandardOut(
            kode=ref.kode,
            judul=ref.judul,
            edisi=ref.edisi,
            status_verifikasi=ref.status_verifikasi,
            sumber_url=ref.sumber_url,
            catatan=ref.catatan,
        )
        for ref in STANDARD_REFS
    ]


@router.get("/panduan", response_model=list[GuideSummaryOut])
def get_panduan() -> list[GuideSummaryOut]:
    """Daftar artikel panduan (ringkas)."""
    return [
        GuideSummaryOut(slug=a.slug, judul=a.judul, ringkasan=a.ringkasan) for a in list_articles()
    ]


@router.get("/panduan/{slug}", response_model=GuideOut)
def get_panduan_detail(slug: str) -> GuideOut:
    """Detail satu artikel panduan; 404 bila slug tidak dikenal."""
    article = get_article(slug)
    if article is None:
        raise HTTPException(status_code=404, detail="Komponen panduan tidak ditemukan.")
    return GuideOut(
        slug=article.slug,
        judul=article.judul,
        ringkasan=article.ringkasan,
        gambar_url=article.gambar_url,
        fungsi=list(article.fungsi),
        rumus=[
            FormulaOut(
                name=f.name,
                ekspresi=f.ekspresi,
                satuan=f.satuan,
                keterangan=f.keterangan,
            )
            for f in article.rumus
        ],
        asumsi=list(article.asumsi),
        kesalahan_umum=list(article.kesalahan_umum),
        satuan=list(article.satuan),
    )


@router.post("/proyek", response_model=ProjectOut, status_code=201)
def create_project(payload: ProjectIn, request: Request) -> ProjectOut:
    """Validasi, simpan, dan kembalikan proyek baru.

    Bila pengguna sedang masuk, proyek disimpan sebagai miliknya; bila tidak,
    proyek tetap anonim seperti Fase 1.
    """
    try:
        project = validate_project(payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    engine = request.app.state.engine
    project_id = save_project(engine, project, user_id=current_user_id(request))
    return _project_out(project_id, project)


@router.get("/proyek", response_model=list[ProjectSummaryOut])
def list_my_projects(request: Request) -> list[ProjectSummaryOut]:
    """Daftar proyek milik pengguna yang sedang masuk; 401 bila anonim."""
    user_id = current_user_id(request)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Silakan masuk terlebih dahulu.")
    engine = request.app.state.engine
    return [
        ProjectSummaryOut(
            id=project_id,
            nama=project.nama,
            fungsi=project.fungsi,
            provinsi=project.provinsi,
            kabupaten=project.kabupaten,
            luas_m2=project.luas_m2,
            jumlah_lantai=project.jumlah_lantai,
        )
        for project_id, project in list_projects_by_user(engine, user_id)
    ]


@router.get("/proyek/{project_id}", response_model=ProjectOut)
def read_project(project_id: int, request: Request) -> ProjectOut:
    """Ambil satu proyek tersimpan; 404 bila tidak ada atau bukan milik Anda."""
    project = _ambil_proyek(request, project_id)
    return _project_out(project_id, project)


def _isi_laporan(project: ProjectInput) -> tuple[list[EstimateLine], list[RabLine], float]:
    """Hitung baris estimasi dan RAB untuk laporan proyek."""
    lines = estimate_material(project.luas_m2, project.jumlah_lantai)
    rab, total = susun_rab(lines, list(DEFAULT_PRICES))
    return lines, rab, total


@router.get("/proyek/{project_id}/laporan.pdf")
def laporan_pdf(project_id: int, request: Request) -> Response:
    """Unduh laporan PDF proyek (estimasi material + RAB perkiraan awal)."""
    project = _ambil_proyek(request, project_id)
    lines, rab, total = _isi_laporan(project)
    data = buat_laporan_pdf(project, lines, rab, total)
    return Response(
        content=data,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="laporan-proyek-{project_id}.pdf"'},
    )


@router.get("/proyek/{project_id}/laporan.xlsx")
def laporan_xlsx(project_id: int, request: Request) -> Response:
    """Unduh laporan Excel proyek (estimasi material + RAB perkiraan awal)."""
    project = _ambil_proyek(request, project_id)
    lines, rab, total = _isi_laporan(project)
    data = buat_laporan_excel(project, lines, rab, total)
    media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return Response(
        content=data,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="laporan-proyek-{project_id}.xlsx"'},
    )


@router.post("/kalkulator", response_model=EstimateOut)
def post_kalkulator(payload: KalkulatorIn) -> EstimateOut:
    """Hitung volume/jumlah material dari dimensi yang diisi pengguna."""
    if not any(
        (
            payload.kolom,
            payload.balok,
            payload.pelat,
            payload.pondasi,
            payload.sloof,
            payload.besi,
            payload.bata,
            payload.mortar,
        )
    ):
        raise HTTPException(status_code=422, detail="Isi minimal satu kelompok perhitungan.")

    try:
        lines = []
        if payload.kolom is not None:
            lines.append(
                hitung_volume_kolom(
                    payload.kolom.b_m,
                    payload.kolom.h_m,
                    payload.kolom.tinggi_m,
                    payload.kolom.jumlah,
                )
            )
        if payload.balok is not None:
            lines.append(
                hitung_volume_balok(
                    payload.balok.b_m,
                    payload.balok.h_m,
                    payload.balok.panjang_m,
                    payload.balok.jumlah,
                )
            )
        if payload.pelat is not None:
            lines.append(hitung_volume_pelat(payload.pelat.luas_m2, payload.pelat.tebal_m))
        if payload.pondasi is not None:
            lines.append(
                hitung_volume_pondasi(
                    payload.pondasi.p_m,
                    payload.pondasi.l_m,
                    payload.pondasi.t_m,
                    payload.pondasi.jumlah,
                )
            )
        if payload.sloof is not None:
            lines.append(
                hitung_volume_sloof(
                    payload.sloof.b_m,
                    payload.sloof.h_m,
                    payload.sloof.panjang_m,
                    payload.sloof.jumlah,
                )
            )
        if payload.besi is not None:
            lines.append(
                hitung_berat_besi(
                    payload.besi.diameter_mm,
                    payload.besi.panjang_m,
                    payload.besi.jumlah,
                )
            )
        if payload.bata is not None:
            lines.append(
                hitung_jumlah_bata(
                    payload.bata.luas_dinding_m2,
                    payload.bata.panjang_bata_mm,
                    payload.bata.tinggi_bata_mm,
                    payload.bata.tebal_mortar_mm,
                )
            )
        if payload.mortar is not None:
            lines.extend(
                hitung_mortar(
                    payload.mortar.volume_mortar_m3,
                    payload.mortar.rasio_semen,
                    payload.mortar.rasio_pasir,
                    payload.mortar.faktor_kembang,
                    payload.mortar.berat_semen_kg_per_m3,
                    payload.mortar.berat_sak_kg,
                )
            )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return EstimateOut(
        lines=[
            EstimateLineOut(
                komponen=line.komponen,
                material=line.material,
                volume=line.volume,
                satuan=line.satuan,
                rumus=line.rumus,
                asumsi=line.asumsi,
            )
            for line in lines
        ],
        disclaimer=DISCLAIMER_ID,
        perkiraan_awal=True,
        label=PERKIRAAN_AWAL,
    )


@router.post("/rab", response_model=RabOut)
def post_rab(payload: RabIn) -> RabOut:
    """Susun RAB perkiraan awal dari estimasi material dan harga berjejak."""
    try:
        lines = estimate_material(payload.luas_m2, payload.jumlah_lantai)
        if payload.prices is None:
            prices = list(DEFAULT_PRICES)
        else:
            prices = [validate_price(p.model_dump()) for p in payload.prices]
        rab, total = susun_rab(lines, prices)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return RabOut(
        lines=[
            RabLineOut(
                material=r.material,
                volume=r.volume,
                satuan=r.satuan,
                harga=r.harga,
                subtotal=r.subtotal,
                sumber=r.sumber,
                wilayah=r.wilayah,
                tanggal=r.tanggal,
                rumus=r.rumus,
                asumsi=r.asumsi,
            )
            for r in rab
        ],
        total=total,
        disclaimer=DISCLAIMER_ID,
        perkiraan_awal=True,
        label=PERKIRAAN_AWAL,
    )


@router.post("/estimasi", response_model=EstimateOut)
def post_estimasi(payload: EstimateIn) -> EstimateOut:
    """Hitung perkiraan awal volume material."""
    try:
        lines = estimate_material(payload.luas_m2, payload.jumlah_lantai)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return EstimateOut(
        lines=[
            EstimateLineOut(
                komponen=line.komponen,
                material=line.material,
                volume=line.volume,
                satuan=line.satuan,
                rumus=line.rumus,
                asumsi=line.asumsi,
            )
            for line in lines
        ],
        disclaimer=DISCLAIMER_ID,
        perkiraan_awal=True,
        label=PERKIRAAN_AWAL,
    )


__all__ = ["router"]
