"""Unit test untuk beban gravitasi, massa seismik, dan gaya gempa.

Semua nilai di sini adalah angka uji sederhana agar bisa dihitung manual.
"""

from __future__ import annotations

import pytest

from structcollapse.core.units import GRAVITY
from structcollapse.loads.gravity import (
    DistributedLoad,
    GravityLoadCase,
    NodalLoad,
    StoryWeight,
    combine_nodal_loads,
    compute_seismic_mass,
    compute_story_weights,
    distributed_to_nodal,
    gravity_load_vector,
    gravity_weights_from_load_vector,
    total_gravity_load_N,
)
from structcollapse.loads.seismic import (
    SeismicParameterError,
    SeismicParameters,
    approximate_period,
    design_response_coefficient,
    equivalent_static_lateral_forces,
    k_distribution_exponent,
    story_forces_to_nodal,
    vertical_distribution,
)
from tests.fixtures_models import SIMPLE_BEAM_L, SIMPLE_BEAM_Q, simple_supported_beam


class TestCombineNodalLoads:
    def test_penjumlahan_pada_node_sama(self) -> None:
        loads = [
            NodalLoad(1, fx=100.0),
            NodalLoad(1, fy=-200.0),
            NodalLoad(2, fy=-50.0),
        ]
        combined = combine_nodal_loads(loads)
        assert combined[1] == (100.0, -200.0, 0.0)
        assert combined[2] == (0.0, -50.0, 0.0)


class TestDistributedToNodal:
    def test_balok_6m_beban_10kN_per_m(self) -> None:
        """w = 10.000 N/m, L = 6 m -> 30.000 N di tiap ujung (wL/2)."""
        model = simple_supported_beam()
        nodal = distributed_to_nodal(model, [DistributedLoad(1, w_y=-SIMPLE_BEAM_Q)])
        assert len(nodal) == 2
        assert nodal[0].fy == pytest.approx(-SIMPLE_BEAM_Q * SIMPLE_BEAM_L / 2)
        assert nodal[1].fy == pytest.approx(-SIMPLE_BEAM_Q * SIMPLE_BEAM_L / 2)

    def test_total_gaya_konservatif(self) -> None:
        """Total gaya nodal harus = w * L (tidak ada gaya yang hilang)."""
        model = simple_supported_beam()
        nodal = distributed_to_nodal(model, [DistributedLoad(1, w_y=-SIMPLE_BEAM_Q)])
        total = sum(n.fy for n in nodal)
        assert total == pytest.approx(-SIMPLE_BEAM_Q * SIMPLE_BEAM_L)


class TestGravityLoadVector:
    def test_load_factor_dikalikan(self) -> None:
        model = simple_supported_beam()
        case = GravityLoadCase(
            name="uji",
            distributed_loads=[DistributedLoad(1, w_y=-SIMPLE_BEAM_Q)],
            load_factor=1.2,
        )
        vector = gravity_load_vector(model, case)
        assert vector[1][1] == pytest.approx(-SIMPLE_BEAM_Q * SIMPLE_BEAM_L / 2 * 1.2)

    def test_total_beban_positif_ke_bawah(self) -> None:
        model = simple_supported_beam()
        case = GravityLoadCase(
            name="uji", distributed_loads=[DistributedLoad(1, w_y=-SIMPLE_BEAM_Q)]
        )
        vector = gravity_load_vector(model, case)
        assert total_gravity_load_N(vector) == pytest.approx(SIMPLE_BEAM_Q * SIMPLE_BEAM_L)

    def test_beban_pada_node_tidak_ada_ditolak(self) -> None:
        model = simple_supported_beam()
        case = GravityLoadCase(name="uji", nodal_loads=[NodalLoad(99, fy=-1.0)])
        with pytest.raises(ValueError, match="node 99"):
            gravity_load_vector(model, case)


class TestSeismicMass:
    def test_massa_dari_berat(self) -> None:
        """massa = berat / g."""
        model = simple_supported_beam()
        masses = compute_seismic_mass(model, {2: 9810.0})
        assert masses[2] == pytest.approx(9810.0 / GRAVITY)

    def test_fraksi_beban_hidup_dipakai(self) -> None:
        model = simple_supported_beam()
        masses = compute_seismic_mass(model, {2: 10_000.0}, {2: 4_000.0}, live_mass_fraction=0.25)
        expected_weight = 10_000.0 + 0.25 * 4_000.0
        assert masses[2] == pytest.approx(expected_weight / GRAVITY)

    def test_fraksi_di_luar_rentang_ditolak(self) -> None:
        model = simple_supported_beam()
        with pytest.raises(ValueError):
            compute_seismic_mass(model, {2: 1000.0}, None, live_mass_fraction=1.5)

    def test_berat_nol_tidak_masuk(self) -> None:
        model = simple_supported_beam()
        masses = compute_seismic_mass(model, {2: 0.0})
        assert 2 not in masses


