"""Validasi data kawasan multi-unit.

Kawasan adalah wadah lokasi/tapak yang menampung beberapa proyek unit. Modul
ini hanya memvalidasi data kawasan; setiap unit tetap divalidasi dengan
``validate_project`` agar aturan proyek tunggal tidak terduplikasi.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Literal

JenisKawasan = Literal["sekolah", "perumahan", "campuran", "lainnya"]
JENIS_KAWASAN_VALID: tuple[str, ...] = ("sekolah", "perumahan", "campuran", "lainnya")

_BATAS_NAMA = 200
_BATAS_JENIS = 20
_BATAS_ALAMAT = 300
_BATAS_WILAYAH = 120
_BATAS_CATATAN = 2000

_KARAKTER_KONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


@dataclass(frozen=True)
class KawasanInput:
    """Data kawasan yang sudah tervalidasi.

    Attributes:
        nama: Nama kawasan.
        jenis: Jenis kawasan (salah satu ``JenisKawasan``).
        alamat: Alamat tapak opsional.
        provinsi: Nama provinsi lokasi kawasan.
        kabupaten: Nama kabupaten/kota lokasi kawasan.
        luas_tanah_m2: Luas tanah opsional; ``None`` bila belum diketahui.
        catatan: Catatan bebas opsional.
    """

    nama: str
    jenis: JenisKawasan
    alamat: str
    provinsi: str
    kabupaten: str
    luas_tanah_m2: float | None
    catatan: str


def _periksa_teks(nilai: str, label: str, batas: int) -> str:
    """Pastikan teks bebas karakter kontrol dan tidak melebihi batas kolom."""
    if _KARAKTER_KONTROL.search(nilai):
        raise ValueError(f"{label} mengandung karakter kontrol yang tidak diizinkan.")
    teks = nilai.strip()
    if len(teks) > batas:
        raise ValueError(f"{label} maksimal {batas} karakter.")
    return teks


def _teks_wajib(nilai: object, pesan: str, *, label: str, batas: int) -> str:
    """Pastikan nilai teks wajib valid; lempar ``ValueError`` bila tidak."""
    if not isinstance(nilai, str) or not nilai.strip():
        raise ValueError(pesan)
    return _periksa_teks(nilai, label, batas)


def _teks_opsional(nilai: object, *, label: str, batas: int) -> str:
    """Validasi teks opsional; nilai kosong/None menjadi string kosong."""
    if nilai is None:
        return ""
    if not isinstance(nilai, str):
        raise ValueError(f"{label} harus berupa teks.")
    if not nilai:
        return ""
    return _periksa_teks(nilai, label, batas)


def _luas_opsional(nilai: object) -> float | None:
    """Validasi luas tanah opsional: ``None`` atau angka berhingga > 0."""
    if nilai is None:
        return None
    if (
        not isinstance(nilai, (int, float))
        or isinstance(nilai, bool)
        or not math.isfinite(nilai)
    ):
        raise ValueError("Luas tanah harus angka berhingga atau dikosongkan.")
    if nilai <= 0:
        raise ValueError("Luas tanah harus lebih dari 0 m² atau dikosongkan.")
    return float(nilai)


def validate_kawasan(data: dict[str, object]) -> KawasanInput:
    """Validasi data kawasan mentah dan kembalikan ``KawasanInput``.

    Args:
        data: Dict berisi field kawasan.

    Returns:
        ``KawasanInput`` yang sudah tervalidasi.

    Raises:
        ValueError: Bila salah satu field tidak valid; pesan berbahasa Indonesia.
    """
    nama = _teks_wajib(
        data.get("nama"),
        "Nama kawasan wajib diisi.",
        label="Nama kawasan",
        batas=_BATAS_NAMA,
    )

    jenis = data.get("jenis")
    if not isinstance(jenis, str) or jenis not in JENIS_KAWASAN_VALID:
        raise ValueError("Jenis kawasan tidak dikenal.")

    alamat = _teks_opsional(data.get("alamat"), label="Alamat", batas=_BATAS_ALAMAT)
    provinsi = _teks_wajib(
        data.get("provinsi"),
        "Provinsi wajib diisi.",
        label="Provinsi",
        batas=_BATAS_WILAYAH,
    )
    kabupaten = _teks_wajib(
        data.get("kabupaten"),
        "Kabupaten/kota wajib diisi.",
        label="Kabupaten/kota",
        batas=_BATAS_WILAYAH,
    )
    luas_tanah_m2 = _luas_opsional(data.get("luas_tanah_m2"))
    catatan = _teks_opsional(data.get("catatan"), label="Catatan", batas=_BATAS_CATATAN)

    return KawasanInput(
        nama=nama,
        jenis=jenis,  # type: ignore[arg-type]
        alamat=alamat,
        provinsi=provinsi,
        kabupaten=kabupaten,
        luas_tanah_m2=luas_tanah_m2,
        catatan=catatan,
    )


__all__ = [
    "JENIS_KAWASAN_VALID",
    "JenisKawasan",
    "KawasanInput",
    "validate_kawasan",
]
