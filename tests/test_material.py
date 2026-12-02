"""Unit test untuk material dan penampang (tanpa solver)."""

from __future__ import annotations

import pytest

from structcollapse.core.material import (
    ElasticMaterial,
    RectangularSection,
    circular_inertia,
    concrete_elastic_modulus,
    steel_elastic_modulus,
)


class TestElasticMaterial:
    def test_valid(self) -> None:
        m = ElasticMaterial("baja", 200e9, 0.3, 7850.0)
        assert m.elastic_modulus == 200e9

    def test_modulus_nol_ditolak(self) -> None:
        with pytest.raises(ValueError):
            ElasticMaterial("x", 0.0, 0.3, 7850.0)

    def test_poisson_di_luar_rentang_ditolak(self) -> None:
        with pytest.raises(ValueError):
            ElasticMaterial("x", 200e9, 0.5, 7850.0)

    def test_density_nol_ditolak(self) -> None:
        with pytest.raises(ValueError):
            ElasticMaterial("x", 200e9, 0.3, 0.0)


class TestRectangularSection:
    def test_luas(self) -> None:
        s = RectangularSection(width=0.3, depth=0.5)
        assert s.area == pytest.approx(0.15)

    def test_inersia_bh3_12(self) -> None:
        """I = b*h^3/12 untuk 0,3 x 0,5 m -> 0.003125 m^4."""
        s = RectangularSection(width=0.3, depth=0.5)
        assert s.inertia == pytest.approx(0.3 * 0.5**3 / 12.0)
        assert s.inertia == pytest.approx(3.125e-3)

    def test_dimensi_negatif_ditolak(self) -> None:
        with pytest.raises(ValueError):
            RectangularSection(width=-0.3, depth=0.5)

    def test_inersia_skala_pangkat_tiga(self) -> None:
        """Menggandakan tinggi penampang -> inersia 8 kali (teori balok)."""
        a = RectangularSection(0.3, 0.5)
        b = RectangularSection(0.3, 1.0)
        assert b.inertia / a.inertia == pytest.approx(8.0)


class TestConcreteModulus:
    def test_orde_besar_fc_30_mpa(self) -> None:
        """fc' = 30 MPa dengan wc = 2320 kg/m^3 memberi Ec sekitar 25-26 GPa.

        Ini pemeriksaan ORDE BESAR, bukan verifikasi tabel standar.
        """
        ec = concrete_elastic_modulus(30.0)
        assert 24e9 < ec < 28e9

    def test_monoton_naik_terhadap_fc(self) -> None:
        assert concrete_elastic_modulus(40.0) > concrete_elastic_modulus(30.0)

    def test_fc_nol_ditolak(self) -> None:
        with pytest.raises(ValueError):
            concrete_elastic_modulus(0.0)


class TestSteelModulus:
    def test_nilai_nominal_200_gpa(self) -> None:
        assert steel_elastic_modulus() == pytest.approx(200.0e9)


class TestCircularInertia:
    def test_nilai(self) -> None:
        d = 0.4
        assert circular_inertia(d) == pytest.approx(3.141592653589793 * d**4 / 64.0)

    def test_diameter_nol_ditolak(self) -> None:
        with pytest.raises(ValueError):
            circular_inertia(0.0)
