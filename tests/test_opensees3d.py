import pytest

from structcollapse.core.geometry import FrameElement
from structcollapse.core.geometry3d import Node3D
from structcollapse.core.material import ElasticMaterial, RectangularSection
from structcollapse.engine.frame3d_solver import Frame3DSolver
from structcollapse.engine.opensees_bridge import is_solver_available
from structcollapse.model.frame3d import Frame3DModel
from structcollapse.model.generator3d import Frame3DGeneratorConfig, generate_frame3d
from structcollapse.validation.reference3d import solve_linear_frame_3d

pytestmark = pytest.mark.skipif(not is_solver_available(), reason="OpenSeesPy tidak terpasang")

E = 200.0e9
NU = 0.3
B = 0.3
H = 0.5
L = 3.0
P = 10.0e3
T = 1.0e3
SECTION = RectangularSection(B, H)
MATERIAL = ElasticMaterial("baja uji", E, NU, 7850.0)


def _cantilever() -> Frame3DModel:
    return Frame3DModel(
        nodes=[Node3D(1, 0, 0, 0), Node3D(2, L, 0, 0)],
        elements=[FrameElement(1, 1, 2, "beam")],
        material=MATERIAL,
        section=SECTION,
        supports={1: (True, True, True, True, True, True)},
    )


def test_kantilever_lentur_xy() -> None:
    result = Frame3DSolver(_cantilever()).run_gravity({2: (0, P, 0, 0, 0, 0)})
    assert result.uy(2) == pytest.approx(P * L**3 / (3 * E * SECTION.inertia_z), rel=1e-6)
    assert result.rz(2) == pytest.approx(P * L**2 / (2 * E * SECTION.inertia_z), rel=1e-6)
    assert result.reactions_by_node[1][1] == pytest.approx(-P, rel=1e-6)
    assert result.reactions_by_node[1][5] == pytest.approx(-P * L, rel=1e-6)


def test_kantilever_lentur_xz() -> None:
    result = Frame3DSolver(_cantilever()).run_gravity({2: (0, 0, P, 0, 0, 0)})
    assert result.uz(2) == pytest.approx(P * L**3 / (3 * E * SECTION.inertia_y), rel=1e-6)
    assert result.ry(2) == pytest.approx(-P * L**2 / (2 * E * SECTION.inertia_y), rel=1e-6)


def test_kantilever_torsi() -> None:
    result = Frame3DSolver(_cantilever()).run_gravity({2: (0, 0, 0, T, 0, 0)})
    g = E / (2 * (1 + NU))
    assert result.rx(2) == pytest.approx(T * L / (g * SECTION.torsion_constant), rel=1e-6)


def test_run_lateral_menjumlahkan_gravitasi_dan_lateral() -> None:
    gravity = {2: (0.0, -P, 0.0, 0.0, 0.0, 0.0)}
    lateral = {2: (P, 0.0, 0.0, 0.0, 0.0, 0.0)}
    expected = Frame3DSolver(_cantilever()).run_gravity({2: (P, -P, 0.0, 0.0, 0.0, 0.0)})
    result = Frame3DSolver(_cantilever()).run_lateral(gravity, lateral)
    assert result.ux(2) == pytest.approx(expected.ux(2), rel=1e-6)
    assert result.uy(2) == pytest.approx(expected.uy(2), rel=1e-6)


def test_run_lateral_tanpa_gravitasi_tidak_analisis_gravitasi() -> None:
    lateral = {2: (0.0, P, 0.0, 0.0, 0.0, 0.0)}
    solver = Frame3DSolver(_cantilever())
    calls: list[str] = []
    original = solver._analyze

    def spy(label: str) -> None:
        calls.append(label)
        original(label)

    solver._analyze = spy
    result = solver.run_lateral({}, lateral)

    assert calls == ["lateral"]
    assert result.uy(2) == pytest.approx(P * L**3 / (3 * E * SECTION.inertia_z), rel=1e-6)


def test_portal_3d_vs_referensi() -> None:
    model = generate_frame3d(
        Frame3DGeneratorConfig(
            n_bays_x=1,
            n_bays_z=1,
            n_stories=1,
            bay_width_x=6.0,
            bay_width_z=5.0,
            story_height=3.5,
        ),
        MATERIAL,
        SECTION,
    )
    loads = {
        5: (20.0e3, -30.0e3, 0.0, 0.0, 0.0, 0.0),
        6: (0.0, -30.0e3, 0.0, 0.0, 0.0, 0.0),
        7: (0.0, -30.0e3, 0.0, 0.0, 0.0, 0.0),
        8: (0.0, -30.0e3, 0.0, 0.0, 0.0, 0.0),
    }
    expected = solve_linear_frame_3d(model, loads)
    result = Frame3DSolver(model).run_gravity(loads)
    for tag in model.node_by_tag:
        for dof in range(6):
            assert result.displacements_by_node[tag][dof] == pytest.approx(
                expected.displacements[tag][dof], rel=1e-6, abs=1e-12
            )
