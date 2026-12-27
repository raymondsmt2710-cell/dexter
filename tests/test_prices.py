"""Tes harga satuan dengan jejak wilayah, sumber, dan tanggal."""

import pytest

from structcollapse.estimate.estimate import estimate_material
from structcollapse.estimate.prices import DEFAULT_PRICES, price_total, validate_price


def test_harga_tanpa_wilayah_ditolak() -> None:
    with pytest.raises(ValueError, match="wilayah"):
        validate_price(
            {
                "material": "beton",
                "satuan": "m³",
                "wilayah": "",
                "harga": 1000.0,
                "sumber": "survei",
                "tanggal": "2026-12-03",
            }
        )


def test_harga_tanpa_sumber_ditolak() -> None:
    with pytest.raises(ValueError, match="sumber"):
        validate_price(
            {
                "material": "beton",
                "satuan": "m³",
                "wilayah": "Semarang",
                "harga": 1000.0,
                "sumber": "",
                "tanggal": "2026-12-03",
            }
        )


def test_harga_tanpa_tanggal_ditolak() -> None:
    with pytest.raises(ValueError, match="tanggal"):
        validate_price(
            {
                "material": "beton",
                "satuan": "m³",
                "wilayah": "Semarang",
                "harga": 1000.0,
                "sumber": "survei",
                "tanggal": "",
            }
        )


def test_harga_nol_ditolak() -> None:
    with pytest.raises(ValueError, match="harga"):
        validate_price(
            {
                "material": "beton",
                "satuan": "m³",
                "wilayah": "Semarang",
                "harga": 0.0,
                "sumber": "survei",
                "tanggal": "2026-12-03",
            }
        )


def test_default_prices_punya_jejak() -> None:
    for p in DEFAULT_PRICES:
        assert p.wilayah and p.sumber and p.tanggal and p.harga > 0


def test_total_memakai_harga_yang_dipilih() -> None:
    lines = estimate_material(100.0, 1)
    rows, total = price_total(lines, list(DEFAULT_PRICES))
    assert rows and total > 0
    assert all("subtotal" in r and "sumber" in r for r in rows)
