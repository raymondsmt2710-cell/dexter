"""Penyusun RAB (Rencana Anggaran Biaya) perkiraan awal dari estimasi material.

Setiap baris menyertakan harga satuan beserta jejak wilayah, sumber, dan
tanggal. Total adalah **perkiraan awal**, bukan penawaran harga.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from structcollapse.estimate.estimate import PERKIRAAN_AWAL, EstimateLine
from structcollapse.estimate.prices import PriceItem


@dataclass(frozen=True)
class RabLine:
    """Satu baris RAB: volume material x harga satuan.

    Attributes:
        material: Nama material.
        volume: Volume/jumlah material.
        satuan: Satuan volume material.
        harga: Harga satuan dalam rupiah.
        subtotal: ``volume x harga`` dalam rupiah.
        sumber: Sumber harga.
        wilayah: Wilayah berlakunya harga.
        tanggal: Tanggal harga (ISO ``YYYY-MM-DD``).
        rumus: Rumus subtotal yang ditampilkan ke pengguna.
        asumsi: Asumsi perhitungan/pemakaian harga.
    """

    material: str
    volume: float
    satuan: str
    harga: float
    subtotal: float
    sumber: str
    wilayah: str
    tanggal: str
    rumus: str
    asumsi: str
    harga_dasar: float | None = None
    faktor_eskalasi: float = 1.0
    durasi_eskalasi_hari: int = 0


def susun_rab(
    lines: list[EstimateLine],
    prices: list[PriceItem],
) -> tuple[list[RabLine], float]:
    """Hitung subtotal tiap baris estimasi dan total RAB.

    Args:
        lines: Baris estimasi material (mis. dari ``estimate_material``).
        prices: Daftar harga satuan; dicocokkan berdasarkan ``material``.

    Returns:
        Tuple ``(baris_rab, total)``.

    Raises:
        ValueError: Bila ada material yang belum punya harga, harga ganda,
            satuan tidak cocok, atau hasil tidak berhingga.
    """
    by_material: dict[str, PriceItem] = {}
    for p in prices:
        if p.material in by_material:
            raise ValueError(f"Harga untuk material {p.material} diberikan lebih dari sekali.")
        by_material[p.material] = p
    rab: list[RabLine] = []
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
        rab.append(
            RabLine(
                material=line.material,
                volume=line.volume,
                satuan=line.satuan,
                harga=price.harga,
                subtotal=subtotal,
                sumber=price.sumber,
                wilayah=price.wilayah,
                tanggal=price.tanggal,
                rumus=(
                    f"subtotal = volume x harga = {line.volume:.2f} {line.satuan} x "
                    f"Rp{price.harga:,.0f} = Rp{subtotal:,.0f}"
                ),
                asumsi=(
                    f"{line.asumsi} Harga dari {price.wilayah} ({price.sumber}, "
                    f"{price.tanggal}); hasil adalah {PERKIRAAN_AWAL}."
                ),
            )
        )
    return rab, total


__all__ = ["RabLine", "susun_rab"]
