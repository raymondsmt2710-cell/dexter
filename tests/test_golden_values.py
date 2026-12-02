"""Tes "golden values": mengunci angka verifikasi agar tidak regresi.

TUJUAN TES INI
==============
Berbeda dari tes analitik (yang membandingkan dengan rumus), tes ini
mengunci **angka hasil** yang sudah diverifikasi secara manual pada tanggal
tertentu. Gunanya:

  - Bila hasil berubah setelah refactor, tes ini GAGAL.
  - Perubahan hasil berarti ada perubahan fisika. Harus diselidiki,
    bukan diperbarui diam-diam.

CARA MEMPERBARUI (hanya bila perubahan DISENGAJA dan DIVERIFIKASI)
=================================================================
1. Jalankan tes, lihat nilai baru.
2. Verifikasi nilai baru dengan hitungan tangan atau benchmark.
3. Perbarui konstanta di bawah DAN catat alasannya di docstring + commit.

JANGAN memperbarui angka hanya agar tes hijau. Itu menghapus nilainya.
"""

from __future__ import annotations

import pytest

from structcollapse.core.geometry import FrameElement, Node
from structcollapse.core.material import ElasticMaterial, RectangularSection
from structcollapse.core.plastic_section import (
    equivalent_yield_stress_from_moment,
    rectangular_section_properties,
)
from structcollapse.engine.frame2d_solver import (
    Frame2DSolver,
    LateralLoadPattern,
    PushoverSettings,
)
from structcollapse.engine.opensees_bridge import is_solver_available
from structcollapse.model.frame2d import Frame2DModel
from structcollapse.model.nonlinear import NonlinearModel

pytestmark = pytest.mark.skipif(not is_solver_available(), reason="OpenSeesPy tidak terpasang")

# ---------------------------------------------------------------------- #
# Parameter "dunia uji" yang tetap.
# ---------------------------------------------------------------------- #
MATERIAL_E = 200.0e9
MATERIAL_NU = 0.30
MATERIAL_RHO = 7850.0
SECTION_B = 0.30
SECTION_H = 0.50
CANTILEVER_H = 3.0
YIELD_MOMENT = 120.0e3

# Teori yang menjadi acuan (dihitung tangan, ditulis eksplisit supaya jelas):
#   I     = b*h^3/12 = 0.003125 m^4
#   S     = b*h^2/6  = 0.0125 m^3
#   K0    = 3EI/H^3  = 69.444... MN/m
#   V_y   = My/H     = 40.000 kN
#   phi_y = My/(EI)  = 1.92e-4 1/m
THEORY_INERTIA = 0.003125
THEORY_K0_MN_PER_M = 69.44444444444443
THEORY_VY_KN = 40.0
THEORY_PHI_Y = 0.000192


def _cantilever() -> Frame2DModel:
    return Frame2DModel(
        nodes=[Node(1, 0.0, 0.0), Node(2, 0.0, CANTILEVER_H)],
        elements=[FrameElement(1, 1, 2, "column")],
        material=ElasticMaterial("uji", MATERIAL_E, MATERIAL_NU, MATERIAL_RHO),
        section=RectangularSection(SECTION_B, SECTION_H),
        supports={1: (True, True, True)},
        name="Uji kantilever golden",
        story_height=CANTILEVER_H,
    )


class TestTheoryValues:
    """Nilai teori harus tetap (pengaman terhadap perubahan rumus)."""

    def test_inersia(self) -> None:
        section = RectangularSection(SECTION_B, SECTION_H)
        assert section.inertia == pytest.approx(THEORY_INERTIA)

    def test_kekakuan_kantilever(self) -> None:
        k0 = 3.0 * MATERIAL_E * THEORY_INERTIA / CANTILEVER_H**3
        assert k0 / 1e6 == pytest.approx(THEORY_K0_MN_PER_M)

    def test_kekuatan_leleh(self) -> None:
        assert pytest.approx(THEORY_VY_KN) == YIELD_MOMENT / CANTILEVER_H / 1e3

    def test_kurvatur_leleh(self) -> None:
        props = rectangular_section_properties(
            RectangularSection(SECTION_B, SECTION_H), MATERIAL_E, 9.6e6
        )
        assert props.yield_curvature == pytest.approx(THEORY_PHI_Y)


