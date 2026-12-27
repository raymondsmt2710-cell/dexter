"""Rute API studi kasus rumah saya (Tahap A: lokasi, lahan, penyimpanan)."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict

from structcollapse.api.auth import current_user_id
from structcollapse.storage.db import (
    delete_studi_kasus,
    get_studi_kasus,
    get_studi_kasus_row,
    list_studi_kasus_by_user,
    save_studi_kasus,
    update_studi_kasus,
)
from structcollapse.studikasus.model import (
    KETENTUAN_LOKAL,
    StudiKasusData,
    validate_patch_studi_kasus,
    validate_studi_kasus,
)

router = APIRouter(prefix="/api/studikasus", tags=["studi-kasus"])


class _StrictModel(BaseModel):
    """Model dasar yang menolak field tak dikenal dan angka tak hingga."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class KetentuanLokalOut(_StrictModel):
    status: str
    catatan: str


class StudiKasusOut(_StrictModel):
    id: int
    nama: str
    alamat: str
    latitude: float | None
    longitude: float | None
    sumber_koordinat: str | None
    panjang_m: float
    lebar_m: float
    arah_hadap: str
    kemiringan: str
    riwayat_banjir: str
    catatan: str
    dibuat_pada: datetime
    diperbarui_pada: datetime
    ketentuan_lokal: KetentuanLokalOut


class StudiKasusSummaryOut(_StrictModel):
    id: int
    nama: str
    alamat: str
    panjang_m: float
    lebar_m: float
    diperbarui_pada: datetime


class StudiKasusIn(_StrictModel):
    nama: str
    alamat: str = ""
    latitude: float | None = None
    longitude: float | None = None
    sumber_koordinat: str | None = None
    panjang_m: float
    lebar_m: float
    arah_hadap: str
    kemiringan: str
    riwayat_banjir: str | None = None
    catatan: str = ""


class StudiKasusPatchIn(_StrictModel):
    nama: str | None = None
    alamat: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    panjang_m: float | None = None
    lebar_m: float | None = None
    arah_hadap: str | None = None
    kemiringan: str | None = None
    riwayat_banjir: str | None = None
    catatan: str | None = None


def _wajib_masuk(request: Request) -> int:
    user_id = current_user_id(request)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Silakan masuk terlebih dahulu.")
    return user_id


def _ambil_studi(request: Request, studi_id: int) -> int:
    user_id = _wajib_masuk(request)
    record = get_studi_kasus(request.app.state.engine, studi_id)
    if record is None or record[1] != user_id:
        raise HTTPException(status_code=404, detail="Studi kasus tidak ditemukan.")
    return studi_id


def _studi_out(
    studi_id: int,
    data: StudiKasusData,
    *,
    dibuat_pada: datetime,
    diperbarui_pada: datetime,
) -> StudiKasusOut:
    return StudiKasusOut(
        id=studi_id,
        nama=data.nama,
        alamat=data.alamat,
        latitude=data.latitude,
        longitude=data.longitude,
        sumber_koordinat=data.sumber_koordinat,
        panjang_m=data.panjang_m,
        lebar_m=data.lebar_m,
        arah_hadap=data.arah_hadap,
        kemiringan=data.kemiringan,
        riwayat_banjir=data.riwayat_banjir,
        catatan=data.catatan,
        dibuat_pada=dibuat_pada,
        diperbarui_pada=diperbarui_pada,
        ketentuan_lokal=KetentuanLokalOut(**KETENTUAN_LOKAL),
    )


def _detail(request: Request, studi_id: int) -> StudiKasusOut:
    record = get_studi_kasus(request.app.state.engine, studi_id)
    assert record is not None
    row = get_studi_kasus_row(request.app.state.engine, studi_id)
    assert row is not None
    return _studi_out(
        studi_id,
        record[0],
        dibuat_pada=row["dibuat_pada"],
        diperbarui_pada=row["diperbarui_pada"],
    )


@router.post("", response_model=StudiKasusOut, status_code=201)
def post_studi_kasus(payload: StudiKasusIn, request: Request) -> StudiKasusOut:
    """Buat studi kasus lengkap milik pengguna yang sedang masuk."""
    user_id = _wajib_masuk(request)
    raw = payload.model_dump()
    if raw.get("riwayat_banjir") is None:
        raw.pop("riwayat_banjir", None)
    try:
        data = validate_studi_kasus(raw)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    studi_id = save_studi_kasus(request.app.state.engine, data, user_id=user_id)
    return _detail(request, studi_id)


@router.get("", response_model=list[StudiKasusSummaryOut])
def list_studi_kasus(request: Request) -> list[StudiKasusSummaryOut]:
    """Daftar studi kasus milik pengguna yang sedang masuk, terbaru dulu."""
    user_id = _wajib_masuk(request)
    engine = request.app.state.engine
    hasil: list[StudiKasusSummaryOut] = []
    for studi_id, data in list_studi_kasus_by_user(engine, user_id):
        row = get_studi_kasus_row(engine, studi_id)
        assert row is not None
        hasil.append(
            StudiKasusSummaryOut(
                id=studi_id,
                nama=data.nama,
                alamat=data.alamat,
                panjang_m=data.panjang_m,
                lebar_m=data.lebar_m,
                diperbarui_pada=row["diperbarui_pada"],
            )
        )
    return hasil


@router.get("/{studi_id}", response_model=StudiKasusOut)
def read_studi_kasus(studi_id: int, request: Request) -> StudiKasusOut:
    """Detail satu studi kasus milik pengguna."""
    _ambil_studi(request, studi_id)
    return _detail(request, studi_id)


@router.patch("/{studi_id}", response_model=StudiKasusOut)
def patch_studi_kasus(
    studi_id: int,
    payload: StudiKasusPatchIn,
    request: Request,
) -> StudiKasusOut:
    """Ubah sebagian field lokasi/lahan studi kasus milik pengguna."""
    _ambil_studi(request, studi_id)
    raw = payload.model_dump(exclude_unset=True)
    try:
        patch = validate_patch_studi_kasus(raw)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    updated = update_studi_kasus(request.app.state.engine, studi_id, patch)
    assert updated is not None
    return _detail(request, studi_id)


@router.delete("/{studi_id}", status_code=204)
def delete_studi_kasus_endpoint(studi_id: int, request: Request) -> Response:
    """Hapus permanen satu studi kasus milik pengguna."""
    _ambil_studi(request, studi_id)
    delete_studi_kasus(request.app.state.engine, studi_id)
    return Response(status_code=204)
