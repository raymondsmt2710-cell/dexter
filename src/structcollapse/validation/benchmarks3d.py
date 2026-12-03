"""Kasus benchmark validasi rangka 3D elastis (Fase 4A).

Setiap kasus punya model, beban, nilai acuan, toleransi, dan referensi
tertulis. Empat kasus memakai rumus analitik; dua kasus memakai solver
referensi independen (NumPy) dan ekuivalensi dengan solver 2D Fase 3.

Referensi umum:
- Gere & Goodno, *Mechanics of Materials* (defleksi balok).
- McGuire, Gallagher & Ziemian, *Matrix Structural Analysis* (metode
  kekakuan langsung elemen rangka 3D).
- Timoshenko & Goodier, *Theory of Elasticity* (torsi St. Venant).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from structcollapse.core.geometry import FrameElement
from structcollapse.core.geometry3d import Node3D
from structcollapse.core.material import ElasticMaterial, RectangularSection
from structcollapse.engine.results3d import Frame3DResult
from structcollapse.model.frame3d import Frame3DModel
from structcollapse.model.generator import FrameGeneratorConfig, generate_frame2d
from structcollapse.model.generator3d import Frame3DGeneratorConfig, generate_frame3d
from structcollapse.validation.reference import solve_linear_frame
from structcollapse.validation.reference3d import solve_linear_frame_3d

E = 200.0e9
NU = 0.30
RHO = 7850.0
B = 0.30
H = 0.50
L = 3.0
P = 10.0e3
T = 1.0e3

Loads6D = dict[int, tuple[float, float, float, float, float, float]]


@dataclass(frozen=True)
class ElasticCheck3D:
    """Satu pemeriksaan pada hasil analisis 3D elastis."""

    label: str
    expected: float
    tolerance: float
    extract: Callable[[Frame3DResult], float]
    unit: str = ""


@dataclass(frozen=True)
class ElasticBenchmark3D:
    """Kasus benchmark 3D elastis (analitik atau pembanding independen)."""

    key: str
    name: str
    kind: str
    description: str
    reference: str
    model: Frame3DModel
    loads: Loads6D
    checks: tuple[ElasticCheck3D, ...]


def _material() -> ElasticMaterial:
    return ElasticMaterial("baja uji", E, NU, RHO)


def _section() -> RectangularSection:
    return RectangularSection(B, H)


def _cantilever_model() -> Frame3DModel:
    return Frame3DModel(
        nodes=[Node3D(1, 0.0, 0.0, 0.0), Node3D(2, L, 0.0, 0.0)],
        elements=[FrameElement(1, 1, 2, "beam")],
        material=_material(),
        section=_section(),
        supports={1: (True, True, True, True, True, True)},
        name="Kantilever 3D validasi",
        story_height=L,
    )


def _disp(tag: int, dof: int) -> Callable[[Frame3DResult], float]:
    def extract(result: Frame3DResult) -> float:
        return result.displacements_by_node[tag][dof]

    return extract


def _reaction(tag: int, dof: int) -> Callable[[Frame3DResult], float]:
    def extract(result: Frame3DResult) -> float:
        return result.reactions_by_node[tag][dof]

    return extract


def _force(tag: int, index: int) -> Callable[[Frame3DResult], float]:
    def extract(result: Frame3DResult) -> float:
        return result.element_end_forces[tag][index]

    return extract


def _axial_case() -> ElasticBenchmark3D:
    expected = P * L / (E * B * H)
    return ElasticBenchmark3D(
        key="kantilever3d_aksial",
        name="Kantilever 3D aksial",
        kind="analitik",
        description=(
            "Batang horizontal jepit, beban aksial tarik di ujung. Menguji "
            "kekakuan aksial, reaksi, dan tanda gaya ujung lokal."
        ),
        reference="Gere & Goodno, Mechanics of Materials: delta = P L / (E A)",
        model=_cantilever_model(),
        loads={2: (P, 0.0, 0.0, 0.0, 0.0, 0.0)},
        checks=(
            ElasticCheck3D("perpindahan aksial ujung", expected, 1.0e-6, _disp(2, 0), "m"),
            ElasticCheck3D("reaksi aksial dasar", -P, 1.0e-6, _reaction(1, 0), "N"),
            ElasticCheck3D("gaya ujung lokal N_i", -P, 1.0e-6, _force(1, 0), "N"),
        ),
    )


def _bending_xy_case() -> ElasticBenchmark3D:
    return ElasticBenchmark3D(
        key="kantilever3d_lentur_xy",
        name="Kantilever 3D lentur bidang X-Y",
        kind="analitik",
        description=(
            "Batang horizontal, beban vertikal di ujung. Menguji lentur "
            "terhadap sumbu kuat z lokal dan tanda rotasi RZ."
        ),
        reference=(
            "Gere & Goodno, Mechanics of Materials: "
            "delta = P L^3 / (3 E Iz), theta = P L^2 / (2 E Iz)"
        ),
        model=_cantilever_model(),
        loads={2: (0.0, P, 0.0, 0.0, 0.0, 0.0)},
        checks=(
            ElasticCheck3D(
                "perpindahan vertikal ujung",
                P * L**3 / (3.0 * E * _section().inertia_z),
                1.0e-6,
                _disp(2, 1),
                "m",
            ),
            ElasticCheck3D(
                "rotasi RZ ujung",
                P * L**2 / (2.0 * E * _section().inertia_z),
                1.0e-6,
                _disp(2, 5),
                "rad",
            ),
            ElasticCheck3D("reaksi vertikal dasar", -P, 1.0e-6, _reaction(1, 1), "N"),
            ElasticCheck3D("reaksi momen dasar", -P * L, 1.0e-6, _reaction(1, 5), "N*m"),
        ),
    )


def _bending_xz_case() -> ElasticBenchmark3D:
    return ElasticBenchmark3D(
        key="kantilever3d_lentur_xz",
        name="Kantilever 3D lentur bidang X-Z",
        kind="analitik",
        description=(
            "Batang horizontal, beban horizontal Z di ujung. Menguji lentur "
            "terhadap sumbu lemah y lokal dan tanda rotasi RY."
        ),
        reference=(
            "Gere & Goodno, Mechanics of Materials: "
            "delta = P L^3 / (3 E Iy), theta = -P L^2 / (2 E Iy)"
        ),
        model=_cantilever_model(),
        loads={2: (0.0, 0.0, P, 0.0, 0.0, 0.0)},
        checks=(
            ElasticCheck3D(
                "perpindahan Z ujung",
                P * L**3 / (3.0 * E * _section().inertia_y),
                1.0e-6,
                _disp(2, 2),
                "m",
            ),
            ElasticCheck3D(
                "rotasi RY ujung",
                -P * L**2 / (2.0 * E * _section().inertia_y),
                1.0e-6,
                _disp(2, 4),
                "rad",
            ),
            ElasticCheck3D("reaksi Z dasar", -P, 1.0e-6, _reaction(1, 2), "N"),
            ElasticCheck3D("reaksi momen RY dasar", P * L, 1.0e-6, _reaction(1, 4), "N*m"),
        ),
    )


def _torsion_case() -> ElasticBenchmark3D:
    g = E / (2.0 * (1.0 + NU))
    return ElasticBenchmark3D(
        key="kantilever3d_torsi",
        name="Kantilever 3D torsi",
        kind="analitik",
        description=(
            "Batang horizontal dengan momen torsi di ujung. Menguji konstanta "
            "torsi St. Venant dan kekakuan GJ/L."
        ),
        reference=(
            "Timoshenko & Goodier, Theory of Elasticity: phi = T L / (G J), G = E / (2(1+nu))"
        ),
        model=_cantilever_model(),
        loads={2: (0.0, 0.0, 0.0, T, 0.0, 0.0)},
        checks=(
            ElasticCheck3D(
                "rotasi torsi ujung",
                T * L / (g * _section().torsion_constant),
                1.0e-6,
                _disp(2, 3),
                "rad",
            ),
            ElasticCheck3D("reaksi torsi dasar", -T, 1.0e-6, _reaction(1, 3), "N*m"),
        ),
    )


def _portal_case() -> ElasticBenchmark3D:
    model = generate_frame3d(
        Frame3DGeneratorConfig(
            n_bays_x=1,
            n_bays_z=1,
            n_stories=1,
            bay_width_x=6.0,
            bay_width_z=5.0,
            story_height=3.5,
            name="Portal 3D validasi",
        ),
        _material(),
        _section(),
    )
    loads: Loads6D = {
        5: (20.0e3, -30.0e3, 0.0, 0.0, 0.0, 0.0),
        6: (0.0, -30.0e3, 0.0, 0.0, 0.0, 0.0),
        7: (0.0, -30.0e3, 0.0, 0.0, 0.0, 0.0),
        8: (0.0, -30.0e3, 0.0, 0.0, 0.0, 0.0),
    }
    reference = solve_linear_frame_3d(model, loads)
    return ElasticBenchmark3D(
        key="portal3d_pembanding",
        name="Portal 3D vs solver referensi",
        kind="pembanding",
        description=(
            "Portal satu bentang dua arah dengan beban vertikal dan lateral. "
            "Menguji assembling 6 DOF, reaksi, dan perpindahan tiga dimensi."
        ),
        reference=(
            "Solver referensi direct stiffness 3D (NumPy) yang tidak memakai "
            "OpenSees; McGuire et al., Matrix Structural Analysis."
        ),
        model=model,
        loads=loads,
        checks=(
            ElasticCheck3D(
                "perpindahan UX node 5",
                reference.displacements[5][0],
                1.0e-6,
                _disp(5, 0),
                "m",
            ),
            ElasticCheck3D(
                "perpindahan UY node 6",
                reference.displacements[6][1],
                1.0e-6,
                _disp(6, 1),
                "m",
            ),
            ElasticCheck3D(
                "rotasi RZ node 5",
                reference.displacements[5][5],
                1.0e-6,
                _disp(5, 5),
                "rad",
            ),
            ElasticCheck3D(
                "reaksi UY dasar node 1",
                reference.reactions[1][1],
                1.0e-6,
                _reaction(1, 1),
                "N",
            ),
        ),
    )


def _equivalence_case() -> ElasticBenchmark3D:
    config = FrameGeneratorConfig(
        n_bays=1,
        n_stories=1,
        bay_width=6.0,
        story_height=3.5,
        support_type="fixed",
        name="Ekuivalensi 2D validasi",
    )
    model2d = generate_frame2d(config, _material(), _section())
    top_tags = model2d.nodes_at_level(model2d.top_level)
    loads2d = dict.fromkeys(top_tags, (10.0e3, -30.0e3, 0.0))
    reference2d = solve_linear_frame(model2d, loads2d)

    nodes3d = [Node3D(node.tag, node.x, node.y, 0.0) for node in model2d.nodes]
    supports3d: dict[int, tuple[bool, bool, bool, bool, bool, bool]] = {}
    for node in model2d.nodes:
        base = model2d.supports.get(node.tag, (False, False, False))
        supports3d[node.tag] = (base[0], base[1], True, True, True, base[2])
    model3d = Frame3DModel(
        nodes=nodes3d,
        elements=model2d.elements,
        material=_material(),
        section=_section(),
        supports=supports3d,
        name="Ekuivalensi 2D-3D validasi",
        story_height=3.5,
    )
    loads3d: Loads6D = {tag: (fx, fy, 0.0, 0.0, 0.0, mz) for tag, (fx, fy, mz) in loads2d.items()}

    top = top_tags[0]
    base_tag = model2d.base_nodes[0]
    return ElasticBenchmark3D(
        key="ekuivalensi_2d",
        name="Ekuivalensi rangka planar 2D vs 3D",
        kind="pembanding",
        description=(
            "Rangka planar dimodelkan ulang dalam 3D dengan DOF luar bidang "
            "ditahan. Hasil harus sama dengan solver 2D Fase 3."
        ),
        reference=(
            "Solver referensi 2D Fase 3 (NumPy); kasus identik secara "
            "matematis bila DOF luar bidang ditahan."
        ),
        model=model3d,
        loads=loads3d,
        checks=(
            ElasticCheck3D(
                "perpindahan UX atap",
                reference2d.displacements[top][0],
                1.0e-6,
                _disp(top, 0),
                "m",
            ),
            ElasticCheck3D(
                "perpindahan UY atap",
                reference2d.displacements[top][1],
                1.0e-6,
                _disp(top, 1),
                "m",
            ),
            ElasticCheck3D(
                "rotasi RZ atap",
                reference2d.displacements[top][2],
                1.0e-6,
                _disp(top, 5),
                "rad",
            ),
            ElasticCheck3D(
                "reaksi UX dasar",
                reference2d.reactions[base_tag][0],
                1.0e-6,
                _reaction(base_tag, 0),
                "N",
            ),
        ),
    )


def build_benchmark_cases_3d() -> tuple[ElasticBenchmark3D, ...]:
    """Bangun enam kasus validasi 3D dalam urutan tetap."""
    return (
        _axial_case(),
        _bending_xy_case(),
        _bending_xz_case(),
        _torsion_case(),
        _portal_case(),
        _equivalence_case(),
    )


__all__ = [
    "ElasticBenchmark3D",
    "ElasticCheck3D",
    "build_benchmark_cases_3d",
]
