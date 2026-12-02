"""Tes penilaian demand/capacity satu elemen (inti deteksi kegagalan Fase 2).

Rumus yang dikunci:
    DCR = max(|M_i|, |M_j|) / Mp
    gagal bila DCR > ambang ATAU rotasi plastis > batas (kriteria COMBINED)

Catatan kejujuran: ini DCR LENTUR saja. Kapasitas aksial dan geser belum
dimodelkan (lihat docs/PHASE2_LIMITATIONS.md).
"""

from __future__ import annotations

import pytest

from structcollapse.analysis.column_loss_config import ColumnLossConfig, FailureCriterion
from structcollapse.analysis.progressive_collapse import assess_element_demands
from structcollapse.core.material import ElasticMaterial, RectangularSection
from structcollapse.engine.opensees_bridge import ElementModelInfo
from structcollapse.engine.results import AnalysisResult
from structcollapse.model.frame2d import Frame2DModel
from structcollapse.model.generator import FrameGeneratorConfig, generate_frame2d

YIELD_MOMENT = 120.0e3
PLASTIC_MOMENT = 180.0e3
YIELD_ROTATION = 1.0e-3
MAX_PLASTIC_ROTATION = 6.0e-3


def _model() -> Frame2DModel:
    return generate_frame2d(
        FrameGeneratorConfig(n_bays=1, n_stories=1, bay_width=6.0, story_height=3.5),
        ElasticMaterial("baja", 200.0e9, 0.30, 7850.0),
        RectangularSection(0.30, 0.50),
    )


def _info(tag: int = 1) -> ElementModelInfo:
    return ElementModelInfo(
        element_tag=tag,
        length=3.5,
        hinge_length=0.25,
        yield_moment=YIELD_MOMENT,
        plastic_moment=PLASTIC_MOMENT,
        yield_curvature=YIELD_MOMENT / (200.0e9 * 0.003125),
        yield_rotation=YIELD_ROTATION,
        max_plastic_rotation=MAX_PLASTIC_ROTATION,
    )


def _result(moment_i: float, moment_j: float, rotation_i: float = 0.0, rotation_j: float = 0.0):
    return AnalysisResult(
        status="ok",
        element_forces={1: (0.0, 0.0, moment_i, moment_j)},
        element_hinge_rotation={1: (rotation_i, rotation_j)},
    )


class TestDemandCapacity:
    def test_dcr_memakai_momen_terbesar(self) -> None:
        demands = assess_element_demands(
            _model(),
            _result(-90.0e3, 135.0e3),
            {1: _info()},
            ColumnLossConfig(),
        )
        assert len(demands) == 1
        assert demands[0].dcr == pytest.approx(135.0e3 / PLASTIC_MOMENT)
        assert demands[0].moment_demand == pytest.approx(135.0e3)
        assert not demands[0].is_failed

    def test_dcr_di_atas_ambang_gagal(self) -> None:
        demands = assess_element_demands(
            _model(),
            _result(200.0e3, 0.0),
            {1: _info()},
            ColumnLossConfig(),
        )
        assert demands[0].is_failed
        assert "DCR" in demands[0].failure_reason

    def test_rotasi_plastis_berlebih_gagal_bila_combined(self) -> None:
        demands = assess_element_demands(
            _model(),
            _result(10.0e3, 0.0, rotation_i=7.0e-3),
            {1: _info()},
            ColumnLossConfig(failure_criterion=FailureCriterion.COMBINED),
        )
        assert demands[0].is_failed
        assert "rotasi" in demands[0].failure_reason.lower()

    def test_kriteria_dcr_mengabaikan_rotasi(self) -> None:
        demands = assess_element_demands(
            _model(),
            _result(10.0e3, 0.0, rotation_i=7.0e-3),
            {1: _info()},
            ColumnLossConfig(failure_criterion=FailureCriterion.DCR),
        )
        assert not demands[0].is_failed

    def test_kriteria_rotasi_mengabaikan_dcr(self) -> None:
        demands = assess_element_demands(
            _model(),
            _result(200.0e3, 0.0),
            {1: _info()},
            ColumnLossConfig(failure_criterion=FailureCriterion.PLASTIC_ROTATION),
        )
        assert not demands[0].is_failed

    def test_info_hilang_menghasilkan_error_jelas(self) -> None:
        with pytest.raises(ValueError, match="sendi plastis"):
            assess_element_demands(_model(), _result(10.0e3, 0.0), {}, ColumnLossConfig())
