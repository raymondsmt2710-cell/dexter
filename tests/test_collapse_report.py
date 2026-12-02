"""Tes laporan dan ekspor CSV keruntuhan progresif.

Laporan harus:
  - menyebut status dengan bahasa Indonesia yang jelas,
  - menampilkan DLF dan metode (agar tidak disalahartikan sebagai dinamis),
  - memuat disclaimer wajib,
  - jujur saat analisis tidak konvergen.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from structcollapse import DISCLAIMER_ID
from structcollapse.analysis.column_loss_config import ColumnLossConfig, ColumnLossScenario
from structcollapse.analysis.progressive_collapse import (
    CollapseIteration,
    CollapseStatus,
    ProgressiveCollapseResult,
)
from structcollapse.core.material import ElasticMaterial, RectangularSection
from structcollapse.model.frame2d import Frame2DModel
from structcollapse.model.generator import FrameGeneratorConfig, generate_frame2d
from structcollapse.output.collapse_report import (
    format_collapse_report,
    write_collapse_demands_csv,
    write_collapse_iterations_csv,
    write_collapse_summary_csv,
)


def _model() -> Frame2DModel:
    return generate_frame2d(
        FrameGeneratorConfig(n_bays=1, n_stories=2, bay_width=6.0, story_height=3.5),
        ElasticMaterial("baja", 200.0e9, 0.30, 7850.0),
        RectangularSection(0.30, 0.50),
    )


def _result(
    status: CollapseStatus,
    *,
    tag: int = 1,
    additional: tuple[int, ...] = (),
    converged: bool = True,
    note: str = "",
) -> ProgressiveCollapseResult:
    scenario = ColumnLossScenario(
        removed_element_tags=(tag,),
        name=f"Kolom hilang tag {tag}",
        description="uji",
        config=ColumnLossConfig(dynamic_load_factor=2.0),
    )
    iteration = CollapseIteration(
        iteration=1,
        removed_element_tags=(tag,),
        converged=converged,
        newly_failed_tags=additional,
        max_dcr=0.42 if converged else None,
        note=note,
    )
    return ProgressiveCollapseResult(
        scenario=scenario,
        status=status,
        iterations=(iteration,),
        failed_element_tags=(tag, *additional),
        additional_failed_tags=additional,
        failed_fraction=len(additional) / len(_model().elements),
        notes=(note,) if note else (),
    )


class TestTextReport:
    def test_memuat_identitas_dan_status(self) -> None:
        results = (
            _result(CollapseStatus.STABLE),
            _result(CollapseStatus.PROGRESSIVE_COLLAPSE, tag=2, additional=(3,)),
        )
        text = format_collapse_report(_model(), results, yield_stress_mpa=9.6)

        assert "LAPORAN KERUNTUHAN PROGRESIF" in text
        assert "Kolom hilang tag 1" in text
        assert "Kolom hilang tag 2" in text
        assert "STABIL" in text
        assert "RUNTUH PROGRESIF" in text
        assert "DLF" in text
        assert "9.60 MPa" in text
        assert DISCLAIMER_ID in text

    def test_menyebut_bukan_analisis_dinamis(self) -> None:
        text = format_collapse_report(_model(), (_result(CollapseStatus.STABLE),))
        assert "bukan" in text.lower()
        assert "dinamis" in text.lower()

    def test_nonkonvergensi_ditampilkan_jujur(self) -> None:
        result = _result(
            CollapseStatus.PROGRESSIVE_COLLAPSE,
            converged=False,
            note="analisis tidak konvergen",
        )
        text = format_collapse_report(_model(), (result,))
        assert "tidak konvergen" in text.lower()

    def test_daftar_kosong_ditolak(self) -> None:
        with pytest.raises(ValueError, match="kosong"):
            format_collapse_report(_model(), ())


class TestCsvExport:
    def test_ringkasan_csv(self, tmp_path: Path) -> None:
        results = (
            _result(CollapseStatus.STABLE),
            _result(CollapseStatus.LOCAL_FAILURE, tag=2, additional=(3,)),
        )
        path = write_collapse_summary_csv(tmp_path / "ringkasan.csv", results)
        lines = path.read_text(encoding="utf-8").splitlines()
        assert lines[0].startswith("skenario,status")
        assert len(lines) == 3
        assert "stabil" in lines[1]
        assert "kegagalan_lokal" in lines[2]

    def test_iterasi_csv(self, tmp_path: Path) -> None:
        path = write_collapse_iterations_csv(
            tmp_path / "iterasi.csv", (_result(CollapseStatus.STABLE),)
        )
        lines = path.read_text(encoding="utf-8").splitlines()
        assert "iterasi" in lines[0]
        assert len(lines) == 2

    def test_demand_csv_kosong_bila_tidak_ada_demand(self, tmp_path: Path) -> None:
        path = write_collapse_demands_csv(
            tmp_path / "demand.csv", (_result(CollapseStatus.STABLE),)
        )
        lines = path.read_text(encoding="utf-8").splitlines()
        assert len(lines) == 1
