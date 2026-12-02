"""Tes integrasi analisis kolom hilang dengan OpenSees sungguhan.

Dua skenario ekstrem diuji:
  1. Rangka kuat: kolom hilang -> STABIL (jalur beban alternatif memadai).
  2. Rangka lemah + beban besar: kolom hilang -> RUNTUH (tidak konvergen
     atau perpindahan berlebihan).

Tes ini lambat dibanding unit test, jadi hanya memakai model kecil.
"""

from __future__ import annotations

import pytest

from structcollapse.analysis.column_loss_config import ColumnLossConfig
from structcollapse.analysis.progressive_collapse import (
    CollapseStatus,
    run_progressive_collapse,
)
from structcollapse.analysis.scenarios import generate_column_loss_scenarios
from structcollapse.core.material import ElasticMaterial, RectangularSection
from structcollapse.core.plastic_section import equivalent_yield_stress_from_moment
from structcollapse.engine.opensees_bridge import is_solver_available
from structcollapse.model.frame2d import Frame2DModel
from structcollapse.model.generator import FrameGeneratorConfig, generate_frame2d

pytestmark = pytest.mark.skipif(not is_solver_available(), reason="OpenSeesPy tidak terpasang")


def _model(
    *,
    width: float = 0.50,
    depth: float = 0.80,
    n_stories: int = 2,
    load_n: float = 20.0e3,
    yield_moment_nm: float = 1000.0e3,
) -> tuple[Frame2DModel, dict[int, tuple[float, float, float]], float]:
    model = generate_frame2d(
        FrameGeneratorConfig(
            n_bays=1,
            n_stories=n_stories,
            bay_width=6.0,
            story_height=3.5,
            support_type="fixed",
            name="Rangka uji integrasi",
        ),
        ElasticMaterial("baja", 200.0e9, 0.30, 7850.0),
        RectangularSection(width, depth),
    )
    gravity = {
        node.tag: (0.0, -load_n, 0.0) for node in model.nodes if node.y > model.base_level + 1.0e-6
    }
    yield_stress = equivalent_yield_stress_from_moment(model.section, yield_moment_nm)
    return model, gravity, yield_stress


class TestStrongFrame:
    def test_kolom_hilang_tetap_stabil(self) -> None:
        model, gravity, yield_stress = _model()
        scenario = generate_column_loss_scenarios(
            model, config=ColumnLossConfig(dynamic_load_factor=2.0)
        )[0]

        result = run_progressive_collapse(model, gravity, scenario, yield_stress=yield_stress)

        assert result.status is CollapseStatus.STABLE
        assert result.additional_failed_tags == ()
        assert result.failed_fraction == pytest.approx(0.0)
        assert len(result.iterations) == 1
        assert result.iterations[0].converged
        assert result.iterations[0].max_dcr is not None
        assert result.iterations[0].max_dcr < 1.0
        assert scenario.removed_element_tags[0] not in {
            demand.element_tag for demand in result.iterations[0].demands
        }


class TestWeakFrame:
    def test_kolom_hilang_menyebabkan_keruntuhan(self) -> None:
        model, gravity, yield_stress = _model(
            width=0.20,
            depth=0.30,
            n_stories=1,
            load_n=2.0e6,
            yield_moment_nm=10.0e3,
        )
        scenario = generate_column_loss_scenarios(
            model, config=ColumnLossConfig(dynamic_load_factor=1.0)
        )[0]

        result = run_progressive_collapse(model, gravity, scenario, yield_stress=yield_stress)

        assert result.status is CollapseStatus.PROGRESSIVE_COLLAPSE
        assert result.is_collapse
