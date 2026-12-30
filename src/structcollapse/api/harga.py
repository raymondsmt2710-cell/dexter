"""Rute API impor harga satuan daerah dan riwayatnya.

Impor selalu memvalidasi jejak wilayah/sumber/tanggal. Bila pengguna sedang
masuk, batch dan entri valid disimpan sebagai riwayat miliknya; pengguna
anonim tetap dapat memvalidasi berkas tanpa menyimpan.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from structcollapse.api.auth import current_user_id
from structcollapse.api.ratelimit import periksa_batas
from structcollapse.estimate.price_import import (
    HasilImporHarga,
    parse_harga,
    price_rows_for_display,
)
from structcollapse.storage.db import (
    PriceImportBatchRecord,
    ambil_batch_harga,
    daftar_batch_harga,
    simpan_impor_harga,
)

router = APIRouter(prefix="/api/harga", tags=["harga"])


class _StrictModel(BaseModel):
    """Model dasar yang menolak field tak dikenal dan angka tak hingga."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class ImporHargaIn(_StrictModel):
    """Isi berkas impor harga (CSV teks atau Excel base64)."""

    format: Literal["csv", "xlsx"] = "csv"
    teks: str | None = None
    xlsx_base64: str | None = None
    nama_berkas: str = Field(default="", max_length=200)


class BarisHargaOut(_StrictModel):
    """Satu harga satuan tervalidasi."""

    material: str
    satuan: str
    wilayah: str
    harga: float
    sumber: str
    tanggal: str


class BarisHargaDitolakOut(_StrictModel):
    """Satu baris impor yang ditolak."""

    baris: int
    alasan: str


class ImporHargaOut(_StrictModel):
    """Hasil validasi/penyimpanan impor harga."""

    harga: list[BarisHargaOut]
    ditolak: list[BarisHargaDitolakOut]
    jumlah_baris: int
    jumlah_valid: int
    semua_valid: bool
    tersimpan: bool
    batch_id: int | None
    catatan: str
    peringatan: list[str]


class BatchHargaOut(_StrictModel):
    """Metadata satu batch riwayat impor harga."""

    id: int
    nama_berkas: str
    format: str
    jumlah_baris: int
    jumlah_ditolak: int
    dibuat_pada: datetime


class BatchHargaDetailOut(BatchHargaOut):
    """Batch riwayat beserta seluruh harga tervalidasi."""

    harga: list[BarisHargaOut]


def _batch_out(record: PriceImportBatchRecord) -> BatchHargaOut:
    return BatchHargaOut(
        id=record.id,
        nama_berkas=record.nama_berkas,
        format=record.format,
        jumlah_baris=record.jumlah_baris,
        jumlah_ditolak=record.jumlah_ditolak,
        dibuat_pada=record.dibuat_pada,
    )


def _harga_out(hasil: HasilImporHarga) -> list[BarisHargaOut]:
    return [BarisHargaOut(**item) for item in price_rows_for_display(hasil)]


def _peringatan_harga(hasil: HasilImporHarga) -> list[str]:
    peringatan: list[str] = []
    if any(item.wilayah.strip().lower() == "contoh" for item in hasil.prices):
        peringatan.append(
            "Ada harga berlabel wilayah 'Contoh'; ganti dengan harga survei wilayah "
            "Anda sebelum dipakai."
        )
    wilayah = {item.wilayah.strip() for item in hasil.prices if item.wilayah.strip()}
    if len(wilayah) > 1:
        peringatan.append(
            "Berkas memuat lebih dari satu wilayah: "
            + ", ".join(sorted(wilayah))
            + ". Pastikan pencampuran wilayah disengaja."
        )
    return peringatan


@router.post("/impor", response_model=ImporHargaOut)
def post_impor_harga(payload: ImporHargaIn, request: Request) -> ImporHargaOut:
    """Validasi impor harga; simpan sebagai riwayat bila pengguna masuk."""
    periksa_batas(request, "impor", 30, 60.0)
    try:
        hasil = parse_harga(
            format=payload.format,
            teks=payload.teks,
            xlsx_base64=payload.xlsx_base64,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    user_id = current_user_id(request)
    batch_id: int | None = None
    tersimpan = False
    if user_id is not None:
        batch_id = simpan_impor_harga(
            request.app.state.engine,
            user_id=user_id,
            nama_berkas=payload.nama_berkas,
            format=payload.format,
            prices=hasil.prices,
            jumlah_ditolak=len(hasil.ditolak),
        )
        tersimpan = True
    catatan = (
        "Harga valid disimpan ke riwayat akun Anda."
        if tersimpan
        else "Harga tervalidasi tetapi tidak disimpan karena Anda belum masuk."
    )
    return ImporHargaOut(
        harga=_harga_out(hasil),
        ditolak=[
            BarisHargaDitolakOut(baris=item.baris, alasan=item.alasan) for item in hasil.ditolak
        ],
        jumlah_baris=hasil.jumlah_baris,
        jumlah_valid=hasil.jumlah_valid,
        semua_valid=hasil.semua_valid,
        tersimpan=tersimpan,
        batch_id=batch_id,
        catatan=catatan,
        peringatan=_peringatan_harga(hasil),
    )


@router.get("/riwayat", response_model=list[BatchHargaOut])
def get_riwayat_harga(request: Request) -> list[BatchHargaOut]:
    """Daftar batch impor harga milik pengguna yang sedang masuk."""
    user_id = current_user_id(request)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Silakan masuk terlebih dahulu.")
    return [_batch_out(item) for item in daftar_batch_harga(request.app.state.engine, user_id)]


@router.get("/riwayat/{batch_id}", response_model=BatchHargaDetailOut)
def get_detail_riwayat_harga(batch_id: int, request: Request) -> BatchHargaDetailOut:
    """Detail satu batch impor harga milik pengguna."""
    user_id = current_user_id(request)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Silakan masuk terlebih dahulu.")
    hasil: tuple[PriceImportBatchRecord, list[Any]] | None = ambil_batch_harga(
        request.app.state.engine, batch_id, user_id
    )
    if hasil is None:
        raise HTTPException(status_code=404, detail="Riwayat impor harga tidak ditemukan.")
    batch, prices = hasil
    return BatchHargaDetailOut(
        **_batch_out(batch).model_dump(),
        harga=[
            BarisHargaOut(
                material=price.material,
                satuan=price.satuan,
                wilayah=price.wilayah,
                harga=price.harga,
                sumber=price.sumber,
                tanggal=price.tanggal,
            )
            for price in prices
        ],
    )


__all__ = ["router"]
