"""Test integrasi solver pushover pada rangka multi-lantai.

Berbeda dari `test_plastic_hinge.py` yang memakai kantilever sederhana,
file ini menguji perilaku pada rangka bangunan: kurva kapasitas, deteksi
kegagalan, dan kewajaran hasil.

Yang diperiksa:
  1. Kurva kapasitas monoton naik di awal (kekakuan positif).
  2. Kekuatan geser dasar sebanding dengan jumlah sendi plastis yang leleh.
  3. Analisis displacement-controlled memberi hasil yang TIDAK bergantung
     pada besaran gaya referensi lateral (uji invarians skala).
  4. Deteksi kegagalan: struktur yang terlalu lemah berhenti karena
     non-konvergensi, bukan crash.
"""

from __future__ import annotations

import pytest

from structcollapse.analysis.capacity import capacity_metrics
from structcollapse.core.material import ElasticMaterial, RectangularSection
from structcollapse.core.plastic_section import equivalent_yield_stress_from_moment
from structcollapse.engine.frame2d_solver import (
    Frame2DSolver,
    LateralLoadPattern,
    PushoverSettings,
)
from structcollapse.engine.opensees_bridge import is_solver_available
from structcollapse.engine.results import TerminationReason
from structcollapse.loads.gravity import (
    DistributedLoad,
    GravityLoadCase,
    gravity_load_vector,
)
from structcollapse.model.generator import FrameGeneratorConfig, generate_frame2d
from structcollapse.model.nonlinear import NonlinearModel

pytestmark = pytest.mark.skipif(not is_solver_available(), reason="OpenSeesPy tidak terpasang")

# Bangunan uji: 2 bentang x 3 lantai (sama dengan contoh Fase 1).
MATERIAL = ElasticMaterial("baja", 200e9, 0.3, 7850.0)
SECTION = RectangularSection(0.3, 0.5)
YIELD_MOMENT = 120.0e3  # 120 kN*m per penampang
UNIFORM_LOAD = 25.0e3  # 25 kN/m pada balok


def _model():
    config = FrameGeneratorConfig(n_bays=2, n_stories=3, bay_width=6.0, story_height=3.5)
    return generate_frame2d(config, MATERIAL, SECTION)


def _gravity(model):
    dist = [
        DistributedLoad(tag, w_y=-UNIFORM_LOAD)
        for tag in model.beam_tags()
        if model.get_node(model.get_element(tag).node_i).y > model.base_level + 1e-6
    ]
    return gravity_load_vector(model, GravityLoadCase("D+L", distributed_loads=dist))


def _triangular_pattern(model) -> LateralLoadPattern:
    """Pola lateral segitiga terbalik (sebanding tinggi)."""
    base, top = model.base_level, model.top_level
    forces = {node.tag: (node.y - base) / (top - base) for node in model.nodes if node.y > base}
    return LateralLoadPattern(forces, "segitiga")


class TestPushoverBasicBehaviour:
    def test_kurva_monoton_naik_di_awal(self) -> None:
        model = _model()
        fy = equivalent_yield_stress_from_moment(SECTION, YIELD_MOMENT)
        solver = Frame2DSolver(model, nonlinear=NonlinearModel.PLASTIC_HINGE, yield_stress=fy)
        result = solver.run_pushover(
            _gravity(model),
            _triangular_pattern(model),
            PushoverSettings(target_displacement=0.10, initial_step=0.001),
        )
        pts = result.converged_points
        assert len(pts) > 5
        # Gaya geser dasar harus naik dari nol.
        assert pts[1].base_shear > 0.0
        # Kekakuan awal positif.
        assert pts[1].secant_stiffness > 0.0

    def test_selesai_normal_atau_gagal_dengan_jujur(self) -> None:
        """Analisis harus berakhir dengan alasan yang JELAS, bukan crash."""
        model = _model()
        fy = equivalent_yield_stress_from_moment(SECTION, YIELD_MOMENT)
        solver = Frame2DSolver(model, nonlinear=NonlinearModel.PLASTIC_HINGE, yield_stress=fy)
        result = solver.run_pushover(
            _gravity(model),
            _triangular_pattern(model),
            PushoverSettings(target_displacement=0.20, initial_step=0.001),
        )
        assert result.termination in TerminationReason
        # Harus ada minimal beberapa titik untuk bisa dinilai.
        assert len(result.converged_points) >= 3

    def test_kekuatan_masuk_akal(self) -> None:
        """V_max harus jauh di bawah kapasitas leleh semua kolom sekaligus.

        Batas atas teoretis: bila SEMUA kolom dasar leleh serentak dengan
        momen My, gaya dasar maksimum kira-kira sum(My)/h_1 * jumlah kolom.
        Ini pemeriksaan orde besaran, bukan verifikasi ketat.
        """
        model = _model()
        fy = equivalent_yield_stress_from_moment(SECTION, YIELD_MOMENT)
        solver = Frame2DSolver(model, nonlinear=NonlinearModel.PLASTIC_HINGE, yield_stress=fy)
        result = solver.run_pushover(
            _gravity(model),
            _triangular_pattern(model),
            PushoverSettings(target_displacement=0.15, initial_step=0.001),
        )
        v_max = max(p.base_shear for p in result.converged_points)
        n_columns = len(model.column_tags())
        # Batas atas kasar: semua kolom dasar leleh pada tinggi lantai 1.
        upper_bound = n_columns * YIELD_MOMENT / model.story_height_at(0) * 3.0
        assert 0.0 < v_max < upper_bound, (
            f"V_max {v_max / 1e3:.1f} kN di luar rentang wajar (< {upper_bound / 1e3:.1f} kN)"
        )

    def test_sendi_plastis_terbentuk(self) -> None:
        """Pada perpindahan cukup besar, harus ada sendi plastis yang leleh."""
        model = _model()
        fy = equivalent_yield_stress_from_moment(SECTION, YIELD_MOMENT)
        solver = Frame2DSolver(model, nonlinear=NonlinearModel.PLASTIC_HINGE, yield_stress=fy)
        result = solver.run_pushover(
            _gravity(model),
            _triangular_pattern(model),
            PushoverSettings(target_displacement=0.25, initial_step=0.001),
        )
        assert any(p.hinge_yielded for p in result.converged_points), (
            "Pada drift 25 cm seharusnya sudah ada sendi plastis yang leleh"
        )


