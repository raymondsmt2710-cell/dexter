"""Geometri dan transformasi elemen rangka 3D.

Konvensi global (lihat ``docs/PHASE4A_DESIGN.md`` bagian 4):

- ``X`` dan ``Z`` horizontal, ``Y`` vertikal ke atas.
- Sistem tangan kanan: ``X x Y = Z``.
- Urutan DOF per node: ``[UX, UY, UZ, RX, RY, RZ]``.

Sumbu lokal elemen i -> j:

- ``x_local`` = vektor satuan i -> j.
- ``y_local = normalize(ref x x_local)``.
- ``z_local = x_local x y_local``.

Referensi teori:

- McGuire, Gallagher & Ziemian, *Matrix Structural Analysis*, bab elemen
  rangka 3D.
- Cook, Malkus, Plesha & Witt, *Concepts and Applications of Finite Element
  Analysis*, bab elemen balok.

PERLU VERIFIKASI: konvensi ``vecxz`` OpenSees untuk elemen 3D harus dicek
dengan probe elemen tunggal sebelum dipakai di solver utama.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import IntEnum

Vector3 = tuple[float, float, float]

DOF_PER_NODE_3D = 6

# Ambang paralelisme: cos(angle) di atas nilai ini dianggap sejajar.
# Nilai ini pilihan numerik, bukan parameter engineering.
_PARALLEL_TOLERANCE = 0.999


class DOF3D(IntEnum):
    """Indeks derajat kebebasan 3D dalam urutan global per node."""

    UX = 0
    UY = 1
    UZ = 2
    RX = 3
    RY = 4
    RZ = 5


@dataclass(frozen=True, slots=True)
class Node3D:
    """Titik nodal 3D dalam satuan meter."""

    tag: int
    x: float
    y: float
    z: float

    def __post_init__(self) -> None:
        if self.tag <= 0:
            raise ValueError("Tag node 3D harus bilangan bulat positif.")

    def as_tuple(self) -> Vector3:
        """Kembalikan koordinat ``(x, y, z)``."""

        return (self.x, self.y, self.z)


def _difference(a: Vector3, b: Vector3) -> Vector3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _dot(a: Vector3, b: Vector3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a: Vector3, b: Vector3) -> Vector3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _normalize(vector: Vector3, *, name: str) -> Vector3:
    length = math.sqrt(_dot(vector, vector))
    if length <= 1e-12:
        raise ValueError(f"Vektor {name} memiliki panjang nol; arah tidak dapat ditentukan.")
    return (vector[0] / length, vector[1] / length, vector[2] / length)


def element_length_3d(node_i: Node3D, node_j: Node3D) -> float:
    """Panjang elemen 3D antara dua node, dalam meter."""

    return math.dist(node_i.as_tuple(), node_j.as_tuple())


def unit_vector_3d(node_i: Node3D, node_j: Node3D) -> Vector3:
    """Vektor satuan dari ``node_i`` ke ``node_j`` (sumbu lokal x)."""

    delta = _difference(node_j.as_tuple(), node_i.as_tuple())
    return _normalize(delta, name="elemen")


def local_axes(
    node_i: Node3D,
    node_j: Node3D,
    reference_vector: Vector3 = (0.0, 0.0, 1.0),
) -> tuple[Vector3, Vector3, Vector3]:
    """Hitung sumbu lokal ``(x, y, z)`` elemen 3D.

    ``reference_vector`` adalah vektor bantu untuk mendefinisikan bidang
    lentur. Bila hampir sejajar ``x_local``, dipilih kandidat lain agar tidak
    dihasilkan NaN atau sumbu tidak ortogonal.

    Raises:
        ValueError: bila vektor referensi nol atau node berimpit.
    """

    x_axis = unit_vector_3d(node_i, node_j)
    reference = _normalize(reference_vector, name="referensi")

    if abs(_dot(x_axis, reference)) > _PARALLEL_TOLERANCE:
        for candidate in ((-1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)):
            if abs(_dot(x_axis, candidate)) <= _PARALLEL_TOLERANCE:
                reference = candidate
                break
        else:  # pragma: no cover - tidak mungkin untuk vektor satuan
            raise ValueError("Tidak ada vektor referensi yang tegak lurus terhadap elemen.")

    y_axis = _normalize(_cross(reference, x_axis), name="sumbu lokal y")
    z_axis = _cross(x_axis, y_axis)
    return x_axis, y_axis, z_axis


def transformation_matrix_3d(
    node_i: Node3D,
    node_j: Node3D,
    reference_vector: Vector3 = (0.0, 0.0, 1.0),
) -> tuple[tuple[float, ...], ...]:
    """Matriks transformasi 12x12 dari lokal ke global.

    Matriks adalah blok diagonal berisi empat matriks rotasi 3x3. Baris tiap
    blok adalah ``x_local``, ``y_local``, dan ``z_local``. Transformasi
    kekakuan: ``K_global = T^T K_local T``.

    Referensi: McGuire, Gallagher & Ziemian, *Matrix Structural Analysis*.
    """

    x_axis, y_axis, z_axis = local_axes(node_i, node_j, reference_vector)
    matrix = [[0.0] * 12 for _ in range(12)]
    for block in range(4):
        offset = 3 * block
        for row, axis in enumerate((x_axis, y_axis, z_axis)):
            matrix[offset + row][offset : offset + 3] = axis
    return tuple(tuple(row) for row in matrix)
