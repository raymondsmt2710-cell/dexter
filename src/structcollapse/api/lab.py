"""Rute API cek awal SNI dan impor data uji tanah.

Kedua fitur hanya memvalidasi/mengelompokkan data pengguna. Cek awal bukan
pernyataan kepatuhan SNI, dan impor tanah tidak menyimpulkan jenis/dimensi
pondasi.
"""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from structcollapse.api.ratelimit import periksa_batas
from structcollapse.geotech.soil_import import parse_tanah, soil_rows_for_display
from structcollapse.standards.precheck import periksa_awal_sni

router = APIRouter(prefix="/api", tags=["pemeriksaan"])


class _StrictModel(BaseModel):
    """Model dasar yang menolak field tak dikenal dan angka tak hingga."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class PrecheckIn(_StrictModel):
    """Parameter model rangka untuk cek awal kelengkapan SNI."""

    n_bays_x: int = Field(ge=1, le=10)
    n_bays_z: int = Field(ge=1, le=10)
    n_stories: int = Field(ge=1, le=10)
    bay_width_x: float = Field(gt=0.0, le=100.0)
    bay_width_z: float = Field(gt=0.0, le=100.0)
    story_height: float = Field(gt=0.0, le=20.0)
    gravity_per_floor_node: float = Field(ge=0.0, le=1.0e9)
    lateral_top: float = Field(ge=0.0, le=1.0e9)
    lateral_direction: Literal["X", "Z"] = "X"
    support_type: Literal["fixed", "pinned"] = "fixed"


class PrecheckItemOut(_StrictModel):
    """Satu butir cek awal."""

    kode: str
    judul: str
    status: Literal["lulus", "perlu_diperiksa", "belum_cukup_data"]
    pesan: str
    rujukan: str
    status_rujukan: str


class PrecheckOut(_StrictModel):
    """Hasil cek awal SNI."""

    items: list[PrecheckItemOut]
    ringkasan: str
    catatan: str
    perkiraan_awal: bool = True
    label: str = "perkiraan awal"


class ImporTanahIn(_StrictModel):
    """Isi berkas impor data tanah (CSV teks atau Excel base64)."""

    format: Literal["csv", "xlsx"] = "csv"
    teks: str | None = None
    xlsx_base64: str | None = None
    nama_berkas: str = Field(default="", max_length=200)


class BacaanTanahOut(_StrictModel):
    """Satu bacaan tanah."""

    kedalaman_m: float
    nilai: float


class SeriTanahOut(_StrictModel):
    """Seri bacaan untuk satu titik dan jenis uji."""

    titik: str
    jenis: str
    satuan: str
    bacaan: list[BacaanTanahOut]


class BarisTanahDitolakOut(_StrictModel):
    """Baris impor tanah yang ditolak."""

    baris: int
    alasan: str


class ImporTanahOut(_StrictModel):
    """Hasil impor data tanah tanpa kesimpulan pondasi."""

    seri: list[SeriTanahOut]
    ditolak: list[BarisTanahDitolakOut]
    jumlah_bacaan: int
    semua_valid: bool
    catatan: str
    perkiraan_awal: bool = True
    label: str = "perkiraan awal"


@router.post("/analisis/precheck", response_model=PrecheckOut)
def post_precheck(payload: PrecheckIn) -> PrecheckOut:
    """Cek awal kelengkapan data dan cakupan model elastis linier."""
    result = periksa_awal_sni(**payload.model_dump())
    return PrecheckOut(
        items=[
            PrecheckItemOut(
                kode=item.kode,
                judul=item.judul,
                status=item.status,
                pesan=item.pesan,
                rujukan=item.rujukan,
                status_rujukan=item.status_rujukan,
            )
            for item in result.items
        ],
        ringkasan=result.ringkasan,
        catatan=result.catatan,
    )


@router.post("/tanah/impor", response_model=ImporTanahOut)
def post_impor_tanah(payload: ImporTanahIn, request: Request) -> ImporTanahOut:
    """Impor bacaan sondir/CPT dan boring/SPT dari CSV atau Excel."""
    periksa_batas(request, "impor", 30, 60.0)
    try:
        hasil = parse_tanah(
            format=payload.format,
            teks=payload.teks,
            xlsx_base64=payload.xlsx_base64,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    seri = soil_rows_for_display(hasil)
    return ImporTanahOut(
        seri=[SeriTanahOut(**item) for item in seri],
        ditolak=[
            BarisTanahDitolakOut(baris=item.baris, alasan=item.alasan) for item in hasil.ditolak
        ],
        jumlah_bacaan=hasil.jumlah_bacaan,
        semua_valid=hasil.semua_valid,
        catatan=hasil.catatan,
    )


__all__ = ["router"]
