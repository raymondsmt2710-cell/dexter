"""Rute API Dexter: standar, panduan, proyek, dan estimasi material.

Semua angka di sini adalah perkiraan awal. Domain murni (guide, standards,
assessment, estimate) tidak mengimpor modul ini; lapisan ini hanya merakit
request/response.
"""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from structcollapse import DISCLAIMER_ID
from structcollapse.api.auth import current_user_id
from structcollapse.assessment.project import (
    ProjectInput,
    components_of_concern,
    validate_project,
)
from structcollapse.estimate.estimate import PERKIRAAN_AWAL, estimate_material
from structcollapse.guide.content import get_article, list_articles
from structcollapse.standards.references import STANDARD_REFS
from structcollapse.storage.db import (
    get_project_with_owner,
    list_projects_by_user,
    save_project,
)

router = APIRouter(prefix="/api", tags=["dexter"])


class _StrictModel(BaseModel):
    """Model dasar yang menolak field tak dikenal."""

    model_config = ConfigDict(extra="forbid")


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


@router.post("/estimasi", response_model=EstimateOut)
def post_estimasi(payload: EstimateIn) -> EstimateOut:
    """Hitung perkiraan awal volume material."""
    lines = estimate_material(payload.luas_m2, payload.jumlah_lantai)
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
