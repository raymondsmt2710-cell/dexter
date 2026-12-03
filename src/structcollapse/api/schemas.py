"""Skema Pydantic untuk API GUI StructCollapse AI.

Skema ini adalah kontrak antara frontend dan backend. Semua nilai engineering
yang dikirim pengguna divalidasi di sini sebelum menyentuh generator atau
solver. Nilai contoh pada :func:`demo_request` hanya untuk demonstrasi dan
ditandai ``PERLU VERIFIKASI``; bukan rekomendasi desain.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

SupportType = Literal["fixed", "pinned"]
LateralDirection = Literal["X", "Z"]


class _StrictModel(BaseModel):
    """Model dasar yang menolak field tak dikenal."""

    model_config = ConfigDict(extra="forbid")


class MaterialIn(_StrictModel):
    """Material elastis isotropik yang dimasukkan pengguna.

    Attributes:
        name: Nama material untuk pelaporan.
        elastic_modulus: Modulus elastisitas E dalam pascal (N/m^2).
        poisson_ratio: Rasio Poisson; harus stabil (``-1 < nu < 0.5``).
        density: Massa jenis dalam kg/m^3.
    """

    name: str = Field(min_length=1, max_length=120)
    elastic_modulus: float = Field(gt=0.0)
    poisson_ratio: float = Field(gt=-1.0, lt=0.5)
    density: float = Field(gt=0.0)


class SectionIn(_StrictModel):
    """Penampang persegi panjang seragam.

    Attributes:
        width: Lebar penampang b (m).
        depth: Tinggi/kedalaman penampang h (m).
    """

    width: float = Field(gt=0.0, le=10.0)
    depth: float = Field(gt=0.0, le=10.0)


class FrameConfigIn(_StrictModel):
    """Parameter grid bangunan rangka 3D.

    Attributes:
        n_bays_x: Jumlah bentang arah X (1..10).
        n_bays_z: Jumlah bentang arah Z (1..10).
        n_stories: Jumlah lantai (1..10).
        bay_width_x: Lebar bentang X (m).
        bay_width_z: Lebar bentang Z (m).
        story_height: Tinggi antar lantai (m).
        support_type: ``fixed`` atau ``pinned``.
    """

    n_bays_x: int = Field(ge=1, le=10)
    n_bays_z: int = Field(ge=1, le=10)
    n_stories: int = Field(ge=1, le=10)
    bay_width_x: float = Field(gt=0.0, le=100.0)
    bay_width_z: float = Field(gt=0.0, le=100.0)
    story_height: float = Field(gt=0.0, le=20.0)
    support_type: SupportType = "fixed"


class LoadsIn(_StrictModel):
    """Beban nodal sederhana untuk vertical slice.

    Attributes:
        gravity_per_floor_node: Beban gravitasi vertikal per node di atas
            dasar, dalam newton. Nilai positif berarti ke bawah.
        lateral_top: Beban lateral di satu node atap, dalam newton.
        lateral_direction: Arah beban lateral, ``X`` atau ``Z``.
    """

    gravity_per_floor_node: float = Field(ge=0.0, le=1.0e9)
    lateral_top: float = Field(ge=0.0, le=1.0e9)
    lateral_direction: LateralDirection = "X"


class AnalyzeRequest(_StrictModel):
    """Permintaan analisis elastis linier satu model rangka 3D."""

    config: FrameConfigIn
    material: MaterialIn
    section: SectionIn
    loads: LoadsIn


class NodeOut(_StrictModel):
    """Node model untuk viewer 3D."""

    tag: int
    x: float
    y: float
    z: float


class ElementOut(_StrictModel):
    """Elemen rangka untuk viewer 3D."""

    tag: int
    node_i: int
    node_j: int
    element_type: str


class ModelOut(_StrictModel):
    """Geometri model yang dikembalikan ke frontend."""

    nodes: list[NodeOut]
    elements: list[ElementOut]


class DisplacementOut(_StrictModel):
    """Perpindahan enam komponen satu node (m dan rad)."""

    tag: int
    ux: float
    uy: float
    uz: float
    rx: float
    ry: float
    rz: float


class ReactionOut(_StrictModel):
    """Reaksi enam komponen satu node tumpuan (N dan N*m)."""

    tag: int
    fx: float
    fy: float
    fz: float
    mx: float
    my: float
    mz: float


class SummaryOut(_StrictModel):
    """Ringkasan angka penting hasil analisis.

    Attributes:
        max_displacement: Norma translasi terbesar (m).
        max_displacement_node: Node dengan translasi terbesar.
        top_node_tag: Node atap yang dipakai untuk ringkasan.
        top_ux, top_uy, top_uz: Perpindahan node atap (m).
        total_fx, total_fy, total_fz: Jumlah reaksi gaya (N).
        total_mx, total_my, total_mz: Jumlah reaksi momen (N*m).
        node_count, element_count: Jumlah node dan elemen.
        story_count: Jumlah lantai.
        height: Tinggi total dari dasar ke atap (m).
    """

    max_displacement: float
    max_displacement_node: int
    top_node_tag: int
    top_ux: float
    top_uy: float
    top_uz: float
    total_fx: float
    total_fy: float
    total_fz: float
    total_mx: float
    total_my: float
    total_mz: float
    node_count: int
    element_count: int
    story_count: int
    height: float


class AnalysisOut(_StrictModel):
    """Response lengkap satu analisis elastis linier."""

    model: ModelOut
    displacements: list[DisplacementOut]
    reactions: list[ReactionOut]
    summary: SummaryOut
    notes: list[str]
    elapsed_ms: float
    solver: str
    disclaimer: str


class HealthOut(_StrictModel):
    """Status kesehatan API dan ketersediaan solver."""

    status: str
    solver_available: bool
    version: str


def demo_request() -> AnalyzeRequest:
    """Kembalikan permintaan contoh yang sama dengan ``examples/phase4a_3d_frame.py``.

    Semua angka adalah ANGKA CONTOH, bukan rekomendasi desain.
    ``PERLU VERIFIKASI``: hitung beban dari SNI 1727/SNI 1726 dan material
    dari sertifikat proyek nyata.
    """
    return AnalyzeRequest(
        config=FrameConfigIn(
            n_bays_x=2,
            n_bays_z=1,
            n_stories=2,
            bay_width_x=6.0,
            bay_width_z=5.0,
            story_height=3.5,
            support_type="fixed",
        ),
        material=MaterialIn(
            name="Material contoh (E baja nominal)",
            elastic_modulus=200.0e9,
            poisson_ratio=0.30,
            density=7850.0,
        ),
        section=SectionIn(width=0.30, depth=0.50),
        loads=LoadsIn(
            gravity_per_floor_node=20_000.0,
            lateral_top=15_000.0,
            lateral_direction="X",
        ),
    )


__all__ = [
    "AnalysisOut",
    "AnalyzeRequest",
    "DisplacementOut",
    "ElementOut",
    "FrameConfigIn",
    "HealthOut",
    "LoadsIn",
    "MaterialIn",
    "ModelOut",
    "NodeOut",
    "ReactionOut",
    "SectionIn",
    "SummaryOut",
    "demo_request",
]
