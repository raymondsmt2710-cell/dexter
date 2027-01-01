"""Tes validasi kawasan dan agregat laporan kawasan multi-unit."""

from __future__ import annotations

import math

import pytest

from structcollapse.assessment.kawasan import (
    KawasanInput,
    ZonaInput,
    validate_kawasan,
    validate_zona,
    validate_zona_koneksi,
)
from structcollapse.assessment.project import ProjectInput
from structcollapse.report.kawasan import (
    buat_ringkasan_kawasan_markdown,
    gambar_peta_kawasan_svg,
    hitung_ringkasan_kawasan,
    hitung_ringkasan_per_zona,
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


ZONA = {
    "nama": "Zona Kelas",
    "jenis": "pendidikan",
    "luas_m2": 800.0,
    "posisi_x": 20,
    "posisi_y": 40,
    "catatan": "",
}


def test_validasi_zona_dan_koneksi() -> None:
    zona = validate_zona(ZONA)
    assert isinstance(zona, ZonaInput)
    assert zona.nama == "Zona Kelas"
    assert zona.posisi_x == 20.0 and zona.posisi_y == 40.0

    minimal = validate_zona({"nama": " Zona A ", "jenis": "rekreasi"})
    assert minimal.nama == "Zona A"
    assert minimal.luas_m2 is None and minimal.posisi_x is None and minimal.posisi_y is None

    koneksi = validate_zona_koneksi(
        {"zona_a": 5, "zona_b": 2, "jenis": "pedestrian", "catatan": "trotoar"}
    )
    assert (koneksi.zona_a, koneksi.zona_b) == (2, 5)
    assert koneksi.jenis == "pedestrian"


@pytest.mark.parametrize(
    ("patch", "pesan"),
    [
        ({"nama": ""}, "Nama zona wajib diisi"),
        ({"jenis": "industri"}, "Jenis zona tidak dikenal"),
        ({"posisi_x": -1}, "Posisi X zona harus di antara 0 dan 100"),
        ({"posisi_y": 101}, "Posisi Y zona harus di antara 0 dan 100"),
        ({"posisi_x": "tengah"}, "Posisi X zona harus angka berhingga"),
        ({"luas_m2": 0}, "Luas zona harus lebih dari 0"),
    ],
)
def test_validasi_zona_menolak_input_tidak_valid(patch: dict[str, object], pesan: str) -> None:
    with pytest.raises(ValueError, match=pesan):
        validate_zona({**ZONA, **patch})


@pytest.mark.parametrize(
    ("data", "pesan"),
    [
        ({"zona_a": 1, "zona_b": 1, "jenis": "jalan_utama"}, "tidak boleh sama"),
        ({"zona_a": 1, "zona_b": 2, "jenis": "kereta"}, "Jenis koneksi tidak dikenal"),
        ({"zona_a": 0, "zona_b": 2, "jenis": "jalur_hijau"}, "id zona yang valid"),
        ({"zona_a": "a", "zona_b": 2, "jenis": "jalan_utama"}, "id zona yang valid"),
    ],
)
def test_validasi_koneksi_menolak_input_tidak_valid(data: dict[str, object], pesan: str) -> None:
    with pytest.raises(ValueError, match=pesan):
        validate_zona_koneksi(data)


def test_validasi_koneksi_menolak_zona_di_luar_kawasan() -> None:
    with pytest.raises(ValueError, match="kawasan yang sama"):
        validate_zona_koneksi({"zona_a": 1, "zona_b": 2, "jenis": "jalan_utama"}, id_terpakai={1})


def test_agregat_per_zona_dan_svg_skematis() -> None:
    zona_1 = ZonaInput("Zona Kelas", "pendidikan", 800.0, 20.0, 30.0, "")
    zona_2 = ZonaInput("Zona Taman", "rekreasi", None, None, None, "")
    projects = [
        (1, _proyek("Kelas A", 100.0, 2), 10),
        (2, _proyek("Kelas B", 50.0, 1), 10),
        (3, _proyek("Kantin", 40.0, 1), 20),
        (4, _proyek("Gudang", 30.0, 1), None),
    ]
    per_zona = hitung_ringkasan_per_zona([(10, zona_1), (20, zona_2)], projects)
    assert [z.nama for z in per_zona] == ["Zona Kelas", "Zona Taman"]
    assert per_zona[0].jumlah_unit == 2
    assert per_zona[0].luas_lantai_m2 == 250.0
    assert per_zona[1].jumlah_unit == 1 and per_zona[1].luas_m2 is None

    kawasan = validate_kawasan(KAWASAN)
    svg = gambar_peta_kawasan_svg(
        kawasan,
        [(10, zona_1), (20, zona_2)],
        [(1, "Kelas A", 10), (2, "Kelas B", 10), (3, "Kantin", 20), (4, "Gudang", None)],
        [(10, 20, "pedestrian")],
    )
    assert svg.startswith("<svg") and svg.rstrip().endswith("</svg>")
    assert "skematis" in svg.lower()
    assert "bukan denah to-scale" in svg.lower()
    assert "Zona Kelas" in svg and "Zona Taman" in svg
    assert 'class="koneksi"' in svg and "pedestrian" in svg
    assert 'class="vegetasi"' in svg
    assert 'class="unit"' in svg and "Kelas A" in svg
    assert "Unit belum berzona" in svg and "Gudang" in svg
