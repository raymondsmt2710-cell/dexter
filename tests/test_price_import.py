"""Tes impor harga CSV/XLSX: validasi jejak harga dan baris ditolak."""

from __future__ import annotations

import base64
from io import BytesIO

import pytest
from openpyxl import Workbook

from structcollapse.estimate.coefficients import KOEFISIEN
from structcollapse.estimate.price_import import (
    parse_harga,
    parse_harga_csv,
    parse_harga_xlsx,
    price_rows_for_display,
)

_SATUAN = {material: koef.satuan for material, koef in KOEFISIEN.items()}
_HEADER = "material,satuan,wilayah,harga,sumber,tanggal"


def _baris(material: str = "beton", harga: str = "1200000") -> str:
    return f"{material},{_SATUAN[material]},Semarang,{harga},Survei toko A,2026-12-20"


def _xlsx_bytes(rows: list[list[object]]) -> bytes:
    wb = Workbook()
    ws = wb.active
    for row in rows:
        ws.append(row)
    buffer = BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def test_csv_valid_mengurai_ribuan_dan_desimal() -> None:
    teks = _HEADER + "\n" + _baris(harga='"1.200.000"') + "\n" + _baris("besi", '"15.000,5"')
    hasil = parse_harga_csv(teks)
    assert hasil.semua_valid is True
    assert hasil.jumlah_valid == 2
    assert hasil.prices[0].harga == 1_200_000.0
    assert hasil.prices[1].harga == 15_000.5
    tampil = price_rows_for_display(hasil)
    assert tampil[0]["wilayah"] == "Semarang"
    assert tampil[0]["sumber"] == "Survei toko A"
    assert tampil[0]["tanggal"] == "2026-12-20"


def test_csv_titik_koma_dan_bom() -> None:
    teks = (
        "\ufeff" + _HEADER.replace(",", ";") + "\n" + _baris("beton", "1200000").replace(",", ";")
    )
    hasil = parse_harga_csv(teks)
    assert hasil.jumlah_valid == 1


def test_csv_baris_ditolak_dilaporkan_dan_valid_tetap_dipakai() -> None:
    teks = (
        _HEADER
        + "\n"
        + _baris()
        + "\n"
        + f"beton,{_SATUAN['beton']},Semarang,1200000,,2026-12-20\n"
        + "\n"
        + f"beton,{_SATUAN['beton']},Semarang,abc,Survei,2026-12-20\n"
        + _baris()
    )
    hasil = parse_harga_csv(teks)
    assert hasil.jumlah_valid == 1
    assert hasil.semua_valid is False
    assert len(hasil.ditolak) == 3
    alasan = " ".join(item.alasan for item in hasil.ditolak).lower()
    assert "sumber" in alasan
    assert "harga" in alasan
    assert "duplikat" in alasan


def test_csv_tanpa_baris_valid_ditolak() -> None:
    teks = _HEADER + "\nbeton,m2,Semarang,-5,Survei,2026-12-20\n"
    with pytest.raises(ValueError, match="Tidak ada harga valid"):
        parse_harga_csv(teks)


def test_csv_header_kosong_dan_ukuran() -> None:
    with pytest.raises(ValueError, match="Header wajib"):
        parse_harga_csv("material,wilayah\nbeton,Semarang\n")
    with pytest.raises(ValueError, match="kosong"):
        parse_harga_csv("  ")
    with pytest.raises(ValueError, match="terlalu besar"):
        parse_harga_csv("x" * 200_001)
    with pytest.raises(ValueError, match="header dan minimal"):
        parse_harga_csv(_HEADER)


def test_xlsx_valid_dan_base64() -> None:
    data = _xlsx_bytes(
        [
            ["material", "satuan", "wilayah", "harga", "sumber", "tanggal"],
            ["beton", _SATUAN["beton"], "Semarang", 1_200_000, "Survei B", "2026-12-20"],
        ]
    )
    hasil = parse_harga_xlsx(data)
    assert hasil.jumlah_valid == 1 and hasil.prices[0].harga == 1_200_000.0
    via = parse_harga(
        format="xlsx",
        xlsx_base64=base64.b64encode(data).decode("ascii"),
    )
    assert via.jumlah_valid == 1
    with pytest.raises(ValueError, match="base64"):
        parse_harga(format="xlsx", xlsx_base64="bukan base64!")
    with pytest.raises(ValueError, match="format"):
        parse_harga(format="pdf")


def test_xlsx_header_tidak_lengkap() -> None:
    data = _xlsx_bytes([["material", "harga"], ["beton", 1000]])
    with pytest.raises(ValueError, match="Header wajib"):
        parse_harga_xlsx(data)


def test_format_csv_wajib_teks() -> None:
    with pytest.raises(ValueError, match="wajib diberikan"):
        parse_harga(format="csv")
