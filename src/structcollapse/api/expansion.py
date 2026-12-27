"""Rute API perluasan Dexter: geologi/tanah, material, arsitektur, rekomendasi."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict

from structcollapse.geotech.official_sources import list_sources

router = APIRouter(prefix="/api", tags=["perluasan"])


class _StrictModel(BaseModel):
    """Model dasar yang menolak field tak dikenal dan angka tak hingga."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class SourceOut(_StrictModel):
    """Satu sumber resmi geologi/bahaya."""

    id: str
    nama: str
    institusi: str
    url: str
    jenis: list[str]
    kegunaan: str
    izin_penggunaan: str
    catatan: str


@router.get("/geologi/sumber", response_model=list[SourceOut])
def get_geologi_sumber() -> list[SourceOut]:
    """Daftar tautan sumber resmi geologi dan bahaya beserta status izinnya."""
    return [
        SourceOut(
            id=s.id,
            nama=s.nama,
            institusi=s.institusi,
            url=s.url,
            jenis=list(s.jenis),
            kegunaan=s.kegunaan,
            izin_penggunaan=s.izin_penggunaan,
            catatan=s.catatan,
        )
        for s in list_sources()
    ]


__all__ = ["router"]
