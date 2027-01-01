"""Rute API Dexter: standar, panduan, proyek, dan estimasi material.

Semua angka di sini adalah perkiraan awal. Domain murni (guide, standards,
assessment, estimate) tidak mengimpor modul ini; lapisan ini hanya merakit
request/response.
"""

from __future__ import annotations

import math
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
from structcollapse.estimate.prices import DEFAULT_PRICES, PriceItem, validate_price
from structcollapse.estimate.rab import RabLine, susun_rab
from structcollapse.estimate.uncertainty import (
    HasilRabLengkap,
    RentangRab,
    RingkasanEskalasi,
    hitung_rentang_rab,
    susun_rab_skenario,
)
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
    get_project_meta,
    get_project_with_owner,
    list_projects_meta_by_user,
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
    kawasan_id: int | None = None
    kawasan_nama: str | None = None
    zona_id: int | None = None
    zona_nama: str | None = None


class ProjectSummaryOut(_StrictModel):
    """Ringkasan proyek untuk daftar proyek milik satu pengguna."""

    id: int
    nama: str
    fungsi: str
    provinsi: str
    kabupaten: str
    luas_m2: float
    jumlah_lantai: int
    kawasan_id: int | None = None
    kawasan_nama: str | None = None
    zona_id: int | None = None
    zona_nama: str | None = None


def _project_out(
    project_id: int,
    project: ProjectInput,
    *,
    kawasan_id: int | None = None,
    kawasan_nama: str | None = None,
    zona_id: int | None = None,
    zona_nama: str | None = None,
) -> ProjectOut:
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
        kawasan_id=kawasan_id,
        kawasan_nama=kawasan_nama,
        zona_id=zona_id,
        zona_nama=zona_nama,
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
    """Permintaan RAB: luas, lantai, harga, dan asumsi rentang/eskalasi opsional."""

    luas_m2: float = Field(gt=0.0)
    jumlah_lantai: int = Field(ge=1)
    prices: list[PriceIn] | None = None
    variasi_persen: float = Field(default=10.0, ge=0.0, le=50.0)
    tanggal_rencana: str | None = None
    eskalasi_tahunan_persen: float = Field(default=0.0, ge=0.0, le=100.0)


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
    harga_dasar: float | None = None
    faktor_eskalasi: float = 1.0
    durasi_eskalasi_hari: int = 0


class RentangBarisOut(_StrictModel):
    """Rentang subtotal satu baris RAB berdasarkan asumsi variasi harga."""

    material: str
    subtotal_min: float
    subtotal: float
    subtotal_maks: float


class RentangRabOut(_StrictModel):
    """Rentang total RAB; asumsi pengguna, bukan interval kepercayaan."""

    total_min: float
    total: float
    total_maks: float
    variasi_persen: float
    baris: list[RentangBarisOut]
    asumsi: str


class EskalasiRabOut(_StrictModel):
    """Ringkasan penerapan eskalasi harga majemuk."""

    tanggal_rencana: str | None
    eskalasi_tahunan_persen: float
    diterapkan: bool
    faktor_min: float
    faktor_maks: float
    durasi_hari_maks: int
    asumsi: str


class RabOut(_StrictModel):
    """Respons RAB: baris, total, rentang, eskalasi, peringatan, dan label."""

    lines: list[RabLineOut]
    total: float
    disclaimer: str
    perkiraan_awal: bool = True
    label: str = PERKIRAAN_AWAL
    rentang: RentangRabOut | None = None
    eskalasi: EskalasiRabOut | None = None
    peringatan: list[str] = Field(default_factory=list)


class SkenarioRabIn(_StrictModel):
    """Satu skenario perbandingan RAB."""

    nama: str = Field(min_length=1, max_length=80)
    variasi_persen: float | None = Field(default=None, ge=0.0, le=50.0)
    tanggal_rencana: str | None = None
    eskalasi_tahunan_persen: float | None = Field(default=None, ge=0.0, le=100.0)


class RabSkenarioIn(RabIn):
    """Permintaan perbandingan beberapa skenario RAB."""

    skenario: list[SkenarioRabIn] = Field(default_factory=list, max_length=10)


