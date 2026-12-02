"""Unit test untuk pasca-proses hasil (drift, gaya dalam, keseimbangan).

Tes di sini memakai `AnalysisResult` Buatan (tanpa solver), sehingga bisa
memverifikasi logika pasca-proses secara terpisah dari OpenSees.
"""

from __future__ import annotations

import pytest

from structcollapse.analysis.results import (
    DriftLimit,
    MemberForces,
    StoryDrift,
    check_drift_against_limits,
    compute_story_drifts,
    extract_member_forces,
    max_drift_ratio,
    midspan_moment,
    reaction_equilibrium_check,
    story_displacements,
)
from structcollapse.engine.frame2d_solver import AnalysisResult
from structcollapse.model.generator import FrameGeneratorConfig, generate_frame2d
from tests.fixtures_models import (
    two_bay_two_story_material,
    two_bay_two_story_section,
)


@pytest.fixture()
def frame2x2():
    cfg = FrameGeneratorConfig(n_bays=2, n_stories=2, bay_width=6.0, story_height=3.5)
    return generate_frame2d(cfg, two_bay_two_story_material(), two_bay_two_story_section())


def make_result_with_linear_profile(model, drift_per_story: float) -> AnalysisResult:
    """Bangun hasil buatan dengan profil perpindahan lateral linier.

    Setiap lantai i (1..n) diberi perpindahan i * drift_per_story, sehingga
    simpangan antar lantai harus seragam = drift_per_story.
    """
    base = model.base_level
    levels = [base] + [lv for lv in model.stories if lv > base]
    disp: dict[int, tuple[float, float, float]] = {}
    for idx, level in enumerate(levels):
        for tag in model.nodes_at_level(level):
            disp[tag] = (idx * drift_per_story, 0.0, 0.0)
    return AnalysisResult(status="ok", displacements_by_node=disp)


class TestStoryDisplacements:
    def test_jumlah_lantai_plus_dasar(self, frame2x2) -> None:
        result = make_result_with_linear_profile(frame2x2, 0.01)
        disps = story_displacements(frame2x2, result)
        # 2 lantai + dasar
        assert len(disps) == 3
        assert disps[0].story_index == -1
        assert disps[1].story_index == 0

    def test_rata_rata_node_pada_lantai(self, frame2x2) -> None:
        result = make_result_with_linear_profile(frame2x2, 0.01)
        disps = story_displacements(frame2x2, result)
        assert disps[1].displacement_x == pytest.approx(0.01)
        assert disps[2].displacement_x == pytest.approx(0.02)


class TestStoryDrifts:
    def test_drift_seragam_untuk_profil_linier(self, frame2x2) -> None:
        result = make_result_with_linear_profile(frame2x2, 0.007)
        drifts = compute_story_drifts(frame2x2, result)
        assert len(drifts) == 2
        for d in drifts:
            assert d.drift == pytest.approx(0.007)
            assert d.drift_ratio == pytest.approx(0.007 / 3.5)
            assert d.height == pytest.approx(3.5)

    def test_drift_nol_saat_tidak_ada_perpindahan(self, frame2x2) -> None:
        result = make_result_with_linear_profile(frame2x2, 0.0)
        assert max_drift_ratio(compute_story_drifts(frame2x2, result)) == pytest.approx(0.0)

    def test_drift_negatif_terdeteksi(self, frame2x2) -> None:
        result = make_result_with_linear_profile(frame2x2, -0.004)
        drifts = compute_story_drifts(frame2x2, result)
        assert drifts[0].drift == pytest.approx(-0.004)
        assert max_drift_ratio(drifts) == pytest.approx(0.004 / 3.5)


class TestDriftLimit:
    def test_sumber_kosong_ditolak(self) -> None:
        with pytest.raises(ValueError, match="Sumber"):
            DriftLimit(limit_ratio=0.02, source="   ")

    def test_batas_nol_ditolak(self) -> None:
        with pytest.raises(ValueError):
            DriftLimit(limit_ratio=0.0, source="contoh")


class TestDriftCheck:
    def test_lulus_dan_gagal(self) -> None:
        drifts = [
            StoryDrift(0, 3.5, 3.5, 0.01, 0.01 / 3.5),
            StoryDrift(1, 7.0, 3.5, 0.10, 0.10 / 3.5),
        ]
        limit = DriftLimit(limit_ratio=0.02, source="uji")
        checks = check_drift_against_limits(drifts, limit)
        assert checks[0].passed is True
        assert checks[1].passed is False


class TestMemberForces:
    def test_extract_dari_hasil(self) -> None:
        result = AnalysisResult(status="ok", element_forces={5: (-1000.0, 200.0, 3000.0, -4000.0)})
        forces = extract_member_forces(result)
        assert forces[5].axial_i == pytest.approx(-1000.0)
        assert forces[5].axial_j == pytest.approx(1000.0)
        assert forces[5].moment_j == pytest.approx(-4000.0)
        assert forces[5].max_abs_moment == pytest.approx(4000.0)

    def test_tanda_tarik_tekan(self) -> None:
        tekan = MemberForces(
            1, axial_i=-500.0, shear_i=0.0, moment_i=0.0, axial_j=500.0, shear_j=0.0, moment_j=0.0
        )
        tarik = MemberForces(
            2, axial_i=500.0, shear_i=0.0, moment_i=0.0, axial_j=-500.0, shear_j=0.0, moment_j=0.0
        )
        assert tekan.is_compression and not tekan.is_tension
        assert tarik.is_tension and not tarik.is_compression

    def test_momen_tengah_bentang_balok_sederhana(self) -> None:
        """Balok sendi-sendi, momen ujung nol, M_mid = w*L^2/8.

        dengan w = 10.000 N/m dan L = 6 m -> 45.000 N*m.
        """
        forces = MemberForces(1, 0.0, 30_000.0, 0.0, 0.0, -30_000.0, 0.0)
        m_mid = midspan_moment(forces, uniform_load_N_per_m=10_000.0, length_m=6.0)
        assert m_mid == pytest.approx(45_000.0)

    def test_momen_tengah_bentang_termasuk_momen_ujung(self) -> None:
        """M_i = M_j = 1000 N*m, tanpa beban merata -> M_mid = 1000 N*m."""
        forces = MemberForces(1, 0.0, 0.0, 1000.0, 0.0, 0.0, 1000.0)
        assert midspan_moment(forces, 0.0, 6.0) == pytest.approx(1000.0)


class TestEquilibrium:
    def test_seimbang(self) -> None:
        result = AnalysisResult(
            status="ok", reactions_by_node={1: (0.0, 100.0, 0.0), 2: (0.0, 50.0, 0.0)}
        )
        ok, diff = reaction_equilibrium_check(result, total_vertical_load_N=150.0)
        assert ok is True
        assert diff == pytest.approx(0.0)

    def test_tidak_seimbang(self) -> None:
        result = AnalysisResult(status="ok", reactions_by_node={1: (0.0, 100.0, 0.0)})
        ok, diff = reaction_equilibrium_check(result, total_vertical_load_N=150.0)
        assert ok is False
        assert diff == pytest.approx(-50.0)
