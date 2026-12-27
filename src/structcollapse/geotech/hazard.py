"""Kartu bahaya geologi berbasis status yang dicatat pengguna.

Dexter tidak menetapkan tingkat bahaya dari koordinat dan tidak menyalin data
resmi. Setiap kartu hanya menampilkan status/catatan yang diisi pengguna
beserta tautan sumber resmi yang wajib diperiksa sendiri.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from structcollapse.geotech.official_sources import OfficialSource, list_sources

HAZARD_KINDS: tuple[str, ...] = (
    "geologi",
    "gempa",
    "banjir",
    "longsor",
    "likuefaksi",
)
STATUS_BAHAYA: tuple[str, ...] = ("belum_dicek", "rendah", "sedang", "tinggi")

_JUDUL: dict[str, str] = {
    "geologi": "Geologi dan litologi",
    "gempa": "Gempa bumi",
    "banjir": "Banjir",
    "longsor": "Gerakan tanah / longsor",
    "likuefaksi": "Likuefaksi",
}
_PERINGATAN = (
    "Hanya untuk penyaringan awal; bukan penetapan tingkat bahaya resmi dari "
    "koordinat. Buka sumber resmi dan ikuti ketentuan penggunaannya."
)
_MAKS_CATATAN = 300


@dataclass(frozen=True)
class HazardCard:
    """Satu kartu bahaya untuk ditampilkan ke pengguna.

    Attributes:
        jenis: Salah satu ``HAZARD_KINDS``.
        judul: Judul tampilan kartu.
        status_pengguna: Status yang dicatat pengguna dari sumber resmi.
        catatan_pengguna: Catatan singkat pengguna (tanpa karakter kontrol).
        sumber_resmi: Tautan sumber resmi yang relevan.
        peringatan: Peringatan bahwa ini hanya penyaringan awal.
    """

    jenis: str
    judul: str
    status_pengguna: str
    catatan_pengguna: str
    sumber_resmi: tuple[OfficialSource, ...]
    peringatan: str


def _ada_kontrol(teks: str) -> bool:
    return any(ord(ch) < 32 or 127 <= ord(ch) <= 159 for ch in teks)


def _validasi_dict(raw: object, nama: str) -> Mapping[str, object]:
    if raw is None:
        return {}
    if not isinstance(raw, Mapping):
        raise ValueError(f"{nama} harus berupa objek.")
    return raw


def validate_status_bahaya(
    status: Mapping[str, str] | None,
    catatan: Mapping[str, str] | None,
) -> tuple[dict[str, str], dict[str, str]]:
    """Validasi status dan catatan bahaya yang diisi pengguna.

    Args:
        status: Peta jenis bahaya -> status (``belum_dicek``, ``rendah``,
            ``sedang``, ``tinggi``), atau ``None``.
        catatan: Peta jenis bahaya -> catatan maksimal 300 karakter tanpa
            karakter kontrol, atau ``None``.

    Returns:
        Pasangan ``(status_bersih, catatan_bersih)`` berisi hanya jenis yang
        dikenal. Jenis tanpa status akan ditampilkan sebagai ``belum_dicek``
        oleh :func:`buat_kartu_bahaya`.

    Raises:
        ValueError: Bila jenis tidak dikenal, status tidak dikenal, catatan
            bukan string, mengandung karakter kontrol, atau terlalu panjang.
    """
    status_raw = _validasi_dict(status, "status_bahaya")
    catatan_raw = _validasi_dict(catatan, "catatan_bahaya")

    status_bersih: dict[str, str] = {}
    for jenis, nilai in status_raw.items():
        if not isinstance(jenis, str) or jenis not in HAZARD_KINDS:
            raise ValueError(f"Jenis bahaya tidak dikenal: {jenis!r}.")
        if not isinstance(nilai, str):
            raise ValueError("Status bahaya harus berupa teks.")
        bersih = nilai.strip()
        if bersih not in STATUS_BAHAYA:
            raise ValueError(
                f"Status bahaya tidak dikenal: {nilai!r}. Pilih salah satu dari "
                f"{', '.join(STATUS_BAHAYA)}."
            )
        status_bersih[jenis] = bersih

    catatan_bersih: dict[str, str] = {}
    for jenis, nilai in catatan_raw.items():
        if not isinstance(jenis, str) or jenis not in HAZARD_KINDS:
            raise ValueError(f"Jenis bahaya tidak dikenal: {jenis!r}.")
        if not isinstance(nilai, str):
            raise ValueError("Catatan bahaya harus berupa teks.")
        if _ada_kontrol(nilai):
            raise ValueError("Catatan bahaya mengandung karakter kontrol.")
        bersih = nilai.strip()
        if len(bersih) > _MAKS_CATATAN:
            raise ValueError(f"Catatan bahaya maksimal {_MAKS_CATATAN} karakter.")
        catatan_bersih[jenis] = bersih

    return status_bersih, catatan_bersih


def buat_kartu_bahaya(
    status: Mapping[str, str] | None,
    catatan: Mapping[str, str] | None,
) -> list[HazardCard]:
    """Buat lima kartu bahaya dari status/catatan pengguna.

    Tingkat bahaya tidak pernah diturunkan dari koordinat atau lokasi.
    """
    status_bersih, catatan_bersih = validate_status_bahaya(status, catatan)
    kartu: list[HazardCard] = []
    for jenis in HAZARD_KINDS:
        sumber = tuple(list_sources(jenis))
        if not sumber:
            raise RuntimeError(f"Registry sumber resmi belum memuat jenis {jenis}.")
        kartu.append(
            HazardCard(
                jenis=jenis,
                judul=_JUDUL[jenis],
                status_pengguna=status_bersih.get(jenis, "belum_dicek"),
                catatan_pengguna=catatan_bersih.get(jenis, ""),
                sumber_resmi=sumber,
                peringatan=_PERINGATAN,
            )
        )
    return kartu


__all__ = [
    "HAZARD_KINDS",
    "STATUS_BAHAYA",
    "HazardCard",
    "buat_kartu_bahaya",
    "validate_status_bahaya",
]
