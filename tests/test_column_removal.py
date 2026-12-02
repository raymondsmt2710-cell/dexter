"""Tes penghapusan elemen dari model solver (fondasi analisis kolom hilang).

Prinsip yang diuji:
  1. Elemen yang dihapus TIDAK boleh muncul di hasil (tidak ada elemen hantu).
  2. Beban pada node yang masih terhubung tetap seimbang.
  3. Tag yang tidak ada ditolak dengan pesan jelas.
  4. Model asli tidak dimutasi (skenario bisa dijalankan berulang).
"""

from __future__ import annotations

import pytest

from structcollapse.core.material import ElasticMaterial, RectangularSection
from structcollapse.engine.frame2d_solver import Frame2DSolver
from structcollapse.engine.opensees_bridge import is_solver_available
from structcollapse.model.frame2d import Frame2DModel
from structcollapse.model.generator import FrameGeneratorConfig, generate_frame2d

pytestmark = pytest.mark.skipif(not is_solver_available(), reason="OpenSeesPy tidak terpasang")


def _portal() -> Frame2DModel:
    """Rangka 2 bentang x 2 lantai, semua tumpuan jepit."""
    return generate_frame2d(
        FrameGeneratorConfig(
            n_bays=2,
            n_stories=2,
            bay_width=6.0,
            story_height=3.5,
            support_type="fixed",
            name="Portal uji kolom hilang",
        ),
        ElasticMaterial("baja", 200.0e9, 0.30, 7850.0),
        RectangularSection(0.30, 0.50),
    )


def _gravity(model: Frame2DModel) -> dict[int, tuple[float, float, float]]:
    """Beban vertikal 100 kN pada setiap node di atas lantai dasar."""
    return {
        node.tag: (0.0, -100.0e3, 0.0) for node in model.nodes if node.y > model.base_level + 1.0e-6
    }


class TestRemovedElements:
    def test_elemen_dihapus_tidak_muncul_di_hasil(self) -> None:
        model = _portal()
        removed = 2  # kolom tengah lantai dasar
        solver = Frame2DSolver(model, removed_element_tags=(removed,))
        result = solver.run_gravity(_gravity(model))

        assert removed not in result.element_forces
        assert len(result.element_forces) == len(model.elements) - 1
        assert solver.active_element_tags == frozenset(model.element_by_tag) - {removed}

    def test_keseimbangan_vertikal_tetap_terjaga(self) -> None:
        model = _portal()
        solver = Frame2DSolver(model, removed_element_tags=(2,))
        loads = _gravity(model)
        result = solver.run_gravity(loads)

        total_load = sum(-fy for _fx, fy, _mz in loads.values())
        total_reaction = sum(ry for _rx, ry, _mz in result.reactions_by_node.values())
        assert total_reaction == pytest.approx(total_load, rel=1.0e-6)

    def test_kolom_sudut_bisa_dihapus(self) -> None:
        model = _portal()
        corner = model.column_tags()[0]
        solver = Frame2DSolver(model, removed_element_tags=(corner,))
        result = solver.run_gravity(_gravity(model))
        assert corner not in result.element_forces

    def test_tag_tidak_ada_ditolak(self) -> None:
        model = _portal()
        with pytest.raises(ValueError, match="tidak ada"):
            Frame2DSolver(model, removed_element_tags=(9999,))

    def test_model_asli_tidak_berubah(self) -> None:
        model = _portal()
        original_tags = {e.tag for e in model.elements}
        Frame2DSolver(model, removed_element_tags=(2,)).run_gravity(_gravity(model))
        assert {e.tag for e in model.elements} == original_tags

    def test_pembebanan_bertahap_sama_dengan_satu_langkah(self) -> None:
        model = _portal()
        loads = _gravity(model)
        one = Frame2DSolver(model).run_gravity(loads)
        many = Frame2DSolver(model).run_gravity(loads, load_steps=5)
        tag = model.nodes_at_level(model.top_level)[0]
        assert many.uy(tag) == pytest.approx(one.uy(tag), rel=1.0e-9)

    def test_load_steps_tidak_valid_ditolak(self) -> None:
        model = _portal()
        with pytest.raises(ValueError, match="load_steps"):
            Frame2DSolver(model).run_gravity(_gravity(model), load_steps=0)
