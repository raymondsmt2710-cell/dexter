"""Tes pembangkit skenario kolom hilang.

Skenario harus deterministik, hanya berisi kolom, dan bisa dijalankan
per lantai. Ini penting agar hasil antar-run bisa dibandingkan.
"""

from __future__ import annotations

import pytest

from structcollapse.analysis.column_loss_config import ColumnLossConfig
from structcollapse.analysis.scenarios import (
    generate_column_loss_scenarios,
    ground_story_column_tags,
)
from structcollapse.core.material import ElasticMaterial, RectangularSection
from structcollapse.model.frame2d import Frame2DModel
from structcollapse.model.generator import FrameGeneratorConfig, generate_frame2d


def _building(n_bays: int = 2, n_stories: int = 3) -> Frame2DModel:
    return generate_frame2d(
        FrameGeneratorConfig(
            n_bays=n_bays,
            n_stories=n_stories,
            bay_width=6.0,
            story_height=3.5,
            name="Bangunan uji skenario",
        ),
        ElasticMaterial("baja", 200.0e9, 0.30, 7850.0),
        RectangularSection(0.30, 0.50),
    )


class TestGroundStoryColumns:
    def test_hanya_kolom_lantai_dasar(self) -> None:
        model = _building()
        tags = ground_story_column_tags(model)
        assert tags == [1, 2, 3]
        for tag in tags:
            assert model.get_element(tag).element_type == "column"

    def test_urut_menaik(self) -> None:
        assert ground_story_column_tags(_building()) == sorted(
            ground_story_column_tags(_building())
        )


class TestScenarioGeneration:
    def test_satu_skenario_per_kolom_dasar(self) -> None:
        model = _building()
        scenarios = generate_column_loss_scenarios(model)
        assert len(scenarios) == 3
        assert [s.removed_element_tags for s in scenarios] == [(1,), (2,), (3,)]

    def test_nama_unik_dan_menyebut_lokasi(self) -> None:
        scenarios = generate_column_loss_scenarios(_building())
        names = [s.name for s in scenarios]
        assert len(set(names)) == len(names)
        assert all("lantai 1" in s.name for s in scenarios)
        assert all("x" in s.description for s in scenarios)

    def test_konfigurasi_diteruskan(self) -> None:
        config = ColumnLossConfig(dynamic_load_factor=1.5, max_iterations=3)
        scenarios = generate_column_loss_scenarios(_building(), config=config)
        assert all(s.config is config for s in scenarios)

    def test_lantai_lain_bisa_dipilih(self) -> None:
        model = _building(n_stories=3)
        scenarios = generate_column_loss_scenarios(model, story_index=1)
        assert [s.removed_element_tags for s in scenarios] == [(4,), (5,), (6,)]

    def test_lantai_di_luar_batas_ditolak(self) -> None:
        with pytest.raises(IndexError, match="story_index"):
            generate_column_loss_scenarios(_building(n_stories=3), story_index=3)

    def test_konfigurasi_bukan_objek_yang_benar_ditolak(self) -> None:
        with pytest.raises(TypeError):
            generate_column_loss_scenarios(  # type: ignore[arg-type]
                _building(), config={"dynamic_load_factor": 2.0}
            )