class SkenarioRabHasilOut(_StrictModel):
    """Ringkasan satu skenario RAB untuk dibandingkan."""

    nama: str
    total: float
    rentang: RentangRabOut
    eskalasi: EskalasiRabOut
    peringatan: list[str]
    jumlah_baris: int


class RabSkenarioOut(_StrictModel):
    """Respons perbandingan skenario RAB."""

    skenario: list[SkenarioRabHasilOut]
    dasar: SkenarioRabHasilOut
    catatan: str
    disclaimer: str
    perkiraan_awal: bool = True
    label: str = PERKIRAAN_AWAL


class RabSensitivitasIn(RabIn):
    """Permintaan matriks sensitivitas variasi harga x eskalasi tahunan."""

    variasi_persen_list: list[float] = Field(
        default_factory=lambda: [0.0, 5.0, 10.0, 20.0],
        max_length=10,
    )
    eskalasi_tahunan_persen_list: list[float] = Field(
        default_factory=lambda: [0.0, 5.0, 10.0],
        max_length=10,
    )


class SelSensitivitasOut(_StrictModel):
    """Satu sel matriks sensitivitas."""

    total: float
    total_min: float
    total_maks: float


class RabSensitivitasOut(_StrictModel):
    """Matriks total RAB untuk kombinasi asumsi variasi dan eskalasi."""

    tanggal_rencana: str | None
    variasi_persen: list[float]
    eskalasi_tahunan_persen: list[float]
    sel: list[list[SelSensitivitasOut]]
    eskalasi_berlaku: bool
    asumsi: str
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
            id=meta.id,
            nama=meta.project.nama,
            fungsi=meta.project.fungsi,
            provinsi=meta.project.provinsi,
            kabupaten=meta.project.kabupaten,
            luas_m2=meta.project.luas_m2,
            jumlah_lantai=meta.project.jumlah_lantai,
            kawasan_id=meta.kawasan_id,
            kawasan_nama=meta.kawasan_nama,
            zona_id=meta.zona_id,
            zona_nama=meta.zona_nama,
        )
        for meta in list_projects_meta_by_user(engine, user_id)
    ]


@router.get("/proyek/{project_id}", response_model=ProjectOut)
def read_project(project_id: int, request: Request) -> ProjectOut:
    """Ambil satu proyek tersimpan; 404 bila tidak ada atau bukan milik Anda."""
    project = _ambil_proyek(request, project_id)
    meta = get_project_meta(request.app.state.engine, project_id)
    return _project_out(
        project_id,
        project,
        kawasan_id=None if meta is None else meta.kawasan_id,
        kawasan_nama=None if meta is None else meta.kawasan_nama,
        zona_id=None if meta is None else meta.zona_id,
        zona_nama=None if meta is None else meta.zona_nama,
    )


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


def _harga_dari_payload(prices: list[PriceIn] | None) -> list[PriceItem]:
    """Validasi daftar harga payload; ``None`` berarti harga contoh bawaan."""
    if prices is None:
        return list(DEFAULT_PRICES)
    return [validate_price(p.model_dump()) for p in prices]


def _rab_line_out(line: RabLine) -> RabLineOut:
    return RabLineOut(
        material=line.material,
        volume=line.volume,
        satuan=line.satuan,
        harga=line.harga,
        subtotal=line.subtotal,
        sumber=line.sumber,
        wilayah=line.wilayah,
        tanggal=line.tanggal,
        rumus=line.rumus,
        asumsi=line.asumsi,
        harga_dasar=line.harga_dasar,
        faktor_eskalasi=line.faktor_eskalasi,
        durasi_eskalasi_hari=line.durasi_eskalasi_hari,
    )


def _rentang_out(rentang: RentangRab) -> RentangRabOut:
    return RentangRabOut(
        total_min=rentang.total_min,
        total=rentang.total,
        total_maks=rentang.total_maks,
        variasi_persen=rentang.variasi_persen,
        baris=[
            RentangBarisOut(
                material=baris.material,
                subtotal_min=baris.subtotal_min,
                subtotal=baris.subtotal,
                subtotal_maks=baris.subtotal_maks,
            )
            for baris in rentang.baris
        ],
        asumsi=rentang.asumsi,
    )


