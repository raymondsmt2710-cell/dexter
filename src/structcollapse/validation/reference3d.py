"""Solver referensi independen untuk rangka 3D elastis (Fase 4A).

TUJUAN
======
Ini BUKAN mesin simulasi utama. Ini implementasi kedua yang sengaja dibuat
terpisah dari OpenSees, supaya hasil OpenSees 3D bisa dibandingkan dengan
implementasi yang tidak berbagi kode numerik.

METODE
======
Metode kekakuan langsung (direct stiffness method), dense NumPy, elemen rangka
3D Euler-Bernoulli dengan 6 derajat kebebasan per node:
``[UX, UY, UZ, RX, RY, RZ]``.

Urutan DOF lokal 12:
``[u_i, v_i, w_i, rx_i, ry_i, rz_i, u_j, v_j, w_j, rx_j, ry_j, rz_j]``.

Suku utama:
- aksial ``EA/L``,
- torsi ``GJ/L``,
- lentur terhadap z lokal ``12 EIz/L^3`` dan ``6 EIz/L^2``,
- lentur terhadap y lokal ``12 EIy/L^3`` dan ``-6 EIy/L^2``.

Referensi:
- McGuire, Gallagher & Ziemian, *Matrix Structural Analysis*, bab elemen
  rangka 3D.
- Cook, Malkus, Plesha & Witt, *Concepts and Applications of Finite Element
  Analysis*, bab elemen balok.
- Gere & Goodno, *Mechanics of Materials*, untuk hubungan lendutan-beban.

BATASAN
=======
- Elastis linier, kecil perpindahan, tanpa P-Delta.
- Tanpa deformasi geser (Euler-Bernoulli).
- Hanya beban nodal.
- Satu material dan satu penampang untuk semua elemen.
- Dense solver; hanya untuk model kecil.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from structcollapse.core.geometry3d import (
    DOF_PER_NODE_3D,
    element_length_3d,
    transformation_matrix_3d,
)
from structcollapse.model.frame3d import Frame3DModel

Vector6D = tuple[float, float, float, float, float, float]


class ReferenceSolver3DError(ValueError):
    """Dilempar bila solver referensi 3D tidak bisa menyelesaikan model."""


@dataclass(frozen=True)
class ReferenceSolution3D:
    """Hasil solver referensi 3D.

    Attributes:
        displacements: node_tag -> ``(ux, uy, uz, rx, ry, rz)``.
        reactions: node_tag -> reaksi enam komponen (hanya tumpuan).
        element_forces: element_tag -> 12 gaya ujung lokal mentah.
    """

    displacements: dict[int, Vector6D]
    reactions: dict[int, Vector6D]
    element_forces: dict[int, tuple[float, ...]]


def _local_stiffness_3d(model: Frame3DModel, length: float) -> np.ndarray:
    """Matriks kekakuan lokal 12x12 elemen rangka 3D Euler-Bernoulli.

    Args:
        model: Model yang menyediakan material dan penampang.
        length: Panjang elemen L (m).

    Returns:
        Matriks 12x12 simetris.
    """
    elastic_modulus = model.material.elastic_modulus
    shear_modulus = elastic_modulus / (2.0 * (1.0 + model.material.poisson_ratio))
    area = model.section.area
    inertia_y = model.section.inertia_y
    inertia_z = model.section.inertia_z
    torsion_constant = model.section.torsion_constant

    stiffness = np.zeros((12, 12), dtype=float)

    # Aksial: DOF u_i = 0, u_j = 6.
    ea = elastic_modulus * area / length
    stiffness[0, 0] = ea
    stiffness[0, 6] = -ea
    stiffness[6, 0] = -ea
    stiffness[6, 6] = ea

    # Torsi: DOF rx_i = 3, rx_j = 9.
    gj = shear_modulus * torsion_constant / length
    stiffness[3, 3] = gj
    stiffness[3, 9] = -gj
    stiffness[9, 3] = -gj
    stiffness[9, 9] = gj

    # Lentur terhadap z lokal: DOF (v_i, rz_i, v_j, rz_j) = (1, 5, 7, 11).
    ei_z = elastic_modulus * inertia_z
    a_z = 12.0 * ei_z / length**3
    b_z = 6.0 * ei_z / length**2
    c_z = 4.0 * ei_z / length
    d_z = 2.0 * ei_z / length
    bending_z_dofs = (1, 5, 7, 11)
    bending_z_values = (
        (a_z, b_z, -a_z, b_z),
        (b_z, c_z, -b_z, d_z),
        (-a_z, -b_z, a_z, -b_z),
        (b_z, d_z, -b_z, c_z),
    )
    for row, dof_row in enumerate(bending_z_dofs):
        for column, dof_column in enumerate(bending_z_dofs):
            stiffness[dof_row, dof_column] += bending_z_values[row][column]

    # Lentur terhadap y lokal: DOF (w_i, ry_i, w_j, ry_j) = (2, 4, 8, 10).
    # Tanda kopling berbeda dari bidang x-y karena ry = -dw/dx (aturan tangan
    # kanan). Lihat docs/PHASE4A_DESIGN.md bagian 6.
    ei_y = elastic_modulus * inertia_y
    a_y = 12.0 * ei_y / length**3
    b_y = 6.0 * ei_y / length**2
    c_y = 4.0 * ei_y / length
    d_y = 2.0 * ei_y / length
    bending_y_dofs = (2, 4, 8, 10)
    bending_y_values = (
        (a_y, -b_y, -a_y, -b_y),
        (-b_y, c_y, b_y, d_y),
        (-a_y, b_y, a_y, b_y),
        (-b_y, d_y, b_y, c_y),
    )
    for row, dof_row in enumerate(bending_y_dofs):
        for column, dof_column in enumerate(bending_y_dofs):
            stiffness[dof_row, dof_column] += bending_y_values[row][column]

    return stiffness


def _validate_loads(
    model: Frame3DModel,
    loads: dict[int, tuple[float, float, float, float, float, float]],
) -> None:
    """Pastikan vektor beban tidak kosong, node ada, dan nilainya berhingga."""
    if not loads:
        raise ValueError("Vektor beban kosong; tidak ada yang bisa dianalisis")
    for tag, values in loads.items():
        if tag not in model.node_by_tag:
            raise ValueError(f"Node {tag} pada vektor beban tidak ada di model")
        if len(tuple(values)) != DOF_PER_NODE_3D:
            raise ValueError(f"Beban node {tag} harus berisi 6 nilai (fx, fy, fz, mx, my, mz)")
        if not all(math.isfinite(value) for value in values):
            raise ValueError(f"Beban node {tag} mengandung nilai tidak berhingga")


def _vector6(values: np.ndarray, base: int) -> Vector6D:
    """Ambil enam nilai berurutan menjadi tuple bertipe."""
    return (
        float(values[base]),
        float(values[base + 1]),
        float(values[base + 2]),
        float(values[base + 3]),
        float(values[base + 4]),
        float(values[base + 5]),
    )


def solve_linear_frame_3d(
    model: Frame3DModel,
    loads: dict[int, tuple[float, float, float, float, float, float]],
) -> ReferenceSolution3D:
    """Selesaikan rangka 3D elastis dengan metode kekakuan langsung.

    Args:
        model: Model 3D (geometri, material, penampang, tumpuan).
        loads: node_tag -> ``(fx, fy, fz, mx, my, mz)`` dalam N dan N*m.

    Returns:
        ``ReferenceSolution3D`` berisi perpindahan, reaksi, dan gaya ujung
        elemen lokal.

    Raises:
        ValueError: Bila beban kosong, node tidak ada, atau nilai tidak sah.
        ReferenceSolver3DError: Bila matriks kekakuan singular (struktur tidak
            stabil atau tumpuan kurang).

    Referensi: McGuire, Gallagher & Ziemian, *Matrix Structural Analysis*.
    """
    _validate_loads(model, loads)

    node_tags = [node.tag for node in model.nodes]
    index = {tag: position for position, tag in enumerate(node_tags)}
    ndof = DOF_PER_NODE_3D * len(node_tags)

    stiffness = np.zeros((ndof, ndof), dtype=float)
    local_matrices: dict[int, tuple[np.ndarray, np.ndarray, list[int]]] = {}

    for element in model.elements:
        node_i = model.get_node(element.node_i)
        node_j = model.get_node(element.node_j)
        length = element_length_3d(node_i, node_j)
        transform = np.array(transformation_matrix_3d(node_i, node_j), dtype=float)
        local = _local_stiffness_3d(model, length)
        global_element = transform.T @ local @ transform
        dofs = [DOF_PER_NODE_3D * index[element.node_i] + dof for dof in range(DOF_PER_NODE_3D)] + [
            DOF_PER_NODE_3D * index[element.node_j] + dof for dof in range(DOF_PER_NODE_3D)
        ]
        stiffness[np.ix_(dofs, dofs)] += global_element
        local_matrices[element.tag] = (local, transform, dofs)

    force = np.zeros(ndof, dtype=float)
    for tag, values in loads.items():
        base = DOF_PER_NODE_3D * index[tag]
        for dof, value in enumerate(values):
            force[base + dof] += value

    restrained: set[int] = set()
    for tag, restraints in model.supports.items():
        base = DOF_PER_NODE_3D * index[tag]
        for dof, is_restrained in enumerate(restraints):
            if is_restrained:
                restrained.add(base + dof)

    free = [dof for dof in range(ndof) if dof not in restrained]
    if not free:
        raise ReferenceSolver3DError("Semua DOF terkekang; tidak ada yang bisa diselesaikan")

    try:
        free_displacement = np.linalg.solve(stiffness[np.ix_(free, free)], force[free])
    except np.linalg.LinAlgError as exc:
        raise ReferenceSolver3DError(
            "Matriks kekakuan singular. Periksa tumpuan: struktur mungkin "
            "bisa bergerak bebas atau tumpuan kurang."
        ) from exc

    displacement = np.zeros(ndof, dtype=float)
    displacement[free] = free_displacement
    reaction = stiffness @ displacement - force

    displacements_by_node = {
        tag: _vector6(displacement, DOF_PER_NODE_3D * position) for tag, position in index.items()
    }
    reactions_by_node = {
        tag: _vector6(reaction, DOF_PER_NODE_3D * index[tag]) for tag in model.supports
    }

    element_forces: dict[int, tuple[float, ...]] = {}
    for element in model.elements:
        local, transform, dofs = local_matrices[element.tag]
        local_displacement = transform @ displacement[dofs]
        end_forces = local @ local_displacement
        element_forces[element.tag] = tuple(float(value) for value in end_forces)

    return ReferenceSolution3D(
        displacements=displacements_by_node,
        reactions=reactions_by_node,
        element_forces=element_forces,
    )


__all__ = [
    "ReferenceSolution3D",
    "ReferenceSolver3DError",
    "solve_linear_frame_3d",
]
