"""Tes model proyek, validasi, dan komponen perhatian."""

import pytest

from structcollapse.assessment.project import (
    ProjectInput,
    components_of_concern,
    validate_project,
)


def _data(**over):
    d = {
        "nama": "Rumah Contoh",
        "fungsi": "rumah_tinggal",
        "provinsi": "Jawa Tengah",
        "kabupaten": "Semarang",
        "luas_m2": 100.0,
        "jumlah_lantai": 2,
        "tinggi_lantai_m": 3.2,
        "sistem_struktur": "rangka_beton",
        "catatan": "",
    }
    d.update(over)
    return d


def test_valid() -> None:
    p = validate_project(_data())
    assert isinstance(p, ProjectInput)
    assert p.luas_m2 == 100.0


def test_luas_nol_ditolak() -> None:
    with pytest.raises(ValueError, match="Luas"):
        validate_project(_data(luas_m2=0))


def test_lantai_nol_ditolak() -> None:
    with pytest.raises(ValueError, match="lantai"):
        validate_project(_data(jumlah_lantai=0))


def test_nama_kosong_ditolak() -> None:
    with pytest.raises(ValueError, match="Nama"):
        validate_project(_data(nama="  "))


def test_fungsi_tidak_dikenal_ditolak() -> None:
    with pytest.raises(ValueError, match="fungsi"):
        validate_project(_data(fungsi="kebun-binatang"))


def test_komponen_perhatian_ada_untuk_2_lantai() -> None:
    p = validate_project(_data())
    kode = {k.kode for k in components_of_concern(p)}
    assert "pondasi" in kode and "kolom" in kode


def test_bangunan_3_lantai_tambah_prioritas_tinggi() -> None:
    p = validate_project(_data(jumlah_lantai=3))
    assert any(k.prioritas == "tinggi" for k in components_of_concern(p))
