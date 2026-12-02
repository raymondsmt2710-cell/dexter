"""Unit test untuk pembangkit model dan validasi model."""

from __future__ import annotations

import pytest

from structcollapse.core.geometry import FrameElement, Node
from structcollapse.core.material import ElasticMaterial, RectangularSection
from structcollapse.model.frame2d import Frame2DModel, ModelValidationError
from structcollapse.model.generator import (
    FrameGeneratorConfig,
    column_tags_per_story,
    generate_frame2d,
)


@pytest.fixture()
def material() -> ElasticMaterial:
    return ElasticMaterial("uji", 200e9, 0.3, 7850.0)


@pytest.fixture()
def section() -> RectangularSection:
    return RectangularSection(0.3, 0.5)


class TestGeneratorConfig:
    def test_bentang_nol_ditolak(self) -> None:
        with pytest.raises(ValueError):
            FrameGeneratorConfig(n_bays=0, n_stories=2, bay_width=6.0, story_height=3.5)

    def test_lantai_lebih_dari_sepuluh_ditolak(self) -> None:
        with pytest.raises(ValueError):
            FrameGeneratorConfig(n_bays=2, n_stories=11, bay_width=6.0, story_height=3.5)

    def test_tipe_tumpuan_tidak_dikenal(self) -> None:
        with pytest.raises(ValueError):
            FrameGeneratorConfig(
                n_bays=2,
                n_stories=2,
                bay_width=6.0,
                story_height=3.5,
                support_type="bebas",
            )


class TestGenerateFrame:
    def test_jumlah_node(self, material: ElasticMaterial, section: RectangularSection) -> None:
        cfg = FrameGeneratorConfig(n_bays=2, n_stories=3, bay_width=6.0, story_height=3.5)
        model = generate_frame2d(cfg, material, section)
        # (n_bays + 1) node per lantai, (n_stories + 1) lantai termasuk dasar.
        assert len(model.nodes) == 3 * 4

    def test_jumlah_kolom(self, material: ElasticMaterial, section: RectangularSection) -> None:
        cfg = FrameGeneratorConfig(n_bays=2, n_stories=3, bay_width=6.0, story_height=3.5)
        model = generate_frame2d(cfg, material, section)
        assert len(model.column_tags()) == 3 * 3

    def test_jumlah_balok(self, material: ElasticMaterial, section: RectangularSection) -> None:
        cfg = FrameGeneratorConfig(n_bays=2, n_stories=3, bay_width=6.0, story_height=3.5)
        model = generate_frame2d(cfg, material, section)
        # n_bays balok pada setiap lantai, termasuk balok pengikat di dasar.
        assert len(model.beam_tags()) == 2 * 4

    def test_tag_elemen_unik(self, material: ElasticMaterial, section: RectangularSection) -> None:
        cfg = FrameGeneratorConfig(n_bays=3, n_stories=4, bay_width=5.0, story_height=3.0)
        model = generate_frame2d(cfg, material, section)
        tags = [e.tag for e in model.elements]
        assert len(tags) == len(set(tags))

    def test_tag_node_unik(self, material: ElasticMaterial, section: RectangularSection) -> None:
        cfg = FrameGeneratorConfig(n_bays=3, n_stories=4, bay_width=5.0, story_height=3.0)
        model = generate_frame2d(cfg, material, section)
        tags = [n.tag for n in model.nodes]
        assert len(tags) == len(set(tags))

    def test_tinggi_total(self, material: ElasticMaterial, section: RectangularSection) -> None:
        cfg = FrameGeneratorConfig(n_bays=2, n_stories=3, bay_width=6.0, story_height=3.5)
        model = generate_frame2d(cfg, material, section)
        assert model.top_level - model.base_level == pytest.approx(10.5)

    def test_jumlah_lantai(self, material: ElasticMaterial, section: RectangularSection) -> None:
        cfg = FrameGeneratorConfig(n_bays=2, n_stories=3, bay_width=6.0, story_height=3.5)
        model = generate_frame2d(cfg, material, section)
        assert len([lv for lv in model.stories if lv > model.base_level]) == 3

    def test_tumpuan_jepit_semua_dasar(
        self, material: ElasticMaterial, section: RectangularSection
    ) -> None:
        cfg = FrameGeneratorConfig(n_bays=2, n_stories=2, bay_width=6.0, story_height=3.5)
        model = generate_frame2d(cfg, material, section)
        assert len(model.supports) == 3
        for restraints in model.supports.values():
            assert restraints == (True, True, True)

    def test_tumpuan_sendi(self, material: ElasticMaterial, section: RectangularSection) -> None:
        cfg = FrameGeneratorConfig(
            n_bays=1, n_stories=1, bay_width=6.0, story_height=3.5, support_type="pinned"
        )
        model = generate_frame2d(cfg, material, section)
        for restraints in model.supports.values():
            assert restraints == (True, True, False)

    def test_kolom_dikelompokkan_per_lantai(
        self, material: ElasticMaterial, section: RectangularSection
    ) -> None:
        cfg = FrameGeneratorConfig(n_bays=2, n_stories=3, bay_width=6.0, story_height=3.5)
        model = generate_frame2d(cfg, material, section)
        groups = column_tags_per_story(model)
        assert sorted(groups) == [0, 1, 2]
        assert all(len(tags) == 3 for tags in groups.values())

    def test_story_height_at(self, material: ElasticMaterial, section: RectangularSection) -> None:
        cfg = FrameGeneratorConfig(n_bays=2, n_stories=3, bay_width=6.0, story_height=3.5)
        model = generate_frame2d(cfg, material, section)
        assert model.story_height_at(0) == pytest.approx(3.5)
        assert model.story_height_at(2) == pytest.approx(3.5)
        with pytest.raises(IndexError):
            model.story_height_at(3)


