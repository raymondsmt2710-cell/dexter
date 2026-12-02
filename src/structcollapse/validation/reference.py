"""Solver referensi independen untuk rangka 2D elastis (Fase 3).

TUJUAN
======
Ini BUKAN mesin simulasi utama. Ini implementasi kedua yang sengaja dibuat
terpisah dari OpenSees, supaya hasil OpenSees bisa dibandingkan dengan
implementasi yang tidak berbagi kode numerik. Bila dua implementasi
independen memberi jawaban sama, kemungkinan besar implementasinya benar
(walaupun teori/modelnya tetap bisa salah).

METODE
======
Metode kekakuan langsung (direct stiffness method) untuk elemen rangka 2D
Euler-Bernoulli, 3 derajat kebebasan per node: [UX, UY, RZ].

Matriks kekakuan lokal elemen (6x6), urutan DOF
[u_i, v_i, theta_i, u_j, v_j, theta_j]:

    [  EA/L      0          0      -EA/L      0          0    ]
    [   0     12EI/L^3   6EI/L^2     0     -12EI/L^3   6EI/L^2 ]
    [   0      6EI/L^2    4EI/L      0      -6EI/L^2    2EI/L  ]
    [ -EA/L     0          0       EA/L       0          0    ]
    [   0    -12EI/L^3  -6EI/L^2     0      12EI/L^3  -6EI/L^2 ]
    [   0      6EI/L^2    2EI/L      0      -6EI/L^2    4EI/L  ]

Referensi:
  - McGuire, Gallagher & Ziemian, *Matrix Structural Analysis* (2nd ed.),
    Wiley, bab 4 (matriks kekakuan elemen rangka bidang).
  - Cook, Malkus, Plesha & Witt, *Concepts and Applications of Finite
    Element Analysis*, Wiley, bab elemen balok.
  - Gere & Goodno, *Mechanics of Materials*, untuk rumus defleksi balok.

BATASAN
=======
  - Elastis linier, kecil perpindahan, tanpa P-Delta.
  - Tanpa deformasi geser (Euler-Bernoulli).
  - Hanya beban nodal (bukan beban terbagi).
  - Satu material dan satu penampang untuk semua elemen (sama seperti model).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from structcollapse.core.geometry import (
    DOF_PER_NODE,
    element_length,
    transformation_matrix,
)
from structcollapse.model.frame2d import Frame2DModel


class ReferenceSolverError(ValueError):
    """Dilempar bila solver referensi tidak bisa menyelesaikan model."""


@dataclass(frozen=True)
class ReferenceSolution:
    """Hasil solver referensi, dengan konvensi yang sama seperti AnalysisResult.

    Attributes:
        displacements: node_tag -> (ux, uy, rz) dalam m dan rad.
        reactions: node_tag -> (rx, ry, mz) dalam N dan N*m (hanya tumpuan).
        element_forces: element_tag -> (N, V, M_i, M_j).
            N positif = TARIK (sama seperti AnalysisResult).
            V adalah gaya geser lokal di ujung i menurut konvensi elemen;
            tidak dipakai untuk perbandingan karena OpenSees basicForce
            tidak menyediakannya.
            M_i dan M_j adalah momen ujung lokal (N*m).
    """

    displacements: dict[int, tuple[float, float, float]]
    reactions: dict[int, tuple[float, float, float]]
    element_forces: dict[int, tuple[float, float, float, float]]


def _local_stiffness(
    elastic_modulus: float,
    area: float,
    inertia: float,
    length: float,
) -> np.ndarray:
    """Matriks kekakuan lokal 6x6 elemen rangka Euler-Bernoulli.

    Args:
        elastic_modulus: E (Pa).
        area: Luas penampang A (m^2).
        inertia: Momen inersia I (m^4).
        length: Panjang elemen L (m).

    Returns:
        Matriks 6x6 (N/m, N, N*m sesuai satuan).
    """
    ea = elastic_modulus * area / length
    ei = elastic_modulus * inertia
    return np.array(
        [
            [ea, 0.0, 0.0, -ea, 0.0, 0.0],
            [
                0.0,
                12.0 * ei / length**3,
                6.0 * ei / length**2,
                0.0,
                -12.0 * ei / length**3,
                6.0 * ei / length**2,
            ],
            [
                0.0,
                6.0 * ei / length**2,
                4.0 * ei / length,
                0.0,
                -6.0 * ei / length**2,
                2.0 * ei / length,
            ],
            [-ea, 0.0, 0.0, ea, 0.0, 0.0],
            [
                0.0,
                -12.0 * ei / length**3,
                -6.0 * ei / length**2,
                0.0,
                12.0 * ei / length**3,
                -6.0 * ei / length**2,
            ],
            [
                0.0,
                6.0 * ei / length**2,
                2.0 * ei / length,
                0.0,
                -6.0 * ei / length**2,
                4.0 * ei / length,
            ],
        ],
        dtype=float,
    )


def _validate_loads(
    model: Frame2DModel,
    loads: dict[int, tuple[float, float, float]],
) -> None:
    """Pastikan vektor beban tidak kosong, node ada, dan nilainya berhingga."""
    if not loads:
        raise ValueError("Vektor beban kosong; tidak ada yang bisa dianalisis")
    for tag, values in loads.items():
        if tag not in model.node_by_tag:
            raise ValueError(f"Node {tag} pada vektor beban tidak ada di model")
        if len(tuple(values)) != DOF_PER_NODE:
            raise ValueError(f"Beban node {tag} harus berisi 3 nilai (fx, fy, mz)")
        if not all(math.isfinite(value) for value in values):
            raise ValueError(f"Beban node {tag} mengandung nilai tidak berhingga")


def solve_linear_frame(
    model: Frame2DModel,
    loads: dict[int, tuple[float, float, float]],
) -> ReferenceSolution:
    """Selesaikan rangka 2D elastis dengan metode kekakuan langsung.

    Args:
        model: Model bangunan (geometri, material, penampang, tumpuan).
        loads: node_tag -> (fx, fy, mz) dalam N dan N*m.

    Returns:
        ReferenceSolution berisi perpindahan, reaksi, dan gaya dalam.

    Raises:
        ValueError: Bila beban kosong, node tidak ada, atau nilai tidak sah.
        ReferenceSolverError: Bila matriks kekakuan singular (struktur tidak
            stabil atau tumpuan kurang).

    Referensi: McGuire, Gallagher & Ziemian, *Matrix Structural Analysis*.
    """
    _validate_loads(model, loads)

    node_tags = [node.tag for node in model.nodes]
    index = {tag: position for position, tag in enumerate(node_tags)}
    ndof = DOF_PER_NODE * len(node_tags)

    stiffness = np.zeros((ndof, ndof), dtype=float)
    local_matrices: dict[int, tuple[np.ndarray, np.ndarray, list[int]]] = {}

    for element in model.elements:
        node_i = model.get_node(element.node_i)
        node_j = model.get_node(element.node_j)
        length = element_length(node_i, node_j)
        transform = np.array(transformation_matrix(node_i, node_j), dtype=float)
        local = _local_stiffness(
            model.material.elastic_modulus,
            model.section.area,
            model.section.inertia,
            length,
        )
        global_element = transform.T @ local @ transform
        dofs = [DOF_PER_NODE * index[element.node_i] + dof for dof in range(DOF_PER_NODE)] + [
            DOF_PER_NODE * index[element.node_j] + dof for dof in range(DOF_PER_NODE)
        ]
        stiffness[np.ix_(dofs, dofs)] += global_element
        local_matrices[element.tag] = (local, transform, dofs)

    force = np.zeros(ndof, dtype=float)
    for tag, (fx, fy, mz) in loads.items():
        base = DOF_PER_NODE * index[tag]
        force[base] += fx
        force[base + 1] += fy
        force[base + 2] += mz

    restrained: set[int] = set()
    for tag, restraints in model.supports.items():
        base = DOF_PER_NODE * index[tag]
        for dof, is_restrained in enumerate(restraints):
            if is_restrained:
                restrained.add(base + dof)

    free = [dof for dof in range(ndof) if dof not in restrained]
    if not free:
        raise ReferenceSolverError("Semua DOF terkekang; tidak ada yang bisa diselesaikan")

    try:
        free_displacement = np.linalg.solve(stiffness[np.ix_(free, free)], force[free])
    except np.linalg.LinAlgError as exc:
        raise ReferenceSolverError(
            "Matriks kekakuan singular. Periksa tumpuan: struktur mungkin "
            "bisa bergerak bebas atau tumpuan kurang."
        ) from exc

    displacement = np.zeros(ndof, dtype=float)
    displacement[free] = free_displacement
    reaction = stiffness @ displacement - force

    displacements_by_node = {
        tag: (
            float(displacement[DOF_PER_NODE * position]),
            float(displacement[DOF_PER_NODE * position + 1]),
            float(displacement[DOF_PER_NODE * position + 2]),
        )
        for tag, position in index.items()
    }
    reactions_by_node = {
        tag: (
            float(reaction[DOF_PER_NODE * index[tag]]),
            float(reaction[DOF_PER_NODE * index[tag] + 1]),
            float(reaction[DOF_PER_NODE * index[tag] + 2]),
        )
        for tag in model.supports
    }

    element_forces: dict[int, tuple[float, float, float, float]] = {}
    for element in model.elements:
        local, transform, dofs = local_matrices[element.tag]
        local_displacement = transform @ displacement[dofs]
        end_forces = local @ local_displacement
        # end_forces = gaya nodal yang bekerja PADA elemen. Gaya aksial
        # internal positif tarik adalah kebalikannya (aksi-reaksi).
        element_forces[element.tag] = (
            float(-end_forces[0]),
            float(end_forces[1]),
            float(end_forces[2]),
            float(end_forces[5]),
        )

    return ReferenceSolution(
        displacements=displacements_by_node,
        reactions=reactions_by_node,
        element_forces=element_forces,
    )


__all__ = [
    "ReferenceSolution",
    "ReferenceSolverError",
    "solve_linear_frame",
]
