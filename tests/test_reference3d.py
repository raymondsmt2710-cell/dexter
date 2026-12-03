import pytest

from structcollapse.core.geometry import FrameElement
from structcollapse.core.geometry3d import Node3D
from structcollapse.core.material import ElasticMaterial, RectangularSection
from structcollapse.engine.results3d import Frame3DResult
from structcollapse.model.frame3d import Frame3DModel
from structcollapse.model.generator import FrameGeneratorConfig, generate_frame2d
from structcollapse.validation.reference import solve_linear_frame
from structcollapse.validation.reference3d import (
    ReferenceSolver3DError,
    solve_linear_frame_3d,
)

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


def test_frame3d_result_accessors() -> None:
    result = Frame3DResult(
        displacements_by_node={1: (1.0, 2.0, 3.0, 4.0, 5.0, 6.0)},
        reactions_by_node={1: (0.0, 0.0, 0.0, 0.0, 0.0, 0.0)},
        element_end_forces={1: tuple(float(value) for value in range(12))},
    )
    assert result.ux(1) == 1.0
    assert result.uy(1) == 2.0
    assert result.uz(1) == 3.0
    assert result.rx(1) == 4.0
    assert result.ry(1) == 5.0
    assert result.rz(1) == 6.0


def test_aksial() -> None:
    result = solve_linear_frame_3d(_cantilever(), {2: (P, 0, 0, 0, 0, 0)})
    assert result.displacements[2][0] == pytest.approx(P * L / (E * SECTION.area))
    assert result.reactions[1][0] == pytest.approx(-P)
    assert result.element_forces[1][0] == pytest.approx(-P)


def test_lentur_bidang_xy() -> None:
    result = solve_linear_frame_3d(_cantilever(), {2: (0, P, 0, 0, 0, 0)})
    assert result.displacements[2][1] == pytest.approx(P * L**3 / (3 * E * SECTION.inertia_z))
    assert result.displacements[2][5] == pytest.approx(P * L**2 / (2 * E * SECTION.inertia_z))
    assert result.reactions[1][1] == pytest.approx(-P)
    assert result.reactions[1][5] == pytest.approx(-P * L)


def test_lentur_bidang_xz() -> None:
    result = solve_linear_frame_3d(_cantilever(), {2: (0, 0, P, 0, 0, 0)})
    assert result.displacements[2][2] == pytest.approx(P * L**3 / (3 * E * SECTION.inertia_y))
    assert result.displacements[2][4] == pytest.approx(-P * L**2 / (2 * E * SECTION.inertia_y))
    assert result.reactions[1][2] == pytest.approx(-P)
    assert result.reactions[1][4] == pytest.approx(P * L)


def test_torsi() -> None:
    result = solve_linear_frame_3d(_cantilever(), {2: (0, 0, 0, T, 0, 0)})
    g = E / (2 * (1 + NU))
    assert result.displacements[2][3] == pytest.approx(T * L / (g * SECTION.torsion_constant))
    assert result.reactions[1][3] == pytest.approx(-T)


def test_beban_node_tidak_ada_ditolak() -> None:
    with pytest.raises(ValueError, match="tidak ada"):
        solve_linear_frame_3d(_cantilever(), {99: (P, 0, 0, 0, 0, 0)})


def test_beban_harus_enam_komponen() -> None:
    with pytest.raises(ValueError, match="6 nilai"):
        solve_linear_frame_3d(_cantilever(), {2: (P, 0, 0)})


def test_struktur_singular_ditolak() -> None:
    model = Frame3DModel(
        nodes=[Node3D(1, 0, 0, 0), Node3D(2, L, 0, 0)],
        elements=[FrameElement(1, 1, 2, "beam")],
        material=MATERIAL,
        section=SECTION,
        supports={1: (True, True, True, False, False, False)},
    )
    with pytest.raises(ReferenceSolver3DError, match="singular"):
        solve_linear_frame_3d(model, {2: (P, 0, 0, 0, 0, 0)})


def test_ekuivalensi_2d() -> None:
    config = FrameGeneratorConfig(
        n_bays=2, n_stories=2, bay_width=6.0, story_height=3.5, support_type="fixed"
    )
    model2d = generate_frame2d(config, MATERIAL, SECTION)
    loads2d = dict.fromkeys(model2d.nodes_at_level(model2d.top_level), (10.0e3, 0.0, 0.0))

    reference2d = solve_linear_frame(model2d, loads2d)

    nodes3d = [Node3D(n.tag, n.x, n.y, 0.0) for n in model2d.nodes]
    supports3d = {}
    for node in model2d.nodes:
        base = model2d.supports.get(node.tag, (False, False, False))
        supports3d[node.tag] = (base[0], base[1], True, True, True, base[2])
    model3d = Frame3DModel(
        nodes=nodes3d,
        elements=model2d.elements,
        material=MATERIAL,
        section=SECTION,
        supports=supports3d,
    )
    loads3d = {tag: (fx, fy, 0.0, 0.0, 0.0, mz) for tag, (fx, fy, mz) in loads2d.items()}
    reference3d = solve_linear_frame_3d(model3d, loads3d)

    for tag in model2d.node_by_tag:
        assert reference3d.displacements[tag][0] == pytest.approx(
            reference2d.displacements[tag][0], rel=1e-9, abs=1e-12
        )
        assert reference3d.displacements[tag][1] == pytest.approx(
            reference2d.displacements[tag][1], rel=1e-9, abs=1e-12
        )
        assert reference3d.displacements[tag][5] == pytest.approx(
            reference2d.displacements[tag][2], rel=1e-9, abs=1e-12
        )