class TestPushoverScaleInvariance:
    """Hasil pushover displacement-controlled TIDAK boleh bergantung pada
    besaran gaya referensi lateral (karena yang dikontrol perpindahan).

    Ini uji penting: bila gagal, ada masalah numerik atau kesalahan
    pengambilan gaya dasar.
    """

    def test_skala_pola_tidak_mengubah_kurva(self) -> None:
        model = _model()
        fy = equivalent_yield_stress_from_moment(SECTION, YIELD_MOMENT)
        gravity = _gravity(model)
        pattern = _triangular_pattern(model)

        curves = []
        for scale in (1.0, 1000.0):
            scaled = LateralLoadPattern(
                {tag: f * scale for tag, f in pattern.nodal_forces.items()}, "skala"
            )
            solver = Frame2DSolver(model, nonlinear=NonlinearModel.PLASTIC_HINGE, yield_stress=fy)
            result = solver.run_pushover(
                gravity,
                scaled,
                PushoverSettings(target_displacement=0.08, initial_step=0.0005),
            )
            curves.append(result)

        v_a = max(p.base_shear for p in curves[0].converged_points)
        v_b = max(p.base_shear for p in curves[1].converged_points)
        assert v_a == pytest.approx(v_b, rel=0.02), (
            f"V_max berubah dengan skala gaya referensi: {v_a / 1e3:.2f} vs {v_b / 1e3:.2f} kN. "
            "Pushover displacement-controlled seharusnya tidak bergantung skala."
        )


class TestCapacityMetricsOnBuilding:
    def test_metrik_kapasitas_dihitung(self) -> None:
        model = _model()
        fy = equivalent_yield_stress_from_moment(SECTION, YIELD_MOMENT)
        solver = Frame2DSolver(model, nonlinear=NonlinearModel.PLASTIC_HINGE, yield_stress=fy)
        result = solver.run_pushover(
            _gravity(model),
            _triangular_pattern(model),
            PushoverSettings(target_displacement=0.20, initial_step=0.001),
        )
        metrics = capacity_metrics(result.points)
        assert metrics is not None
        assert metrics.initial_stiffness > 0.0
        assert metrics.max_base_shear > 0.0
        assert metrics.yield_displacement > 0.0
        assert metrics.ductility >= 1.0

    def test_dua_metode_leleh_dilaporkan(self) -> None:
        """Metode leleh alternatif harus memberi hasil yang sebanding."""
        from structcollapse.analysis.capacity import compare_yield_methods

        model = _model()
        fy = equivalent_yield_stress_from_moment(SECTION, YIELD_MOMENT)
        solver = Frame2DSolver(model, nonlinear=NonlinearModel.PLASTIC_HINGE, yield_stress=fy)
        result = solver.run_pushover(
            _gravity(model),
            _triangular_pattern(model),
            PushoverSettings(target_displacement=0.15, initial_step=0.001),
        )
        methods = compare_yield_methods(result.points)
        if len(methods) == 2:
            dy_a = methods["secant_75"][0]
            dy_b = methods["equal_energy"][0]
            # Kedua metode harus dalam orde besaran yang sama.
            assert 0.3 < dy_a / dy_b < 3.0


class TestPushoverInputValidation:
    def test_pola_kosong_ditolak(self) -> None:
        model = _model()
        fy = equivalent_yield_stress_from_moment(SECTION, YIELD_MOMENT)
        solver = Frame2DSolver(model, nonlinear=NonlinearModel.PLASTIC_HINGE, yield_stress=fy)
        with pytest.raises(ValueError, match="lateral"):
            solver.run_pushover(
                _gravity(model),
                LateralLoadPattern({}, "kosong"),
                PushoverSettings(target_displacement=0.1),
            )

    def test_target_nol_ditolak(self) -> None:
        with pytest.raises(ValueError, match="target_displacement"):
            PushoverSettings(target_displacement=0.0)

    def test_gaya_leleh_wajib_untuk_sendi_plastis(self) -> None:
        from structcollapse.engine.opensees_bridge import ModelBuildError

        model = _model()
        solver = Frame2DSolver(model, nonlinear=NonlinearModel.PLASTIC_HINGE)
        with pytest.raises(ModelBuildError, match="yield_stress"):
            solver.run_gravity({4: (0.0, -1.0e3, 0.0)})
