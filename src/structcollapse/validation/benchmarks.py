"""Kasus benchmark validasi Fase 3.

Setiap kasus punya:
  - model dan beban yang eksplisit,
  - nilai acuan (analitik atau solver referensi independen),
  - toleransi,
  - referensi tertulis.

TIGA JENIS KASUS
================
1. `analitik`   : jawaban dari rumus mekanika bahan / analisis struktur.
2. `pembanding` : jawaban dari solver referensi independen (NumPy), untuk
                  kasus yang tidak punya rumus sederhana.
3. `nonlinear`  : pemeriksaan pushover terhadap teori kekakuan awal dan
                  beban leleh. Toleransi lebih longgar karena integrasi
                  sendi plastis bersifat numerik.

Referensi umum:
  - Gere & Goodno, *Mechanics of Materials* (defleksi balok).
  - McGuire, Gallagher & Ziemian, *Matrix Structural Analysis* (metode
    kekakuan langsung).
  - Scott & Fenves (2006), *J. Struct. Eng.* 132(2), integrasi sendi plastis.
  - FEMA 356 / ASCE 41 untuk konsep sendi plastis (PERLU VERIFIKASI edisi).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from structcollapse.core.geometry import FrameElement, Node
from structcollapse.core.material import ElasticMaterial, RectangularSection
from structcollapse.core.plastic_section import equivalent_yield_stress_from_moment
from structcollapse.engine.frame2d_solver import (
    LateralLoadPattern,
    PushoverSettings,
)
from structcollapse.engine.results import AnalysisResult, PushoverResult
from structcollapse.model.frame2d import Frame2DModel
from structcollapse.model.generator import FrameGeneratorConfig, generate_frame2d
from structcollapse.validation.reference import solve_linear_frame

E = 200.0e9
NU = 0.30
RHO = 7850.0
B = 0.30
H = 0.50
AREA = B * H
INERTIA = B * H**3 / 12.0

CANTILEVER_LENGTH = 3.0
CANTILEVER_LATERAL_LOAD = 10.0e3
CANTILEVER_AXIAL_LOAD = 1000.0e3
CANTILEVER_YIELD_MOMENT = 120.0e3

SIMPLY_SUPPORTED_LENGTH = 6.0
SIMPLY_SUPPORTED_LOAD = 10.0e3


def _elastic_material() -> ElasticMaterial:
    return ElasticMaterial("baja uji", E, NU, RHO)


def _section() -> RectangularSection:
    return RectangularSection(B, H)


def _cantilever_model() -> Frame2DModel:
    return Frame2DModel(
        nodes=[Node(1, 0.0, 0.0), Node(2, 0.0, CANTILEVER_LENGTH)],
        elements=[FrameElement(1, 1, 2, "column")],
        material=_elastic_material(),
        section=_section(),
        supports={1: (True, True, True)},
        name="Kantilever validasi",
        story_height=CANTILEVER_LENGTH,
    )


def _simply_supported_model() -> Frame2DModel:
    half = SIMPLY_SUPPORTED_LENGTH / 2.0
    return Frame2DModel(
        nodes=[
            Node(1, 0.0, 0.0),
            Node(2, half, 0.0),
            Node(3, SIMPLY_SUPPORTED_LENGTH, 0.0),
        ],
        elements=[
            FrameElement(1, 1, 2, "beam"),
            FrameElement(2, 2, 3, "beam"),
        ],
        material=_elastic_material(),
        section=_section(),
        supports={
            1: (True, True, False),
            3: (False, True, False),
        },
        name="Balok sederhana validasi",
        story_height=3.0,
    )


def _portal_model() -> Frame2DModel:
    return generate_frame2d(
        FrameGeneratorConfig(
            n_bays=1,
            n_stories=1,
            bay_width=6.0,
            story_height=3.5,
            support_type="fixed",
            name="Portal validasi",
        ),
        _elastic_material(),
        _section(),
    )


# ---------------------------------------------------------------------- #
# Ekstraktor nilai dari hasil
# ---------------------------------------------------------------------- #
def _disp(tag: int, dof: int) -> Callable[[AnalysisResult], float]:
    def extract(result: AnalysisResult) -> float:
        return result.displacements_by_node[tag][dof]

    return extract


def _reaction(tag: int, dof: int) -> Callable[[AnalysisResult], float]:
    def extract(result: AnalysisResult) -> float:
        return result.reactions_by_node[tag][dof]

    return extract


def _force(tag: int, index: int) -> Callable[[AnalysisResult], float]:
    def extract(result: AnalysisResult) -> float:
        return result.element_forces[tag][index]

    return extract


def _initial_stiffness(result: PushoverResult) -> float:
    points = result.converged_points
    if len(points) < 2:
        return float("nan")
    displacement = points[1].control_displacement
    if displacement == 0.0:
        return float("nan")
    return points[1].base_shear / displacement


def _max_base_shear(result: PushoverResult) -> float:
    return max((point.base_shear for point in result.converged_points), default=float("nan"))


# ---------------------------------------------------------------------- #
# Definisi kasus
# ---------------------------------------------------------------------- #
@dataclass(frozen=True)
class ElasticCheck:
    """Satu pemeriksaan pada hasil analisis elastis."""

    label: str
    expected: float
    tolerance: float
    extract: Callable[[AnalysisResult], float]
    unit: str = ""


@dataclass(frozen=True)
class PushoverCheck:
    """Satu pemeriksaan pada hasil pushover."""

    label: str
    expected: float
    tolerance: float
    extract: Callable[[PushoverResult], float]
    unit: str = ""


@dataclass(frozen=True)
class ElasticBenchmark:
    """Kasus benchmark elastis (analitik atau pembanding independen)."""

    key: str
    name: str
    kind: str
    description: str
    reference: str
    model: Frame2DModel
    loads: dict[int, tuple[float, float, float]]
    checks: tuple[ElasticCheck, ...]


@dataclass(frozen=True)
class PushoverBenchmark:
    """Kasus benchmark nonlinear (pushover)."""

    key: str
    name: str
    kind: str
    description: str
    reference: str
    model: Frame2DModel
    gravity: dict[int, tuple[float, float, float]]
    lateral: LateralLoadPattern
    settings: PushoverSettings
    yield_stress: float
    checks: tuple[PushoverCheck, ...]


BenchmarkCase = ElasticBenchmark | PushoverBenchmark


def _cantilever_lateral_case() -> ElasticBenchmark:
    load = CANTILEVER_LATERAL_LOAD
    length = CANTILEVER_LENGTH
    return ElasticBenchmark(
        key="kantilever_lateral",
        name="Kantilever lateral",
        kind="analitik",
        description=(
            "Kolom vertikal jepit di dasar, beban lateral di ujung. "
            "Menguji kekakuan lentur, rotasi, momen dasar, dan reaksi."
        ),
        reference=(
            "Gere & Goodno, Mechanics of Materials: "
            "delta = P L^3 / (3 E I), theta = P L^2 / (2 E I), M = P L"
        ),
        model=_cantilever_model(),
        loads={2: (load, 0.0, 0.0)},
        checks=(
            ElasticCheck(
                "perpindahan lateral ujung",
                load * length**3 / (3.0 * E * INERTIA),
                1.0e-6,
                _disp(2, 0),
                "m",
            ),
            ElasticCheck(
                "rotasi ujung",
                -load * length**2 / (2.0 * E * INERTIA),
                1.0e-6,
                _disp(2, 2),
                "rad",
            ),
            ElasticCheck(
                "momen dasar",
                load * length,
                1.0e-6,
                _force(1, 2),
                "N*m",
            ),
            ElasticCheck(
                "reaksi horizontal",
                -load,
                1.0e-6,
                _reaction(1, 0),
                "N",
            ),
            ElasticCheck(
                "reaksi momen",
                load * length,
                1.0e-6,
                _reaction(1, 2),
                "N*m",
            ),
        ),
    )


def _cantilever_axial_case() -> ElasticBenchmark:
    load = CANTILEVER_AXIAL_LOAD
    length = CANTILEVER_LENGTH
    return ElasticBenchmark(
        key="kantilever_aksial",
        name="Kantilever aksial",
        kind="analitik",
        description=(
            "Kolom vertikal dengan beban tekan di ujung. Menguji kekakuan "
            "aksial dan konvensi tanda gaya aksial."
        ),
        reference=(
            "Gere & Goodno, Mechanics of Materials: delta = P L / (E A); gaya aksial tekan = -P"
        ),
        model=_cantilever_model(),
        loads={2: (0.0, -load, 0.0)},
        checks=(
            ElasticCheck(
                "perpindahan aksial ujung",
                -load * length / (E * AREA),
                1.0e-6,
                _disp(2, 1),
                "m",
            ),
            ElasticCheck(
                "gaya aksial (tarik positif)",
                -load,
                1.0e-6,
                _force(1, 0),
                "N",
            ),
            ElasticCheck(
                "reaksi vertikal",
                load,
                1.0e-6,
                _reaction(1, 1),
                "N",
            ),
        ),
    )


def _simply_supported_case() -> ElasticBenchmark:
    load = SIMPLY_SUPPORTED_LOAD
    length = SIMPLY_SUPPORTED_LENGTH
    return ElasticBenchmark(
        key="balok_sederhana",
        name="Balok sederhana beban titik tengah",
        kind="analitik",
        description=(
            "Dua elemen balok, sendi-rol, beban titik di tengah. Menguji "
            "assembling elemen, reaksi, dan momen lentur."
        ),
        reference=(
            "Gere & Goodno, Mechanics of Materials: delta = P L^3 / (48 E I), M_tengah = P L / 4"
        ),
        model=_simply_supported_model(),
        loads={2: (0.0, -load, 0.0)},
        checks=(
            ElasticCheck(
                "perpindahan vertikal tengah",
                -load * length**3 / (48.0 * E * INERTIA),
                1.0e-6,
                _disp(2, 1),
                "m",
            ),
            ElasticCheck(
                "reaksi kiri",
                load / 2.0,
                1.0e-6,
                _reaction(1, 1),
                "N",
            ),
            ElasticCheck(
                "reaksi kanan",
                load / 2.0,
                1.0e-6,
                _reaction(3, 1),
                "N",
            ),
            ElasticCheck(
                "momen ujung elemen kiri",
                load * length / 4.0,
                1.0e-6,
                _force(1, 3),
                "N*m",
            ),
            ElasticCheck(
                "momen ujung elemen kanan",
                -load * length / 4.0,
                1.0e-6,
                _force(2, 2),
                "N*m",
            ),
        ),
    )


def _portal_independent_case() -> ElasticBenchmark:
    model = _portal_model()
    loads = {
        3: (20.0e3, 0.0, 0.0),
        4: (0.0, -30.0e3, 0.0),
    }
    reference = solve_linear_frame(model, loads)
    return ElasticBenchmark(
        key="portal_pembanding",
        name="Portal satu bentang: pembanding independen",
        kind="pembanding",
        description=(
            "Rangka portal dengan beban lateral dan vertikal. Tidak ada rumus "
            "sederhana, jadi hasil OpenSees dibandingkan dengan solver "
            "referensi NumPy yang memakai metode kekakuan langsung."
        ),
        reference=(
            "McGuire, Gallagher & Ziemian, Matrix Structural Analysis; "
            "solver referensi internal (direct stiffness, NumPy)"
        ),
        model=model,
        loads=loads,
        checks=(
            ElasticCheck(
                "perpindahan horizontal node 3",
                reference.displacements[3][0],
                1.0e-6,
                _disp(3, 0),
                "m",
            ),
            ElasticCheck(
                "perpindahan vertikal node 4",
                reference.displacements[4][1],
                1.0e-6,
                _disp(4, 1),
                "m",
            ),
            ElasticCheck(
                "rotasi node 3",
                reference.displacements[3][2],
                1.0e-6,
                _disp(3, 2),
                "rad",
            ),
            ElasticCheck(
                "reaksi horizontal node 1",
                reference.reactions[1][0],
                1.0e-6,
                _reaction(1, 0),
                "N",
            ),
            ElasticCheck(
                "momen dasar kolom 1",
                reference.element_forces[1][2],
                1.0e-6,
                _force(1, 2),
                "N*m",
            ),
        ),
    )


def _pushover_cantilever_case() -> PushoverBenchmark:
    model = _cantilever_model()
    yield_stress = equivalent_yield_stress_from_moment(_section(), CANTILEVER_YIELD_MOMENT)
    return PushoverBenchmark(
        key="pushover_kantilever",
        name="Pushover kantilever: kekakuan awal & beban leleh",
        kind="nonlinear",
        description=(
            "Pushover displacement-controlled pada kantilever dengan sendi "
            "plastis. Kekakuan awal harus mendekati 3EI/L^3; beban geser "
            "maksimum harus mendekati My/L (leleh pertama di dasar)."
        ),
        reference=(
            "Gere & Goodno (kekakuan awal); Scott & Fenves (2006) untuk "
            "integrasi sendi plastis; FEMA 356/ASCE 41 (konsep sendi)"
        ),
        model=model,
        gravity={2: (0.0, -1.0e3, 0.0)},
        lateral=LateralLoadPattern({2: 1.0}, "unit"),
        settings=PushoverSettings(
            target_displacement=0.02,
            max_steps=300,
            initial_step=0.00005,
            step_growth=1.5,
        ),
        yield_stress=yield_stress,
        checks=(
            PushoverCheck(
                "kekakuan awal",
                3.0 * E * INERTIA / CANTILEVER_LENGTH**3,
                0.05,
                _initial_stiffness,
                "N/m",
            ),
            PushoverCheck(
                "geser dasar maksimum",
                CANTILEVER_YIELD_MOMENT / CANTILEVER_LENGTH,
                0.10,
                _max_base_shear,
                "N",
            ),
        ),
    )


def build_benchmark_cases() -> tuple[BenchmarkCase, ...]:
    """Bangun semua kasus benchmark dalam urutan deterministik."""
    return (
        _cantilever_lateral_case(),
        _cantilever_axial_case(),
        _simply_supported_case(),
        _portal_independent_case(),
        _pushover_cantilever_case(),
    )


__all__ = [
    "BenchmarkCase",
    "ElasticBenchmark",
    "ElasticCheck",
    "PushoverBenchmark",
    "PushoverCheck",
    "build_benchmark_cases",
]
