"""Model data proyek, validasi input, dan penentuan komponen perhatian.

Validasi di sini adalah **lapis kedua**: form di frontend juga memeriksa, tetapi
API harus tetap menolak data tidak valid yang dikirim langsung. Semua pesan
kesalahan berbahasa Indonesia dan menyebut apa yang salah.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Literal

FungsiBangunan = Literal["rumah_tinggal", "komersial", "industri", "publik"]
Prioritas = Literal["tinggi", "sedang"]

_FUNGSI_VALID: tuple[str, ...] = ("rumah_tinggal", "komersial", "industri", "publik")

# Batas panjang mengikuti kolom ORM (lihat storage/models.py).
_BATAS_NAMA = 200
_BATAS_WILAYAH = 120
_BATAS_SISTEM = 80
_BATAS_CATATAN = 2000

# Tolak karakter kontrol (kecuali tab, baris baru, carriage return) agar teks
# aman ditulis ke PDF/Excel dan tidak memotong tampilan.
_KARAKTER_KONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


@dataclass(frozen=True)
class ProjectInput:
    """Data proyek yang sudah tervalidasi.

    Attributes:
        nama: Nama proyek.
        fungsi: Fungsi bangunan (salah satu ``FungsiBangunan``).
        provinsi: Nama provinsi lokasi proyek.
        kabupaten: Nama kabupaten/kota lokasi proyek.
        luas_m2: Luas lantai total, dalam m².
        jumlah_lantai: Jumlah lantai.
        tinggi_lantai_m: Tinggi antar lantai, dalam meter.
        sistem_struktur: Jenis sistem struktur, mis. ``"rangka_beton"``.
        catatan: Catatan bebas pengguna.
    """

    nama: str
    fungsi: FungsiBangunan
    provinsi: str
    kabupaten: str
    luas_m2: float
    jumlah_lantai: int
    tinggi_lantai_m: float
    sistem_struktur: str
    catatan: str


@dataclass(frozen=True)
class KomponenPerhatian:
    """Satu komponen struktur yang perlu diperhatikan pada proyek.

    Attributes:
        kode: Kode komponen (mis. ``"pondasi"``).
        judul: Nama komponen untuk ditampilkan.
        alasan: Alasan komponen ini perlu diperhatikan.
        prioritas: ``"tinggi"`` atau ``"sedang"``.
    """

    kode: str
    judul: str
    alasan: str
    prioritas: Prioritas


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


def _angka_berhingga_positif(nilai: object, pesan: str) -> float:
    """Pastikan angka berhingga dan > 0."""
    if (
        not isinstance(nilai, (int, float))
        or isinstance(nilai, bool)
        or not math.isfinite(nilai)
        or nilai <= 0
    ):
        raise ValueError(pesan)
    return float(nilai)


def validate_project(data: dict[str, object]) -> ProjectInput:
    """Validasi data proyek mentah dan kembalikan ``ProjectInput``.

    Args:
        data: Dict berisi field proyek.

    Returns:
        ``ProjectInput`` yang sudah tervalidasi.

    Raises:
        ValueError: Bila salah satu field tidak valid; pesan berbahasa Indonesia.
    """
    nama = _teks_wajib(data.get("nama"), "Nama wajib diisi.", label="Nama", batas=_BATAS_NAMA)

    fungsi = data.get("fungsi")
    if not isinstance(fungsi, str) or fungsi not in _FUNGSI_VALID:
        raise ValueError("fungsi bangunan tidak dikenal.")

    provinsi = _teks_wajib(
        data.get("provinsi"), "Provinsi wajib diisi.", label="Provinsi", batas=_BATAS_WILAYAH
    )
    kabupaten = _teks_wajib(
        data.get("kabupaten"),
        "Kabupaten wajib diisi.",
        label="Kabupaten",
        batas=_BATAS_WILAYAH,
    )

    luas = _angka_berhingga_positif(data.get("luas_m2"), "Luas harus lebih dari 0 m².")

    lantai = data.get("jumlah_lantai")
    if not isinstance(lantai, int) or isinstance(lantai, bool) or lantai < 1:
        raise ValueError("Jumlah lantai harus minimal 1.")

    tinggi = _angka_berhingga_positif(
        data.get("tinggi_lantai_m"), "Tinggi lantai harus lebih dari 0 m."
    )

    sistem = _teks_wajib(
        data.get("sistem_struktur"),
        "Sistem struktur wajib diisi.",
        label="Sistem struktur",
        batas=_BATAS_SISTEM,
    )

    mentah_catatan = data.get("catatan", "")
    catatan = (
        _periksa_teks(mentah_catatan, "Catatan", _BATAS_CATATAN)
        if isinstance(mentah_catatan, str) and mentah_catatan
        else ""
    )

    return ProjectInput(
        nama=nama,
        fungsi=fungsi,  # type: ignore[arg-type]
        provinsi=provinsi,
        kabupaten=kabupaten,
        luas_m2=luas,
        jumlah_lantai=int(lantai),
        tinggi_lantai_m=tinggi,
        sistem_struktur=sistem,
        catatan=catatan,
    )


def components_of_concern(project: ProjectInput) -> list[KomponenPerhatian]:
    """Tentukan komponen struktur yang perlu diperhatikan untuk proyek.

    Semua komponen utama selalu dikembalikan; prioritas ``"tinggi"`` untuk
    pondasi dan kolom bila bangunan 3 lantai atau lebih, atau luas > 200 m².
    """
    tinggi_risiko = project.jumlah_lantai >= 3 or project.luas_m2 > 200
    prioritas_utama: Prioritas = "tinggi" if tinggi_risiko else "sedang"
    prioritas_lain: Prioritas = "sedang"

    return [
        KomponenPerhatian(
            kode="pondasi",
            judul="Pondasi",
            alasan="Menyalurkan beban seluruh bangunan ke tanah.",
            prioritas=prioritas_utama,
        ),
        KomponenPerhatian(
            kode="sloof",
            judul="Sloof",
            alasan="Mengikat pondasi dan kolom di bagian bawah.",
            prioritas=prioritas_lain,
        ),
        KomponenPerhatian(
            kode="kolom",
            judul="Kolom",
            alasan="Menerima beban aksial dan lentur; kritis untuk stabilitas.",
            prioritas=prioritas_utama,
        ),
        KomponenPerhatian(
            kode="balok",
            judul="Balok",
            alasan="Memikul beban lentur dari pelat dan dinding.",
            prioritas=prioritas_lain,
        ),
        KomponenPerhatian(
            kode="pelat",
            judul="Pelat",
            alasan="Memikul beban lantai dan menyalurkannya ke balok.",
            prioritas=prioritas_lain,
        ),
        KomponenPerhatian(
            kode="atap",
            judul="Rangka Atap",
            alasan="Memikul beban atap dan beban angin.",
            prioritas=prioritas_lain,
        ),
    ]


__all__ = [
    "FungsiBangunan",
    "KomponenPerhatian",
    "Prioritas",
    "ProjectInput",
    "components_of_concern",
    "validate_project",
]
