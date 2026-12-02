"""Geometri dasar untuk model rangka 2D (bidang X-Y).

Konvensi yang dipakai konsisten di seluruh aplikasi:
  - X : horizontal (arah memanjang bangunan)
  - Y : vertikal ke atas
  - Rotasi : berlawanan arah jarum jam (CCW), positif
  - Derajat kebebasan per node (2D): [UX, UY, RZ]

Semua nilai panjang dalam meter.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum
from math import atan2, degrees, hypot


class DOF(IntEnum):
    """Indeks derajat kebebasan lokal per node pada rangka 2D."""

    UX = 0
    UY = 1
    RZ = 2


DOF_PER_NODE: int = 3
"""Jumlah DOF per node pada elemen rangka 2D (UX, UY, RZ)."""


@dataclass(frozen=True)
class Node:
    """Titik nodal pada bidang X-Y.

    Attributes:
        tag: Nomor unik node (integer positif).
        x: Koordinat horizontal (m).
        y: Koordinat vertikal (m).
    """

    tag: int
    x: float
    y: float

    def __post_init__(self) -> None:
        if self.tag <= 0:
            raise ValueError("tag node harus > 0")

    def as_tuple(self) -> tuple[float, float]:
        """Kembalikan koordinat sebagai (x, y)."""
        return (self.x, self.y)


@dataclass(frozen=True)
class FrameElement:
    """Elemen rangka (balok/kolom) yang menghubungkan dua node.

    Attributes:
        tag: Nomor unik elemen (integer positif).
        node_i: Tag node awal.
        node_j: Tag node akhir.
        element_type: "column" (kolom), "beam" (balok), atau "brace" (bracing).
            Klasifikasi ini dipakai untuk pelaporan dan untuk logika skenario
            kolom hilang di Fase 2.
    """

    tag: int
    node_i: int
    node_j: int
    element_type: str = "beam"

    def __post_init__(self) -> None:
        if self.tag <= 0:
            raise ValueError("tag elemen harus > 0")
        if self.node_i == self.node_j:
            raise ValueError("node_i dan node_j tidak boleh sama")
        if self.element_type not in {"column", "beam", "brace"}:
            raise ValueError(
                f"element_type tidak dikenal: {self.element_type!r}. "
                "Gunakan 'column', 'beam', atau 'brace'."
            )


def element_length(node_i: Node, node_j: Node) -> float:
    """Panjang elemen L = sqrt(dx^2 + dy^2) (m)."""
    length = hypot(node_j.x - node_i.x, node_j.y - node_i.y)
    if length <= 0.0:
        raise ValueError(f"Elemen antara node {node_i.tag} dan {node_j.tag} panjangnya nol")
    return length


def element_angle_deg(node_i: Node, node_j: Node) -> float:
    """Sudut elemen terhadap sumbu X global, dalam derajat (-180, 180].

    Sama dengan orientasi sumbu lokal x' elemen terhadap X global. Dipakai
    untuk memeriksa apakah elemen vertikal (kolom) atau horizontal (balok).
    """
    return degrees(atan2(node_j.y - node_i.y, node_j.x - node_i.x))


def direction_cosines(node_i: Node, node_j: Node) -> tuple[float, float]:
    """Kosinus arah (c, s) dari node i ke node j.

    c = cos(theta) = dx / L,  s = sin(theta) = dy / L

    Nilai ini dipakai pada matriks transformasi lokal-global elemen rangka 2D
    (lihat, mis. McGuire, Gallagher & Ziemian, "Matrix Structural Analysis",
    Bab 4; atau Cook et al., "Concepts and Applications of Finite Element
    Analysis"). Teori publik, bukan salinan kode program lain.
    """
    length = element_length(node_i, node_j)
    c = (node_j.x - node_i.x) / length
    s = (node_j.y - node_i.y) / length
    return c, s


def transformation_matrix(node_i: Node, node_j: Node) -> tuple[tuple[float, ...], ...]:
    """Matriks transformasi 6x6 dari koordinat lokal elemen ke global 2D.

    T = [[ c,  s, 0,  0,  0, 0],
         [-s,  c, 0,  0,  0, 0],
         [ 0,  0, 1,  0,  0, 0],
         [ 0,  0, 0,  c,  s, 0],
         [ 0,  0, 0, -s,  c, 0],
         [ 0,  0, 0,  0,  0, 1]]

    Baris pertama memetakan perpindahan global (ux, uy) ke perpindahan aksial
    lokal, baris kedua ke perpindahan transversal lokal.

    Fungsi ini berguna untuk VERIFIKASI MANUAL dan untuk unit test; solver
    OpenSeesPy menghitung transformasi ini sendiri di dalam elemen.
    """
    c, s = direction_cosines(node_i, node_j)
    return (
        (c, s, 0.0, 0.0, 0.0, 0.0),
        (-s, c, 0.0, 0.0, 0.0, 0.0),
        (0.0, 0.0, 1.0, 0.0, 0.0, 0.0),
        (0.0, 0.0, 0.0, c, s, 0.0),
        (0.0, 0.0, 0.0, -s, c, 0.0),
        (0.0, 0.0, 0.0, 0.0, 0.0, 1.0),
    )


def unit_vector(node_i: Node, node_j: Node) -> tuple[float, float]:
    """Vektor satuan dari node i ke node j."""
    length = element_length(node_i, node_j)
    return ((node_j.x - node_i.x) / length, (node_j.y - node_i.y) / length)


__all__ = [
    "DOF",
    "DOF_PER_NODE",
    "FrameElement",
    "Node",
    "direction_cosines",
    "element_angle_deg",
    "element_length",
    "transformation_matrix",
    "unit_vector",
]