def _eskalasi_out(eskalasi: RingkasanEskalasi) -> EskalasiRabOut:
    return EskalasiRabOut(
        tanggal_rencana=eskalasi.tanggal_rencana,
        eskalasi_tahunan_persen=eskalasi.eskalasi_tahunan_persen,
        diterapkan=eskalasi.diterapkan,
        faktor_min=eskalasi.faktor_min,
        faktor_maks=eskalasi.faktor_maks,
        durasi_hari_maks=eskalasi.durasi_hari_maks,
        asumsi=eskalasi.asumsi,
    )


def _hasil_rab_out(hasil: HasilRabLengkap) -> RabOut:
    return RabOut(
        lines=[_rab_line_out(line) for line in hasil.lines],
        total=hasil.total,
        disclaimer=DISCLAIMER_ID,
        perkiraan_awal=True,
        label=PERKIRAAN_AWAL,
        rentang=_rentang_out(hasil.rentang),
        eskalasi=_eskalasi_out(hasil.eskalasi),
        peringatan=list(hasil.peringatan),
    )


def _skenario_hasil_out(nama: str, hasil: HasilRabLengkap) -> SkenarioRabHasilOut:
    return SkenarioRabHasilOut(
        nama=nama,
        total=hasil.total,
        rentang=_rentang_out(hasil.rentang),
        eskalasi=_eskalasi_out(hasil.eskalasi),
        peringatan=list(hasil.peringatan),
        jumlah_baris=len(hasil.lines),
    )


