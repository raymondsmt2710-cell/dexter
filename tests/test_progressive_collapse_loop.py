"""Tes loop analisis keruntuhan progresif dengan engine palsu.

Engine palsu dipakai supaya logika iterasi (hapus -> analisis ulang ->
deteksi kegagalan baru) bisa diuji tanpa OpenSees dan tanpa menunggu lama.
Fisika solver sungguhan diuji terpisah di tests/test_progressive_collapse_integration.py.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import pytest

from structcollapse.analysis.column_loss_config import (
    ColumnLossConfig,
    ColumnLossScenario,
    FailureCriterion,
)
from structcollapse.analysis.progressive_collapse import (
    CollapseStatus,
    run_progressive_collapse,
)
from structcollapse.core.material import ElasticMaterial, RectangularSection
from structcollapse.engine.frame2d_solver import AnalysisError
from structcollapse.engine.opensees_bridge import ElementModelInfo
from structcollapse.engine.results import AnalysisResult
from structcollapse.model.frame2d import Frame2DModel
from structcollapse.model.generator import FrameGeneratorConfig, generate_frame2d

YIELD_ROTATION = 1.0e-3


def _model() -> Frame2DModel:
    return generate_frame2d(
        FrameGeneratorConfig(n_bays=1, n_stories=1, bay_width=6.0, story_height=3.5),
        ElasticMaterial("baja", 200.0e9, 0.30, 7850.0),
        RectangularSection(0.30, 0.50),
    )


def _infos(model: Frame2DModel) -> dict[int, ElementModelInfo]:
    return {
        tag: ElementModelInfo(
            element_tag=tag,
            length=3.5,
            hinge_length=0.25,
            yield_moment=120.0e3,
            plastic_moment=180.0e3,
            yield_curvature=1.0e-4,
            yield_rotation=YIELD_ROTATION,
            max_plastic_rotation=6.0e-3,
        )
        for tag in model.element_by_tag
    }


def _gravity(model: Frame2DModel) -> dict[int, tuple[float, float, float]]:
    return {
        node.tag: (0.0, -100.0e3, 0.0) for node in model.nodes if node.y > model.base_level + 1.0e-6
    }


class FakeEngine:
    """Engine gravitasi palsu: mengembalikan momen sesuai skrip."""

    def __init__(
        self,
        model: Frame2DModel,
        removed: frozenset[int],
        moments: dict[int, float],
        *,
        fail_analysis: bool = False,
        recorder: dict[str, Any] | None = None,
    ) -> None:
        self.model = model
        self.removed = removed
        self.moments = moments
        self.fail_analysis = fail_analysis
        self.recorder = recorder
        self.element_infos = _infos(model)

    def run_gravity(
        self,
        load_vector: dict[int, tuple[float, float, float]],
        *,
        load_steps: int = 1,
    ) -> AnalysisResult:
        if self.recorder is not None:
            self.recorder.setdefault("calls", []).append((self.removed, load_vector, load_steps))
        if self.fail_analysis:
            raise AnalysisError("struktur tidak konvergen (uji)", "not_converged")
        forces = {
            tag: (0.0, 0.0, self.moments.get(tag, 10.0e3), 0.0)
            for tag in self.model.element_by_tag
            if tag not in self.removed
        }
        rotations = dict.fromkeys(forces, (0.0, 0.0))
        return AnalysisResult(status="ok", element_forces=forces, element_hinge_rotation=rotations)


def _run(
    script: list[dict[int, float]],
    *,
    config: ColumnLossConfig | None = None,
    removed: tuple[int, ...] = (1,),
    fail_at: int | None = None,
    recorder: dict[str, Any] | None = None,
):
    model = _model()
    infos = _infos(model)
    scenario = ColumnLossScenario(removed_element_tags=removed, config=config or ColumnLossConfig())
    calls = {"index": 0}

    def factory(tags: frozenset[int]) -> FakeEngine:
        index = calls["index"]
        calls["index"] += 1
        moments = script[index] if index < len(script) else script[-1]
        return FakeEngine(
            model,
            tags,
            moments,
            fail_analysis=fail_at is not None and index == fail_at,
            recorder=recorder,
        )

    result = run_progressive_collapse(
        model,
        _gravity(model),
        scenario,
        engine_factory=factory,
    )
    return model, result, calls["index"], infos


class TestStableScenario:
    def test_tidak_ada_kegagalan_tambahan(self) -> None:
        _model_obj, result, calls, _ = _run([{}])
        assert result.status is CollapseStatus.STABLE
        assert result.failed_element_tags == (1,)
        assert result.additional_failed_tags == ()
        assert len(result.iterations) == 1
        assert calls == 1
        assert result.failed_fraction == pytest.approx(0.0)

    def test_dlf_diterapkan_pada_beban(self) -> None:
        recorder: dict[str, Any] = {}
        _run([{}], recorder=recorder)
        removed, loads, _steps = recorder["calls"][0]
        assert removed == frozenset({1})
        assert all(fy == pytest.approx(-200.0e3) for _fx, fy, _mz in loads.values())

    def test_dlf_bisa_dimatikan(self) -> None:
        recorder: dict[str, Any] = {}
        _run(
            [{}],
            config=ColumnLossConfig(include_dynamic_factor_in_gravity=False),
            recorder=recorder,
        )
        _removed, loads, _steps = recorder["calls"][0]
        assert all(fy == pytest.approx(-100.0e3) for _fx, fy, _mz in loads.values())

    def test_gravity_load_steps_diteruskan(self) -> None:
        recorder: dict[str, Any] = {}
        _run([{}], config=ColumnLossConfig(gravity_load_steps=7), recorder=recorder)
        _removed, _loads, steps = recorder["calls"][0]
        assert steps == 7

    def test_deformasi_berlebihan_dianggap_keruntuhan(self) -> None:
        model = _model()
        scenario = ColumnLossScenario(removed_element_tags=(1,))
        huge = AnalysisResult(
            status="ok",
            displacements_by_node={2: (2.0, 0.0, 0.0)},  # 2 m >> 10% tinggi
            element_forces={},
        )

        def factory(_tags: frozenset[int]) -> FakeEngine:
            engine = FakeEngine(model, frozenset({1}), {})
            engine.run_gravity = lambda *_a, **_k: huge  # type: ignore[method-assign]
            return engine

        result = run_progressive_collapse(model, _gravity(model), scenario, engine_factory=factory)
        assert result.status is CollapseStatus.PROGRESSIVE_COLLAPSE
        assert result.iterations[0].converged is True
        assert (
            "deformasi" in " ".join(result.notes).lower()
            or "perpindahan" in " ".join(result.notes).lower()
        )


class TestPropagation:
    def test_kegagalan_menjalar_lalu_stabil(self) -> None:
        config = ColumnLossConfig(collapse_fraction=0.6)
        _, result, calls, _ = _run([{2: 200.0e3}, {}], config=config)
        assert result.status is CollapseStatus.LOCAL_FAILURE
        assert result.failed_element_tags == (1, 2)
        assert result.additional_failed_tags == (2,)
        assert calls == 2
        assert len(result.iterations) == 2
        assert result.iterations[0].newly_failed_tags == (2,)
        assert result.iterations[1].newly_failed_tags == ()

    def test_kegagalan_berulang_sampai_batas_iterasi(self) -> None:
        config = ColumnLossConfig(max_iterations=2, collapse_fraction=1.0)
        _, result, calls, _ = _run(
            [{2: 200.0e3}, {3: 200.0e3}, {4: 200.0e3}],
            config=config,
        )
        assert result.status is CollapseStatus.PROGRESSIVE_COLLAPSE
        assert calls == 2
        assert "batas iterasi" in " ".join(result.notes).lower()


class TestCollapseDetection:
    def test_nonkonvergensi_dianggap_keruntuhan(self) -> None:
        _, result, calls, _ = _run([{}], fail_at=0)
        assert result.status is CollapseStatus.PROGRESSIVE_COLLAPSE
        assert calls == 1
        assert result.iterations[0].converged is False
        assert "tidak konvergen" in " ".join(result.notes).lower()

    def test_fraksi_kegagalan_melebihi_ambang(self) -> None:
        config = ColumnLossConfig(collapse_fraction=0.25)
        _, result, calls, _ = _run([{2: 200.0e3, 3: 200.0e3}], config=config)
        assert result.status is CollapseStatus.PROGRESSIVE_COLLAPSE
        assert calls == 1
        assert result.additional_failed_tags == (2, 3)
        assert result.failed_fraction == pytest.approx(0.5)

    def test_kriteria_dcr_saja_tidak_terpengaruh_rotasi(self) -> None:
        config = ColumnLossConfig(failure_criterion=FailureCriterion.DCR)
        _, result, _calls, _ = _run([{}], config=config)
        assert result.status is CollapseStatus.STABLE


class TestInputValidation:
    def test_yield_stress_wajib_bila_tanpa_engine_factory(self) -> None:
        model = _model()
        scenario = ColumnLossScenario(removed_element_tags=(1,))
        with pytest.raises(ValueError, match="yield_stress"):
            run_progressive_collapse(model, _gravity(model), scenario)

    def test_engine_factory_harus_menghasilkan_engine(self) -> None:
        model = _model()
        scenario = ColumnLossScenario(removed_element_tags=(1,))
        with pytest.raises(TypeError, match="engine"):
            run_progressive_collapse(
                model,
                _gravity(model),
                scenario,
                engine_factory=lambda _tags: object(),  # type: ignore[arg-type,return-value]
            )


class FakeProtocolEngine:
    """Memastikan Protocol engine tidak membutuhkan atribut lain."""

    def __init__(self, infos: Mapping[int, ElementModelInfo]) -> None:
        self.element_infos = infos

    def run_gravity(
        self,
        load_vector: dict[int, tuple[float, float, float]],
        *,
        load_steps: int = 1,
    ) -> AnalysisResult:
        return AnalysisResult(status="ok")
