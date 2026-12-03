"""Generator grid rangka 3D deterministik.

Skema penomoran mengikuti ``docs/PHASE4A_DESIGN.md`` bagian 7.2:

1. Semua node, urut lantai -> grid Z -> grid X.
2. Semua kolom.
3. Semua balok arah X.
4. Semua balok arah Z.

Balok dasar (grade beam) ikut dibuat, konsisten dengan generator 2D, agar
semua node dasar terhubung dan tidak dianggap yatim oleh ``Frame3DModel``.

Tidak ada diafragma pelat. Hanya balok dan kolom.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from structcollapse.core.geometry import FrameElement
from structcollapse.core.geometry3d import Node3D
from structcollapse.core.material import ElasticMaterial, RectangularSection
from structcollapse.model.frame3d import Frame3DModel

SupportType = Literal["fixed", "pinned"]

_FIXED_RESTRAINTS: tuple[bool, bool, bool, bool, bool, bool] = (
    True,
    True,
    True,
    True,
    True,
    True,
)
_PINNED_RESTRAINTS: tuple[bool, bool, bool, bool, bool, bool] = (
    True,
    True,
    True,
    False,
    False,
    False,
)


@dataclass(frozen=True)
class Frame3DGeneratorConfig:
    """Parameter grid 3D yang dapat divalidasi sebelum model dibangun.

    Attributes:
        n_bays_x: Jumlah bentang arah X (>= 1).
        n_bays_z: Jumlah bentang arah Z (>= 1).
        n_stories: Jumlah lantai (1..10).
        bay_width_x: Lebar bentang X (m).
        bay_width_z: Lebar bentang Z (m).
        story_height: Tinggi antar lantai (m).
        support_type: ``"fixed"`` atau ``"pinned"``.
        name: Nama model untuk laporan.
    """

    n_bays_x: int
    n_bays_z: int
    n_stories: int
    bay_width_x: float
    bay_width_z: float
    story_height: float
    support_type: SupportType = "fixed"
    name: str = "Bangunan Rangka 3D"

    def __post_init__(self) -> None:
        if self.n_bays_x < 1:
            raise ValueError("n_bays_x harus >= 1")
        if self.n_bays_z < 1:
            raise ValueError("n_bays_z harus >= 1")
        if not 1 <= self.n_stories <= 10:
            raise ValueError("n_stories harus antara 1 dan 10")
        if self.bay_width_x <= 0:
            raise ValueError("bay_width_x harus > 0")
        if self.bay_width_z <= 0:
            raise ValueError("bay_width_z harus > 0")
        if self.story_height <= 0:
            raise ValueError("story_height harus > 0")
        if self.support_type not in ("fixed", "pinned"):
            raise ValueError("support_type harus 'fixed' atau 'pinned'")


def _node_tag(j: int, k: int, i: int, nx: int, nz: int) -> int:
    """Tag node deterministik: ``j * nx * nz + k * nx + i + 1``."""
    return j * nx * nz + k * nx + i + 1


def generate_frame3d(
    config: Frame3DGeneratorConfig,
    material: ElasticMaterial,
    section: RectangularSection,
) -> Frame3DModel:
    """Bangun model rangka 3D dari konfigurasi grid.

    Args:
        config: Parameter grid tervalidasi.
        material: Material elastis untuk seluruh elemen.
        section: Penampang persegi panjang untuk seluruh elemen.

    Returns:
        ``Frame3DModel`` dengan penomoran deterministik dan tumpuan di dasar.
    """
    nx = config.n_bays_x + 1
    nz = config.n_bays_z + 1

    nodes: list[Node3D] = []
    node_tags: dict[tuple[int, int, int], int] = {}
    for j in range(config.n_stories + 1):
        for k in range(nz):
            for i in range(nx):
                tag = _node_tag(j, k, i, nx, nz)
                node_tags[(j, k, i)] = tag
                nodes.append(
                    Node3D(
                        tag,
                        i * config.bay_width_x,
                        j * config.story_height,
                        k * config.bay_width_z,
                    )
                )

    elements: list[FrameElement] = []
    counter = 1

    # Kolom: menghubungkan level j ke j + 1 pada grid yang sama.
    for j in range(config.n_stories):
        for k in range(nz):
            for i in range(nx):
                elements.append(
                    FrameElement(
                        counter,
                        node_tags[(j, k, i)],
                        node_tags[(j + 1, k, i)],
                        "column",
                    )
                )
                counter += 1

    # Balok arah X.
    for j in range(config.n_stories + 1):
        for k in range(nz):
            for i in range(config.n_bays_x):
                elements.append(
                    FrameElement(
                        counter,
                        node_tags[(j, k, i)],
                        node_tags[(j, k, i + 1)],
                        "beam",
                    )
                )
                counter += 1

    # Balok arah Z.
    for j in range(config.n_stories + 1):
        for k in range(config.n_bays_z):
            for i in range(nx):
                elements.append(
                    FrameElement(
                        counter,
                        node_tags[(j, k, i)],
                        node_tags[(j, k + 1, i)],
                        "beam",
                    )
                )
                counter += 1

    restraints = _FIXED_RESTRAINTS if config.support_type == "fixed" else _PINNED_RESTRAINTS
    supports = {node_tags[(0, k, i)]: restraints for k in range(nz) for i in range(nx)}

    return Frame3DModel(
        nodes=nodes,
        elements=elements,
        material=material,
        section=section,
        supports=supports,
        name=config.name,
        story_height=config.story_height,
    )


def column_tags_per_story(model: Frame3DModel) -> dict[int, list[int]]:
    """Kelompokkan tag kolom per indeks lantai (0 = lantai dasar).

    Indeks dihitung dari elevasi ujung bawah kolom relatif terhadap
    ``base_level``, dibagi ``story_height`` model.
    """
    result: dict[int, list[int]] = {}
    base = model.base_level
    for elem in model.elements:
        if elem.element_type != "column":
            continue
        y_i = model.get_node(elem.node_i).y
        y_j = model.get_node(elem.node_j).y
        story_index = round((min(y_i, y_j) - base) / model.story_height)
        result.setdefault(story_index, []).append(elem.tag)
    return result
