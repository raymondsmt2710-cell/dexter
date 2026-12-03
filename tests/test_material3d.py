import pytest

from structcollapse.core.material import RectangularSection


def test_inersia_dua_sumbu() -> None:
    section = RectangularSection(0.3, 0.5)
    assert section.inertia_z == pytest.approx(0.3 * 0.5**3 / 12.0)
    assert section.inertia_y == pytest.approx(0.5 * 0.3**3 / 12.0)
    assert section.inertia == pytest.approx(section.inertia_z)


def test_torsi_persegi_mendekati_nilai_baku() -> None:
    side = 0.4
    section = RectangularSection(side, side)
    assert section.torsion_constant == pytest.approx(0.1406 * side**4, rel=1e-3)


def test_torsi_simetris_terhadap_pertukaran_sisi() -> None:
    a = RectangularSection(0.3, 0.5)
    b = RectangularSection(0.5, 0.3)
    assert a.torsion_constant == pytest.approx(b.torsion_constant)


def test_torsi_selalu_positif() -> None:
    assert RectangularSection(0.2, 0.8).torsion_constant > 0.0