class TestGravityWeightsFromLoadVector:
    def test_membalik_tanda(self) -> None:
        weights = gravity_weights_from_load_vector({1: (0.0, -500.0, 0.0)})
        assert weights[1] == pytest.approx(500.0)

    def test_beban_ke_atas_diabaikan(self) -> None:
        weights = gravity_weights_from_load_vector({1: (0.0, 500.0, 0.0)})
        assert 1 not in weights


class TestStoryWeights:
    def test_menjumlahkan_per_lantai_dan_mengabaikan_dasar(self) -> None:
        """Rangka uji: 2 bentang x 2 lantai, node dasar tidak dihitung."""
        from structcollapse.model.generator import FrameGeneratorConfig, generate_frame2d
        from tests.fixtures_models import (
            two_bay_two_story_material,
            two_bay_two_story_section,
        )

        cfg = FrameGeneratorConfig(n_bays=2, n_stories=2, bay_width=6.0, story_height=3.5)
        model = generate_frame2d(cfg, two_bay_two_story_material(), two_bay_two_story_section())

        # Beban 1000 N pada setiap node di atas dasar.
        dead = {n.tag: 1000.0 for n in model.nodes if n.y > model.base_level}
        story_weights = compute_story_weights(model, dead)

        assert len(story_weights) == 2
        # 3 node per lantai x 1000 N = 3000 N per lantai.
        assert all(sw.weight_N == pytest.approx(3000.0) for sw in story_weights)
        assert story_weights[0].level == pytest.approx(3.5)
        assert story_weights[1].level == pytest.approx(7.0)


class TestSeismicParameters:
    def test_parameter_tidak_valid_ditolak(self) -> None:
        with pytest.raises(SeismicParameterError):
            SeismicParameters(
                sds=0.0,
                sd1=0.3,
                r_factor=8.0,
                importance_factor=1.0,
                ct=0.0724,
                x_exponent=0.8,
            )

    def test_r_factor_kurang_dari_satu_ditolak(self) -> None:
        with pytest.raises(SeismicParameterError):
            SeismicParameters(
                sds=0.6,
                sd1=0.3,
                r_factor=0.5,
                importance_factor=1.0,
                ct=0.0724,
                x_exponent=0.8,
            )

    def test_importance_factor_kurang_dari_satu_ditolak(self) -> None:
        with pytest.raises(SeismicParameterError):
            SeismicParameters(
                sds=0.6,
                sd1=0.3,
                r_factor=8.0,
                importance_factor=0.9,
                ct=0.0724,
                x_exponent=0.8,
            )


class TestApproximatePeriod:
    def test_rumus_ct_hn_pangkat_x(self) -> None:
        """Ta = Ct * hn^x: 0.0724 * 10.5^0.8."""
        assert approximate_period(10.5, 0.0724, 0.8) == pytest.approx(0.0724 * 10.5**0.8)

    def test_hn_nol_ditolak(self) -> None:
        with pytest.raises(SeismicParameterError):
            approximate_period(0.0, 0.0724, 0.8)


class TestKExponent:
    def test_periode_pendek_k_satu(self) -> None:
        assert k_distribution_exponent(0.3) == pytest.approx(1.0)

    def test_batas_atas_k_dua(self) -> None:
        assert k_distribution_exponent(3.0) == pytest.approx(2.0)

    def test_interpolasi_di_tengah(self) -> None:
        # T = 1.5 -> k = 1.0 + (1.5 - 0.5) = 2.0? Tidak: 1 + 1.0 = 2.0
        assert k_distribution_exponent(1.5) == pytest.approx(2.0)
        # T = 1.0 -> k = 1.5
        assert k_distribution_exponent(1.0) == pytest.approx(1.5)

    def test_kontinu_di_batas(self) -> None:
        assert k_distribution_exponent(0.5) == pytest.approx(1.0)
        assert k_distribution_exponent(2.5) == pytest.approx(2.0)


class TestDesignResponseCoefficient:
    def _params(self, **overrides: float) -> SeismicParameters:
        base = dict(
            sds=0.6,
            sd1=0.3,
            r_factor=8.0,
            importance_factor=1.0,
            ct=0.0724,
            x_exponent=0.8,
        )
        base.update(overrides)
        return SeismicParameters(**base)

    def test_cs_dibatasi_cs_max(self) -> None:
        """Untuk T kecil, Sd1/(T*(R/Ie)) bisa lebih besar dari Sds/(R/Ie).

        Contoh: T = 0.1 s -> Cs_max = 0.3/(0.1*8) = 0.375;
        Cs_calc = 0.6/8 = 0.075. Maka Cs = 0.075 (yang lebih kecil).
        """
        cs, _cs_min, cs_max = design_response_coefficient(self._params(), 0.1)
        assert cs_max == pytest.approx(0.375)
        assert cs == pytest.approx(0.075)

    def test_cs_mengikuti_cs_max_untuk_periode_panjang(self) -> None:
        """T = 1.0 s -> Cs_max = 0.3/(1*8) = 0.0375 < Cs_calc 0.075."""
        cs, _cs_min, cs_max = design_response_coefficient(self._params(), 1.0)
        assert cs_max == pytest.approx(0.0375)
        assert cs == pytest.approx(0.0375)

    def test_cs_min_diterapkan(self) -> None:
        """Batas bawah = max(0.044*Sds*Ie, 0.01)."""
        cs, cs_min, _cs_max = design_response_coefficient(self._params(), 5.0)
        assert cs_min == pytest.approx(max(0.044 * 0.6 * 1.0, 0.01))
        assert cs >= cs_min

    def test_periode_nol_ditolak(self) -> None:
        with pytest.raises(SeismicParameterError):
            design_response_coefficient(self._params(), 0.0)


