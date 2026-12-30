"""Tes validasi kawasan dan agregat laporan kawasan multi-unit."""

from __future__ import annotations

import math

import pytest

from structcollapse.assessment.kawasan import KawasanInput, validate_kawasan
from structcollapse.assessment.project import ProjectInput
from structcollapse.report.kawasan import (
    buat_ringkasan_kawasan_markdown,
    hitung_ringkasan_kawasan,
)

KAWASAN = {
    "nama": "Komplek Melati",
    "jenis": "perumahan",
    "alamat": "Jl. Melati No. 1",
    "provinsi": "Jawa Tengah",
    "kabupaten": "Semarang",
    "luas_tanah_m2": 1500.0,
    "catatan": "uji kawasan",
}


def _proyek(nama: str, luas: float, lantai: int) -> ProjectInput:
    return ProjectInput(
        nama=nama,
        fungsi="rumah_tinggal",
        provinsi="Jawa Tengah",
        kabupaten="Semarang",
        luas_m2=luas,
        jumlah_lantai=lantai,
        tinggi_lantai_m=3.2,
        sistem_struktur="rangka_beton",
        catatan="",
    )


def test_validasi_kawasan_menormalkan_teks_dan_luas_opsional() -> None:
    data = validate_kawasan(KAWASAN)
    assert isinstance(data, KawasanInput)
    assert data.nama == "Komplek Melati"
    assert data.jenis == "perumahan"
    assert data.luas_tanah_m2 == 1500.0
    assert data.alamat == "Jl. Melati No. 1"

    tanpa_luas = validate_kawasan({**KAWASAN, "luas_tanah_m2": None, "alamat": ""})
    assert tanpa_luas.luas_tanah_m2 is None
    assert tanpa_luas.alamat == ""


@pytest.mark.parametrize(
    ("patch", "pesan"),
    [
        ({"nama": "   "}, "Nama kawasan wajib diisi"),
        ({"jenis": "kantor"}, "Jenis kawasan tidak dikenal"),
        ({"provinsi": ""}, "Provinsi wajib diisi"),
        ({"kabupaten": ""}, "Kabupaten/kota wajib diisi"),
        ({"luas_tanah_m2": 0}, "Luas tanah harus lebih dari 0"),
        ({"luas_tanah_m2": -5}, "Luas tanah harus lebih dari 0"),
        ({"luas_tanah_m2": math.inf}, "Luas tanah harus angka berhingga"),
        ({"nama": "kawasan\x00rusak"}, "karakter kontrol"),
        ({"nama": "x" * 201}, "Nama kawasan maksimal 200 karakter"),
    ],
)
def test_validasi_kawasan_menolak_input_tidak_valid(patch: dict[str, object], pesan: str) -> None:
    with pytest.raises(ValueError, match=pesan):
        validate_kawasan({**KAWASAN, **patch})


def test_agregat_kawasan_menjumlah_luas_lantai_dan_rab_perkiraan_awal() -> None:
    projects = [
        (1, _proyek("Kelas A", 100.0, 2)),
        (2, _proyek("Kelas B", 80.0, 1)),
    ]
    hasil = hitung_ringkasan_kawasan(projects)
    assert hasil.jumlah_unit == 2
    assert [unit.nama for unit in hasil.unit] == ["Kelas A", "Kelas B"]
    assert [unit.luas_lantai_m2 for unit in hasil.unit] == [200.0, 80.0]
    assert hasil.luas_lantai_total_m2 == 280.0
    assert all(unit.perkiraan_rab > 0 for unit in hasil.unit)
    assert hasil.perkiraan_rab_total == pytest.approx(
        sum(unit.perkiraan_rab for unit in hasil.unit)
    )
    assert hasil.label == "perkiraan awal"
    assert hasil.perkiraan_rab_total > 0
    assert any("harga contoh" in item.lower() for item in hasil.peringatan)
    assert hasil.data_hilang
    assert any("tanah" in item.lower() for item in hasil.data_hilang)


def test_markdown_kawasan_memuat_data_tapak_unit_dan_disclaimer() -> None:
    kawasan = validate_kawasan({**KAWASAN, "jenis": "sekolah", "nama": "Sekolah Harapan"})
    projects = [(7, _proyek("Ruang Kelas", 120.0, 2))]
    teks = buat_ringkasan_kawasan_markdown(kawasan, projects)
    assert "# Ringkasan Kawasan — Sekolah Harapan" in teks
    assert "perkiraan awal" in teks.lower()
    assert "harga contoh" in teks.lower()
    assert "Ruang Kelas" in teks
    assert "240" in teks
    assert "Data yang belum tersedia" in teks
    assert "Lahan" in teks or "luas tanah" in teks.lower()
    assert "bukan pengganti" in teks.lower() or "insinyur" in teks.lower()
