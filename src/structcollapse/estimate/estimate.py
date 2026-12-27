"""Mesin estimasi material berbasis koefisien per m² lantai.

Semua hasil adalah **perkiraan awal**. Setiap baris menyertakan rumus, asumsi,
dan satuan agar pengguna bisa memeriksa dari mana angkanya datang.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from structcollapse.estimate.coefficients import KOEFISIEN, Koefisien

PERKIRAAN_AWAL = "perkiraan awal"

_KOMPONEN_PER_MATERIAL: dict[str, str] = {
    "beton": "struktur",
    "besi": "struktur",
    "bata": "dinding",
    "semen": "dinding",
    "pasir": "struktur",
}


@dataclass(frozen=True)
class EstimateLine:
    """Satu baris estimasi material.

    Attributes:
        komponen: Kelompok komponen (mis. ``"struktur"``).
        material: Nama material.
        volume: Perkiraan volume/jumlah material.
        satuan: Satuan volume material.
        rumus: Rumus yang dipakai, sebagai teks.
        asumsi: Asumsi yang dipakai (termasuk angka koefisien).
    """

    komponen: str
    material: str
    volume: float
    satuan: str
    rumus: str
    asumsi: str


def estimate_material(
    luas_m2: float,
    jumlah_lantai: int,
    koef: dict[str, Koefisien] | None = None,
) -> list[EstimateLine]:
    """Hitung perkiraan volume material untuk sebuah proyek.

    Args:
        luas_m2: Luas lantai per lantai, dalam m². Harus > 0.
        jumlah_lantai: Jumlah lantai. Harus >= 1.
        koef: Kamus koefisien; ``None`` memakai ``KOEFISIEN`` bawaan.

    Returns:
        Daftar ``EstimateLine`` satu baris per material.

    Raises:
        ValueError: Bila ``luas_m2`` <= 0 atau ``jumlah_lantai`` < 1.
    """
    if (
        not isinstance(luas_m2, (int, float))
        or isinstance(luas_m2, bool)
        or not math.isfinite(luas_m2)
        or luas_m2 <= 0
    ):
        raise ValueError("Luas harus angka berhingga lebih dari 0 m².")
    if not isinstance(jumlah_lantai, int) or isinstance(jumlah_lantai, bool) or jumlah_lantai < 1:
        raise ValueError("Jumlah lantai harus bilangan bulat minimal 1.")

    tabel = KOEFISIEN if koef is None else koef
    baris: list[EstimateLine] = []
    for material, k in tabel.items():
        volume = k.per_m2 * luas_m2 * jumlah_lantai
        if not math.isfinite(volume):
            raise ValueError(
                f"Hasil estimasi {material} terlalu besar atau tidak valid; "
                "periksa luas dan lantai."
            )
        baris.append(
            EstimateLine(
                komponen=_KOMPONEN_PER_MATERIAL.get(material, "struktur"),
                material=material,
                volume=volume,
                satuan=k.satuan,
                rumus=(
                    f"volume = per_m2 x luas x lantai = {k.per_m2} x {luas_m2} x {jumlah_lantai}"
                ),
                asumsi=(
                    f"Koefisien {material} = {k.per_m2} {k.satuan}/m² lantai "
                    f"(parameter awal yang bisa diubah, bukan ketentuan SNI). "
                    f"Hasil adalah {PERKIRAAN_AWAL}."
                ),
            )
        )
    return baris


__all__ = ["PERKIRAAN_AWAL", "EstimateLine", "estimate_material"]
