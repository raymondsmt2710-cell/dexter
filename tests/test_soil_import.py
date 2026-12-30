"""Tes impor data tanah: validasi, pengelompokan, dan tanpa kesimpulan pondasi."""

from __future__ import annotations

import base64
from io import BytesIO

import pytest
from openpyxl import Workbook

from structcollapse.geotech.soil_import import (
    parse_csv_tanah,
    parse_tanah,
    parse_xlsx_tanah,
    soil_rows_for_display,
)

_HEADER = "titik,jenis,kedalaman_m,nilai"


def test_csv_sondir_dan_spt_dikelompokkan_terurut() -> None:
    teks = (
        _HEADER
        + "\n"
        + "BH-1,sondir,4.0,25\n"
        + 'BH-1,sondir,1.0,"12,5"\n'
        + "BH-1,spt,2.0,8\n"
        + "BH-2,cpt,1.5,18\n"
    )
    hasil = parse_csv_tanah(teks)
    assert hasil.semua_valid is True
    assert hasil.jumlah_bacaan == 4
    assert [seri.titik + ":" + seri.jenis for seri in hasil.seri] == [
        "BH-1:boring",
        "BH-1:sondir",
        "BH-2:sondir",
    ]
    sondir = next(seri for seri in hasil.seri if seri.jenis == "sondir" and seri.titik == "BH-1")
    assert [b.kedalaman_m for b in sondir.bacaan] == [1.0, 4.0]
    assert sondir.satuan == "kg/cm2"
    assert "tidak menyimpulkan" in hasil.catatan.lower()
    tampil = soil_rows_for_display(hasil)
    tampil_sondir = next(
        item for item in tampil if item["titik"] == "BH-1" and item["jenis"] == "sondir"
    )
    assert tampil_sondir["bacaan"][0]["nilai"] == 12.5


def test_csv_kolom_qc_dan_spt_n() -> None:
    teks = "titik,jenis,kedalaman_m,qc_kg_cm2,spt_n\nA,sondir,1,10,\nA,boring,2,,15\n"
    hasil = parse_csv_tanah(teks)
    assert hasil.jumlah_bacaan == 2
    assert {seri.jenis for seri in hasil.seri} == {"sondir", "boring"}


def test_baris_tidak_valid_ditolak_dilaporkan() -> None:
    teks = (
        _HEADER
        + "\n"
        + "A,sondir,1,10\n"
        + "A,sondir,-1,10\n"
        + "A,sondir,1,0\n"
        + "A,spt,2,7.5\n"
        + "A,lab,2,3\n"
        + "A,sondir,1,99\n"
    )
    hasil = parse_csv_tanah(teks)
    assert hasil.jumlah_bacaan == 1
    assert hasil.semua_valid is False
    assert len(hasil.ditolak) == 5
    alasan = " ".join(item.alasan for item in hasil.ditolak).lower()
    assert "kedalaman" in alasan
    assert "sondir" in alasan
    assert "spt" in alasan
    assert "jenis" in alasan
    assert "ganda" in alasan


def test_tanah_semua_tidak_valid_dan_kosong_ditolak() -> None:
    with pytest.raises(ValueError, match="Tidak ada baris valid"):
        parse_csv_tanah(_HEADER + "\nA,sondir,0,10\n")
    with pytest.raises(ValueError, match="kosong"):
        parse_csv_tanah("")
    with pytest.raises(ValueError, match="Header wajib"):
        parse_csv_tanah("titik,jenis\nA,sondir\n")


def test_tanah_xlsx_dan_base64() -> None:
    wb = Workbook()
    ws = wb.active
    ws.append(["titik", "jenis", "kedalaman_m", "nilai"])
    ws.append(["BH-1", "spt", 2, 9])
    buffer = BytesIO()
    wb.save(buffer)
    data = buffer.getvalue()
    hasil = parse_xlsx_tanah(data)
    assert hasil.jumlah_bacaan == 1
    via = parse_tanah(
        format="xlsx",
        xlsx_base64=base64.b64encode(data).decode("ascii"),
    )
    assert via.seri[0].jenis == "boring"
    with pytest.raises(ValueError, match="wajib diberikan"):
        parse_tanah(format="csv")
    with pytest.raises(ValueError, match="format"):
        parse_tanah(format="txt")
