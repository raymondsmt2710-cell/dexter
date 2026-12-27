"""Harga satuan material dengan jejak wilayah, sumber, dan tanggal.

Setiap harga **wajib** punya wilayah, sumber, dan tanggal. Tidak ada harga
tanpa jejak asal. Harga bawaan hanyalah contoh dan ditandai jelas.
"""

from __future__ import annotations

from dataclasses import dataclass

from structcollapse.estimate.estimate import EstimateLine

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
        ValueError: Bila wilayah, sumber, atau tanggal kosong, atau harga <= 0.
    """
    wilayah = _wajib(item, "wilayah", "wilayah wajib diisi.")
    sumber = _wajib(item, "sumber", "sumber harga wajib diisi.")
    tanggal = _wajib(item, "tanggal", "tanggal harga wajib diisi.")

    harga = item.get("harga")
    if not isinstance(harga, (int, float)) or isinstance(harga, bool) or harga <= 0:
        raise ValueError("harga harus lebih dari 0.")

    material = _wajib(item, "material", "material wajib diisi.")
    satuan = _wajib(item, "satuan", "satuan wajib diisi.")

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
        ValueError: Bila ada material yang tidak punya harga.
    """
    by_material = {p.material: p for p in prices}
    rows: list[dict[str, object]] = []
    total = 0.0
    for line in lines:
        price = by_material.get(line.material)
        if price is None:
            raise ValueError(f"Harga untuk material {line.material} belum ada.")
        subtotal = line.volume * price.harga
        total += subtotal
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