class TestModelValidation:
    def _base_kwargs(self) -> dict:
        return {
            "nodes": (Node(1, 0.0, 0.0), Node(2, 3.0, 0.0)),
            "elements": (FrameElement(1, 1, 2),),
            "material": ElasticMaterial("uji", 200e9, 0.3, 7850.0),
            "section": RectangularSection(0.3, 0.5),
            "supports": {1: (True, True, True)},
        }

    def test_model_valid_dibuat(self) -> None:
        model = Frame2DModel(**self._base_kwargs())
        assert model.name  # default name terisi

    def test_tag_node_duplikat_ditolak(self) -> None:
        kwargs = self._base_kwargs()
        kwargs["nodes"] = (Node(1, 0.0, 0.0), Node(1, 3.0, 0.0))
        with pytest.raises(ModelValidationError, match="duplikat"):
            Frame2DModel(**kwargs)

    def test_koordinat_duplikat_ditolak(self) -> None:
        kwargs = self._base_kwargs()
        kwargs["nodes"] = (Node(1, 0.0, 0.0), Node(2, 0.0, 0.0))
        with pytest.raises(ModelValidationError, match="koordinat yang sama"):
            Frame2DModel(**kwargs)

    def test_elemen_merujuk_node_hilang_ditolak(self) -> None:
        kwargs = self._base_kwargs()
        kwargs["elements"] = (FrameElement(1, 1, 99),)
        with pytest.raises(ModelValidationError, match="node 99"):
            Frame2DModel(**kwargs)

    def test_node_yatim_ditolak(self) -> None:
        kwargs = self._base_kwargs()
        kwargs["nodes"] = (Node(1, 0.0, 0.0), Node(2, 3.0, 0.0), Node(3, 6.0, 0.0))
        with pytest.raises(ModelValidationError, match="tidak terhubung"):
            Frame2DModel(**kwargs)

    def test_tanpa_tumpuan_ditolak(self) -> None:
        kwargs = self._base_kwargs()
        kwargs["supports"] = {}
        with pytest.raises(ModelValidationError, match="minimal satu tumpuan"):
            Frame2DModel(**kwargs)

    def test_tumpuan_kurang_dof_ditolak(self) -> None:
        kwargs = self._base_kwargs()
        kwargs["supports"] = {1: (True, True)}
        with pytest.raises(ModelValidationError, match="3 nilai boolean"):
            Frame2DModel(**kwargs)

    def test_tumpuan_tidak_menahan_apa_pun_ditolak(self) -> None:
        kwargs = self._base_kwargs()
        kwargs["supports"] = {1: (False, False, False)}
        with pytest.raises(ModelValidationError, match="tidak menahan DOF"):
            Frame2DModel(**kwargs)

    def test_tanpa_penahan_horizontal_ditolak(self) -> None:
        kwargs = self._base_kwargs()
        kwargs["supports"] = {1: (False, True, False)}
        with pytest.raises(ModelValidationError, match="horizontal"):
            Frame2DModel(**kwargs)

    def test_daftar_node_dibekukan_menjadi_tuple(self) -> None:
        model = Frame2DModel(**self._base_kwargs())
        assert isinstance(model.nodes, tuple)
        assert isinstance(model.elements, tuple)
