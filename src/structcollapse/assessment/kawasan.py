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

JenisZona = Literal[
    "pendidikan", "permukiman", "komersial", "pelayanan", "rekreasi", "infrastruktur"
]
JENIS_ZONA_VALID: tuple[str, ...] = (
    "pendidikan",
    "permukiman",
    "komersial",
    "pelayanan",
    "rekreasi",
    "infrastruktur",
)

JenisKoneksi = Literal["jalan_utama", "jalan_lingkungan", "pedestrian", "jalur_hijau"]
JENIS_KONEKSI_VALID: tuple[str, ...] = (
    "jalan_utama",
    "jalan_lingkungan",
    "pedestrian",
    "jalur_hijau",
)

_BATAS_NAMA = 200
_BATAS_JENIS = 20
_BATAS_ALAMAT = 300
_BATAS_WILAYAH = 120
_BATAS_CATATAN = 2000
_BATAS_CATATAN_KONEKSI = 500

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


def _luas_opsional(nilai: object, label: str = "Luas tanah") -> float | None:
    """Validasi luas opsional: ``None`` atau angka berhingga > 0."""
    if nilai is None:
        return None
    if not isinstance(nilai, (int, float)) or isinstance(nilai, bool) or not math.isfinite(nilai):
        raise ValueError(f"{label} harus angka berhingga atau dikosongkan.")
    if nilai <= 0:
        raise ValueError(f"{label} harus lebih dari 0 m² atau dikosongkan.")
    return float(nilai)


@dataclass(frozen=True)
class ZonaInput:
    """Data zona fungsional di dalam kawasan yang sudah tervalidasi.

    Attributes:
        nama: Nama zona.
        jenis: Jenis zona (salah satu 6 jenis kawasan terpadu).
        luas_m2: Luas zona opsional; ``None`` bila belum diketahui.
        posisi_x: Koordinat skematis 0-100 (bukan GIS), opsional.
        posisi_y: Koordinat skematis 0-100 (bukan GIS), opsional.
        catatan: Catatan bebas opsional.
    """

    nama: str
    jenis: JenisZona
    luas_m2: float | None
    posisi_x: float | None
    posisi_y: float | None
    catatan: str


@dataclass(frozen=True)
class ZonaKoneksiInput:
    """Data koneksi/adjacency antarzona yang sudah tervalidasi."""

    zona_a: int
    zona_b: int
    jenis: JenisKoneksi
    catatan: str


def _posisi_opsional(nilai: object, label: str) -> float | None:
    """Validasi koordinat skematis opsional 0-100."""
    if nilai is None:
        return None
    if not isinstance(nilai, (int, float)) or isinstance(nilai, bool) or not math.isfinite(nilai):
        raise ValueError(f"{label} harus angka berhingga 0-100 atau dikosongkan.")
    if nilai < 0 or nilai > 100:
        raise ValueError(f"{label} harus di antara 0 dan 100 (koordinat skematis).")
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


def validate_zona(data: dict[str, object]) -> ZonaInput:
    """Validasi data zona mentah dan kembalikan ``ZonaInput``."""
    nama = _teks_wajib(
        data.get("nama"),
        "Nama zona wajib diisi.",
        label="Nama zona",
        batas=_BATAS_NAMA,
    )
    jenis = data.get("jenis")
    if not isinstance(jenis, str) or jenis not in JENIS_ZONA_VALID:
        raise ValueError("Jenis zona tidak dikenal.")
    luas_m2 = _luas_opsional(data.get("luas_m2"), label="Luas zona")
    posisi_x = _posisi_opsional(data.get("posisi_x"), "Posisi X zona")
    posisi_y = _posisi_opsional(data.get("posisi_y"), "Posisi Y zona")
    catatan = _teks_opsional(data.get("catatan"), label="Catatan", batas=_BATAS_CATATAN)
    return ZonaInput(
        nama=nama,
        jenis=jenis,  # type: ignore[arg-type]
        luas_m2=luas_m2,
        posisi_x=posisi_x,
        posisi_y=posisi_y,
        catatan=catatan,
    )


def _id_zona(nilai: object, label: str) -> int:
    """Validasi id zona berupa bilangan bulat positif."""
    if not isinstance(nilai, int) or isinstance(nilai, bool) or nilai <= 0:
        raise ValueError(f"{label} harus id zona yang valid.")
    return nilai


def validate_zona_koneksi(
    data: dict[str, object], *, id_terpakai: set[int] | None = None
) -> ZonaKoneksiInput:
    """Validasi data koneksi antarzona dan kembalikan ``ZonaKoneksiInput``.

    Args:
        data: Dict berisi ``zona_a``, ``zona_b``, ``jenis``, ``catatan``.
        id_terpakai: Bila diberikan, kedua id zona wajib ada di dalamnya.

    Returns:
        ``ZonaKoneksiInput`` dengan urutan ``zona_a < zona_b``.
    """
    zona_a = _id_zona(data.get("zona_a"), "Zona A")
    zona_b = _id_zona(data.get("zona_b"), "Zona B")
    if zona_a == zona_b:
        raise ValueError("Zona A dan Zona B tidak boleh sama.")
    if id_terpakai is not None and (zona_a not in id_terpakai or zona_b not in id_terpakai):
        raise ValueError("Zona yang dihubungkan harus berada di kawasan yang sama.")
    if zona_a > zona_b:
        zona_a, zona_b = zona_b, zona_a
    jenis = data.get("jenis")
    if not isinstance(jenis, str) or jenis not in JENIS_KONEKSI_VALID:
        raise ValueError("Jenis koneksi tidak dikenal.")
    catatan = _teks_opsional(
        data.get("catatan"), label="Catatan koneksi", batas=_BATAS_CATATAN_KONEKSI
    )
    return ZonaKoneksiInput(
        zona_a=zona_a,
        zona_b=zona_b,
        jenis=jenis,  # type: ignore[arg-type]
        catatan=catatan,
    )


__all__ = [
    "JENIS_KAWASAN_VALID",
    "JENIS_KONEKSI_VALID",
    "JENIS_ZONA_VALID",
    "JenisKawasan",
    "JenisKoneksi",
    "JenisZona",
    "KawasanInput",
    "ZonaInput",
    "ZonaKoneksiInput",
    "validate_kawasan",
    "validate_zona",
    "validate_zona_koneksi",
]
