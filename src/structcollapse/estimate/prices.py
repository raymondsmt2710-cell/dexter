"""Harga satuan material dengan jejak wilayah, sumber, dan tanggal.

Setiap harga **wajib** punya wilayah, sumber, dan tanggal. Tidak ada harga
tanpa jejak asal. Harga bawaan hanyalah contoh dan ditandai jelas.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from datetime import date

from structcollapse.estimate.coefficients import KOEFISIEN
from structcollapse.estimate.estimate import EstimateLine

_POLA_TANGGAL = re.compile(r"^\d{4}-\d{2}-\d{2}$")

_TANGGAL_CONTOH = "2026-12-03"
_SUMBER_CONTOH = "CONTOH - ganti dengan harga survei Anda"


@dataclass(frozen=True)
class PriceItem:
    """Satu harga satuan material beserta jejak asalnya.

    Attributes:
        material: Nama material (kunci, mis. ``"beton"``).
        satuan: Satuan harga, mis. ``"m³"``.
        wilayah: Wilayah berlakunya harga (mis. ``"Semarang"``).
        harga: Harga satuan dalam rupiah.
        sumber: Sumber harga (survei, toko, dsb.).
        tanggal: Tanggal harga berlaku (ISO ``YYYY-MM-DD``).
    """

    material: str
    satuan: str
    wilayah: str
    harga: float
    sumber: str
    tanggal: str


def _wajib(item: dict[str, object], field: str, pesan: str) -> str:
    """Ambil field teks wajib; lempar ``ValueError`` bila kosong."""
    nilai = item.get(field)
    if not isinstance(nilai, str) or not nilai.strip():
        raise ValueError(pesan)
    return nilai.strip()


def validate_price(item: dict[str, object]) -> PriceItem:
    """Validasi satu harga satuan mentah.

    Args:
        item: Dict dengan kunci ``material``, ``satuan``, ``wilayah``,
            ``harga``, ``sumber``, ``tanggal``.

    Returns:
        ``PriceItem`` yang sudah tervalidasi.

    Raises:
        ValueError: Bila wilayah, sumber, material, satuan, atau tanggal tidak
            valid, material tidak dikenal, satuan tidak sesuai, atau harga tidak
            berhingga / <= 0.
    """
    wilayah = _wajib(item, "wilayah", "wilayah wajib diisi.")
    sumber = _wajib(item, "sumber", "sumber harga wajib diisi.")
    tanggal = _wajib(item, "tanggal", "tanggal harga wajib diisi.")
    if not _POLA_TANGGAL.match(tanggal):
        raise ValueError("tanggal harus format YYYY-MM-DD yang valid.")
    try:
        date.fromisoformat(tanggal)
    except ValueError as exc:
        raise ValueError("tanggal harus format YYYY-MM-DD yang valid.") from exc

    harga = item.get("harga")
    if (
        not isinstance(harga, (int, float))
        or isinstance(harga, bool)
        or not math.isfinite(harga)
        or harga <= 0
    ):
        raise ValueError("harga harus angka berhingga lebih dari 0.")

    material = _wajib(item, "material", "material wajib diisi.")
    satuan = _wajib(item, "satuan", "satuan wajib diisi.")
    koef = KOEFISIEN.get(material)
    if koef is None:
        raise ValueError(f"material harga '{material}' tidak dikenal.")
    if satuan != koef.satuan:
        raise ValueError(
            f"satuan harga untuk material {material} harus {koef.satuan}, bukan {satuan}."
        )

    return PriceItem(
        material=material,
        satuan=satuan,
        wilayah=wilayah,
        harga=float(harga),
        sumber=sumber,
        tanggal=tanggal,
    )


DEFAULT_PRICES: tuple[PriceItem, ...] = (
    PriceItem("beton", "m³", "Contoh", 1_200_000.0, _SUMBER_CONTOH, _TANGGAL_CONTOH),
    PriceItem("besi", "kg", "Contoh", 15_000.0, _SUMBER_CONTOH, _TANGGAL_CONTOH),
    PriceItem("bata", "m²", "Contoh", 90_000.0, _SUMBER_CONTOH, _TANGGAL_CONTOH),
    PriceItem("semen", "kg", "Contoh", 1_500.0, _SUMBER_CONTOH, _TANGGAL_CONTOH),
    PriceItem("pasir", "m³", "Contoh", 300_000.0, _SUMBER_CONTOH, _TANGGAL_CONTOH),
)


def price_total(
    lines: list[EstimateLine],
    prices: list[PriceItem],
) -> tuple[list[dict[str, object]], float]:
    """Hitung subtotal tiap baris estimasi memakai harga yang dipilih.

    Args:
        lines: Baris estimasi material (dari :func:`estimate_material`).
        prices: Daftar harga satuan; dicocokkan berdasarkan ``material``.

    Returns:
        Tuple ``(rows, total)``: daftar baris berisi ``material``, ``volume``,
        ``satuan``, ``harga``, ``subtotal``, ``sumber``, ``wilayah``,
        ``tanggal``; plus total keseluruhan.

    Raises:
        ValueError: Bila ada material yang tidak punya harga, harga ganda,
            satuan tidak cocok, atau hasil tidak berhingga.
    """
    by_material: dict[str, PriceItem] = {}
    for p in prices:
        if p.material in by_material:
            raise ValueError(f"Harga untuk material {p.material} diberikan lebih dari sekali.")
        by_material[p.material] = p
    rows: list[dict[str, object]] = []
    total = 0.0
    for line in lines:
        price = by_material.get(line.material)
        if price is None:
            raise ValueError(f"Harga untuk material {line.material} belum ada.")
        if price.satuan != line.satuan:
            raise ValueError(
                f"satuan harga untuk material {line.material} harus {line.satuan}, "
                f"bukan {price.satuan}."
            )
        if not math.isfinite(price.harga) or price.harga <= 0:
            raise ValueError(f"Harga untuk material {line.material} harus angka berhingga > 0.")
        subtotal = line.volume * price.harga
        total += subtotal
        if not math.isfinite(subtotal) or not math.isfinite(total):
            raise ValueError(
                f"Hasil RAB untuk material {line.material} terlalu besar atau tidak valid; "
                "periksa volume dan harga."
            )
        rows.append(
            {
                "material": line.material,
                "volume": line.volume,
                "satuan": line.satuan,
                "harga": price.harga,
                "subtotal": subtotal,
                "sumber": price.sumber,
                "wilayah": price.wilayah,
                "tanggal": price.tanggal,
            }
        )
    return rows, total


__all__ = ["DEFAULT_PRICES", "PriceItem", "price_total", "validate_price"]
