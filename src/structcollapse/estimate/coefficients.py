"""Koefisien estimasi material per m² lantai.

PENTING: nilai di sini adalah **parameter awal yang bisa diubah**, bukan
ketentuan SNI dan bukan angka yang disahkan. Pengguna bisa mengganti koefisien;
nilai yang dipakai selalu disebut di setiap baris estimasi.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Koefisien:
    """Satu koefisien estimasi material per m² lantai.

    Attributes:
        material: Nama material (kunci).
        satuan: Satuan volume material, mis. ``"m³"``.
        per_m2: Jumlah material per m² lantai.
        catatan: Penjelasan asal/status koefisien.
        editable: Apakah pengguna boleh mengganti nilai.
    """

    material: str
    satuan: str
    per_m2: float
    catatan: str
    editable: bool = True


_CATATAN = (
    "Koefisien awal yang bisa diubah - bukan ketentuan SNI. Ganti dengan angka proyek/survei Anda."
)

KOEFISIEN: dict[str, Koefisien] = {
    "beton": Koefisien("beton", "m³", 0.30, _CATATAN),
    "besi": Koefisien("besi", "kg", 15.0, _CATATAN),
    "bata": Koefisien("bata", "m²", 1.0, _CATATAN),
    "semen": Koefisien("semen", "kg", 20.0, _CATATAN),
    "pasir": Koefisien("pasir", "m³", 0.05, _CATATAN),
}


__all__ = ["KOEFISIEN", "Koefisien"]
