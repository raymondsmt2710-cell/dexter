"""Model data proyek, validasi input, dan penentuan komponen perhatian.

Validasi di sini adalah **lapis kedua**: form di frontend juga memeriksa, tetapi
API harus tetap menolak data tidak valid yang dikirim langsung. Semua pesan
kesalahan berbahasa Indonesia dan menyebut apa yang salah.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

FungsiBangunan = Literal["rumah_tinggal", "komersial", "industri", "publik"]
Prioritas = Literal["tinggi", "sedang"]

_FUNGSI_VALID: tuple[str, ...] = ("rumah_tinggal", "komersial", "industri", "publik")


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


def _teks_wajib(nilai: object, pesan: str) -> str:
    """Pastikan nilai teks tidak kosong; lempar ``ValueError`` bila kosong."""
    if not isinstance(nilai, str) or not nilai.strip():
        raise ValueError(pesan)
    return nilai.strip()


def validate_project(data: dict[str, object]) -> ProjectInput:
    """Validasi data proyek mentah dan kembalikan ``ProjectInput``.

    Args:
        data: Dict berisi field proyek.

    Returns:
        ``ProjectInput`` yang sudah tervalidasi.

    Raises:
        ValueError: Bila salah satu field tidak valid; pesan berbahasa Indonesia.
    """
    nama = _teks_wajib(data.get("nama"), "Nama wajib diisi.")

    fungsi = data.get("fungsi")
    if not isinstance(fungsi, str) or fungsi not in _FUNGSI_VALID:
        raise ValueError("fungsi bangunan tidak dikenal.")

    provinsi = _teks_wajib(data.get("provinsi"), "Provinsi wajib diisi.")
    kabupaten = _teks_wajib(data.get("kabupaten"), "Kabupaten wajib diisi.")

    luas = data.get("luas_m2")
    if not isinstance(luas, (int, float)) or isinstance(luas, bool) or luas <= 0:
        raise ValueError("Luas harus lebih dari 0 m².")

    lantai = data.get("jumlah_lantai")
    if not isinstance(lantai, int) or isinstance(lantai, bool) or lantai < 1:
        raise ValueError("Jumlah lantai harus minimal 1.")

    tinggi = data.get("tinggi_lantai_m")
    if not isinstance(tinggi, (int, float)) or isinstance(tinggi, bool) or tinggi <= 0:
        raise ValueError("Tinggi lantai harus lebih dari 0 m.")

    sistem = data.get("sistem_struktur")
    if not isinstance(sistem, str) or not sistem.strip():
        raise ValueError("Sistem struktur wajib diisi.")

    catatan = data.get("catatan", "")
    if not isinstance(catatan, str):
        catatan = ""

    return ProjectInput(
        nama=nama,
        fungsi=fungsi,  # type: ignore[arg-type]
        provinsi=provinsi,
        kabupaten=kabupaten,
        luas_m2=float(luas),
        jumlah_lantai=int(lantai),
        tinggi_lantai_m=float(tinggi),
        sistem_struktur=sistem.strip(),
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