@router.post("/rab", response_model=RabOut)
def post_rab(payload: RabIn) -> RabOut:
    """Susun RAB perkiraan awal beserta rentang asumsi dan eskalasi opsional."""
    try:
        lines = estimate_material(payload.luas_m2, payload.jumlah_lantai)
        prices = _harga_dari_payload(payload.prices)
        hasil = susun_rab_skenario(
            lines,
            prices,
            variasi_persen=payload.variasi_persen,
            tanggal_rencana=payload.tanggal_rencana,
            eskalasi_tahunan_persen=payload.eskalasi_tahunan_persen,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return _hasil_rab_out(hasil)


@router.post("/rab/skenario", response_model=RabSkenarioOut)
def post_rab_skenario(payload: RabSkenarioIn) -> RabSkenarioOut:
    """Bandingkan beberapa skenario asumsi variasi harga dan eskalasi."""
    try:
        lines = estimate_material(payload.luas_m2, payload.jumlah_lantai)
        prices = _harga_dari_payload(payload.prices)
        dasar = susun_rab_skenario(
            lines,
            prices,
            variasi_persen=payload.variasi_persen,
            tanggal_rencana=payload.tanggal_rencana,
            eskalasi_tahunan_persen=payload.eskalasi_tahunan_persen,
        )
        daftar = payload.skenario or [
            SkenarioRabIn(
                nama="Sesuai input",
                variasi_persen=payload.variasi_persen,
                tanggal_rencana=payload.tanggal_rencana,
                eskalasi_tahunan_persen=payload.eskalasi_tahunan_persen,
            )
        ]
        nama_terpakai: set[str] = set()
        hasil_skenario: list[SkenarioRabHasilOut] = []
        for skenario in daftar:
            nama = skenario.nama.strip()
            if not nama:
                raise ValueError("Nama skenario wajib diisi.")
            if nama in nama_terpakai:
                raise ValueError(f"Nama skenario '{nama}' dipakai lebih dari sekali.")
            nama_terpakai.add(nama)
            variasi = (
                payload.variasi_persen
                if skenario.variasi_persen is None
                else skenario.variasi_persen
            )
            tanggal = (
                payload.tanggal_rencana
                if skenario.tanggal_rencana is None
                else skenario.tanggal_rencana
            )
            laju = (
                payload.eskalasi_tahunan_persen
                if skenario.eskalasi_tahunan_persen is None
                else skenario.eskalasi_tahunan_persen
            )
            hasil = susun_rab_skenario(
                lines,
                prices,
                variasi_persen=variasi,
                tanggal_rencana=tanggal,
                eskalasi_tahunan_persen=laju,
            )
            hasil_skenario.append(_skenario_hasil_out(nama, hasil))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return RabSkenarioOut(
        skenario=hasil_skenario,
        dasar=_skenario_hasil_out("Dasar (input)", dasar),
        catatan=(
            "Setiap skenario memakai asumsi yang Anda isi sendiri. Perbandingan "
            "ini bukan ramalan harga dan bukan jaminan biaya."
        ),
        disclaimer=DISCLAIMER_ID,
        perkiraan_awal=True,
        label=PERKIRAAN_AWAL,
    )


def _validasi_daftar_asumsi(
    nilai: list[float],
    nama: str,
    batas: float,
) -> list[float]:
    if not nilai:
        raise ValueError(f"{nama} minimal berisi satu nilai.")
    if len(nilai) > 10:
        raise ValueError(f"{nama} maksimal 10 nilai.")
    hasil: list[float] = []
    for item in nilai:
        if (
            isinstance(item, bool)
            or not isinstance(item, (int, float))
            or not math.isfinite(item)
            or item < 0.0
            or item > batas
        ):
            raise ValueError(f"{nama} harus angka 0 s.d. {batas:g}.")
        hasil.append(float(item))
    return hasil


@router.post("/rab/sensitivitas", response_model=RabSensitivitasOut)
def post_rab_sensitivitas(payload: RabSensitivitasIn) -> RabSensitivitasOut:
    """Hitung matriks total RAB untuk kombinasi variasi harga dan eskalasi."""
    try:
        variasi_list = _validasi_daftar_asumsi(
            payload.variasi_persen_list, "variasi_persen_list", 50.0
        )
        eskalasi_list = _validasi_daftar_asumsi(
            payload.eskalasi_tahunan_persen_list,
            "eskalasi_tahunan_persen_list",
            100.0,
        )
        lines = estimate_material(payload.luas_m2, payload.jumlah_lantai)
        prices = _harga_dari_payload(payload.prices)
        kolom: list[HasilRabLengkap] = []
        for laju in eskalasi_list:
            kolom.append(
                susun_rab_skenario(
                    lines,
                    prices,
                    variasi_persen=0.0,
                    tanggal_rencana=payload.tanggal_rencana,
                    eskalasi_tahunan_persen=laju,
                )
            )
        sel: list[list[SelSensitivitasOut]] = []
        for variasi in variasi_list:
            baris: list[SelSensitivitasOut] = []
            for hasil_kolom in kolom:
                rentang = hitung_rentang_rab(hasil_kolom.lines, variasi)
                baris.append(
                    SelSensitivitasOut(
                        total=rentang.total,
                        total_min=rentang.total_min,
                        total_maks=rentang.total_maks,
                    )
                )
            sel.append(baris)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    eskalasi_berlaku = any(item.eskalasi.diterapkan for item in kolom)
    if payload.tanggal_rencana is None:
        catatan_eskalasi = "Tanggal rencana belum diisi sehingga kolom eskalasi belum diterapkan."
    elif not eskalasi_berlaku:
        catatan_eskalasi = (
            "Eskalasi 0% atau tanggal rencana tidak setelah tanggal harga; faktor eskalasi 1,00."
        )
    else:
        catatan_eskalasi = (
            "Eskalasi memakai faktor majemuk (1 + laju)^(hari/365,25) dari tanggal "
            "tiap harga ke tanggal rencana."
        )
    return RabSensitivitasOut(
        tanggal_rencana=payload.tanggal_rencana,
        variasi_persen=variasi_list,
        eskalasi_tahunan_persen=eskalasi_list,
        sel=sel,
        eskalasi_berlaku=eskalasi_berlaku,
        asumsi=(
            "Baris = asumsi variasi harga satuan +/-%; kolom = asumsi eskalasi tahunan. "
            f"{catatan_eskalasi} Nilai bukan interval kepercayaan statistik dan bukan "
            "jaminan harga pasar."
        ),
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