class TestVerticalDistribution:
    def test_distribusi_sebanding_berat_kali_tinggi(self) -> None:
        """Dua lantai, berat sama 1000 N, k = 1.

        h1 = 3.5, h2 = 7.0 -> bobot 3500 dan 7000, total 10500.
        F1 = 1000 * 3500/10500 = 333.33 N; F2 = 666.67 N.
        """
        weights = [StoryWeight(3.5, 1000.0), StoryWeight(7.0, 1000.0)]
        result = vertical_distribution(1000.0, weights, 1.0, base_level=0.0)
        assert result[0][1] == pytest.approx(1000.0 * 3500.0 / 10500.0)
        assert result[1][1] == pytest.approx(1000.0 * 7000.0 / 10500.0)

    def test_jumlah_gaya_sama_dengan_geser_dasar(self) -> None:
        weights = [StoryWeight(3.5, 5000.0), StoryWeight(7.0, 4000.0)]
        result = vertical_distribution(800.0, weights, 1.5, base_level=0.0)
        assert sum(f for _lv, f in result) == pytest.approx(800.0)

    def test_gaya_geser_nol_ditolak(self) -> None:
        with pytest.raises(SeismicParameterError):
            vertical_distribution(0.0, [StoryWeight(3.5, 1000.0)], 1.0, base_level=0.0)


class TestEquivalentStatic:
    def _params(self) -> SeismicParameters:
        return SeismicParameters(
            sds=0.6,
            sd1=0.3,
            r_factor=8.0,
            importance_factor=1.0,
            ct=0.0724,
            x_exponent=0.8,
        )

    def test_total_gaya_sama_dengan_geser_dasar(self) -> None:
        weights = [StoryWeight(3.5, 1000.0), StoryWeight(7.0, 1000.0)]
        dist = equivalent_static_lateral_forces(self._params(), weights, 0.0, 7.0)
        assert dist.total_force_N() == pytest.approx(dist.base_shear_N)

    def test_geser_dasar_sama_dengan_cs_kali_berat(self) -> None:
        weights = [StoryWeight(3.5, 1000.0), StoryWeight(7.0, 1000.0)]
        dist = equivalent_static_lateral_forces(self._params(), weights, 0.0, 7.0)
        assert dist.base_shear_N == pytest.approx(dist.cs * 2000.0)

    def test_periode_override_dipakai(self) -> None:
        weights = [StoryWeight(3.5, 1000.0)]
        dist = equivalent_static_lateral_forces(
            self._params(), weights, 0.0, 3.5, period_override_s=1.25
        )
        assert dist.period_s == pytest.approx(1.25)

    def test_daftar_berat_kosong_ditolak(self) -> None:
        with pytest.raises(SeismicParameterError):
            equivalent_static_lateral_forces(self._params(), [], 0.0, 3.5)


class TestStoryForcesToNodal:
    def test_gaya_dibagi_merata_ke_node_lantai(self) -> None:
        weights = [StoryWeight(3.5, 1000.0)]
        dist = equivalent_static_lateral_forces(
            SeismicParameters(
                sds=0.6, sd1=0.3, r_factor=8.0, importance_factor=1.0, ct=0.0724, x_exponent=0.8
            ),
            weights,
            0.0,
            3.5,
        )
        nodal = story_forces_to_nodal(dist, {3.5: [4, 5, 6]})
        total = sum(v[0] for v in nodal.values())
        assert total == pytest.approx(dist.base_shear_N)
        assert nodal[4][0] == pytest.approx(dist.base_shear_N / 3)
        assert nodal[4][1] == 0.0

    def test_lantai_tanpa_node_dilewati(self) -> None:
        weights = [StoryWeight(3.5, 1000.0)]
        dist = equivalent_static_lateral_forces(
            SeismicParameters(
                sds=0.6, sd1=0.3, r_factor=8.0, importance_factor=1.0, ct=0.0724, x_exponent=0.8
            ),
            weights,
            0.0,
            3.5,
        )
        assert story_forces_to_nodal(dist, {}) == {}
