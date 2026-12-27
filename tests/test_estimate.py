"""Tes estimasi material berbasis koefisien."""

import pytest

from structcollapse.estimate.estimate import PERKIRAAN_AWAL, estimate_material


def test_hasil_untuk_2_lantai() -> None:
    lines = estimate_material(luas_m2=100.0, jumlah_lantai=2)
    assert lines
    asas = {line.material: line for line in lines}
    assert "beton" in asas
    assert asas["beton"].satuan == "m³"


def test_setiap_baris_punya_rumus_dan_asumsi() -> None:
    for line in estimate_material(100.0, 2):
        assert line.rumus
        assert line.asumsi
        assert line.satuan


def test_volume_proporsional_luas() -> None:
    a = estimate_material(100.0, 1)
    b = estimate_material(200.0, 1)
    va = {line.material: line.volume for line in a}
    vb = {line.material: line.volume for line in b}
    assert vb["beton"] == pytest.approx(va["beton"] * 2)


def test_luas_nol_ditolak() -> None:
    with pytest.raises(ValueError):
        estimate_material(0.0, 1)


def test_label_perkiraan_awal() -> None:
    assert PERKIRAAN_AWAL == "perkiraan awal"