class TestGoldenCantilever:
    """Hasil numerik yang sudah diverifikasi.

    Tanggal verifikasi: Fase 1.
    Cara verifikasi: dibandingkan dengan rumus teori di atas, dan dengan
    hitungan tangan untuk rotasi plastis.
    """

    def _run(self):
        model = _cantilever()
        fy = equivalent_yield_stress_from_moment(
            RectangularSection(SECTION_B, SECTION_H), YIELD_MOMENT
        )
        solver = Frame2DSolver(model, nonlinear=NonlinearModel.PLASTIC_HINGE, yield_stress=fy)
        return solver.run_pushover(
            gravity_load_vector={2: (0.0, -1.0e3, 0.0)},
            lateral_pattern=LateralLoadPattern({2: 1.0}, "unit"),
            settings=PushoverSettings(
                target_displacement=0.02, initial_step=0.00005, step_growth=1.5
            ),
        )

    def test_kekakuan_awal_mendekati_teori(self) -> None:
        """K0 numerik = 69.19 MN/m (teori 69.44; selisih 0,37% dari geser)."""
        result = self._run()
        pts = result.converged_points
        k0 = pts[1].base_shear / pts[1].control_displacement
        assert k0 / 1e6 == pytest.approx(69.19, abs=0.30)
        # Dan harus dekat teori Euler-Bernoulli.
        assert k0 / 1e6 == pytest.approx(THEORY_K0_MN_PER_M, rel=0.02)

    def test_kekuatan_mendekati_teori(self) -> None:
        """V_max mendekati My/H = 40 kN (dalam 10%)."""
        result = self._run()
        v_max = max(p.base_shear for p in result.converged_points) / 1e3
        assert v_max == pytest.approx(THEORY_VY_KN, rel=0.10)

    def test_kurva_monoton_di_cabang_naik(self) -> None:
        """Gaya geser harus naik monoton sampai puncak (tidak ada lompatan)."""
        result = self._run()
        pts = result.converged_points
        peak = max(p.base_shear for p in pts)
        idx_peak = next(i for i, p in enumerate(pts) if p.base_shear >= peak - 1.0)
        rising = [p.base_shear for p in pts[: idx_peak + 1]]
        assert rising == sorted(rising), "Cabang naik harus monoton"


class TestGoldenBuilding:
    """Bangunan contoh 2 bentang x 3 lantai (angka acuan kinerja)."""

    def test_kapasitas_bangunan_contoh(self) -> None:
        """Angka acuan dari contoh `examples/phase1_example.py`.

        Angka ini BERGANTUNG pada parameter contoh (penampang, beban,
        kapasitas momen). Bila parameter contoh berubah, angka ini berubah
        dan harus diverifikasi ulang.
        """
        import sys
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        examples = root / "examples"
        if str(examples) not in sys.path:
            sys.path.insert(0, str(examples))
        import phase1_example as example

        from structcollapse.analysis.capacity import capacity_metrics

        model = example.build_example_model()
        gravity = example.example_gravity_vector(model)
        fy = equivalent_yield_stress_from_moment(
            example.example_section(), example.SECTION_YIELD_MOMENT_NM
        )
        solver = Frame2DSolver(model, nonlinear=NonlinearModel.PLASTIC_HINGE, yield_stress=fy)
        target = 0.02 * (model.top_level - model.base_level)
        result = solver.run_pushover(
            gravity,
            LateralLoadPattern(example.example_lateral_pattern(model), "segitiga"),
            PushoverSettings(target_displacement=target, max_steps=300, initial_step=0.0005),
        )

        metrics = capacity_metrics(result.points)
        assert metrics is not None
        # Angka acuan (diverifikasi saat Fase 1).
        assert metrics.max_base_shear / 1e3 == pytest.approx(186.5, rel=0.05)
        assert metrics.initial_stiffness / 1e6 == pytest.approx(80.7, rel=0.10)
        assert 2.0 < metrics.ductility < 4.0
        # Bangunan contoh harus selesai normal (tidak gagal).
        assert result.is_complete or result.failure_detected
        assert len(result.converged_points) >= 10
