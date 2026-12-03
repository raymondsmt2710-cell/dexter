"""Hasil netral analisis rangka 3D.

`Frame3DResult` menyimpan perpindahan dan reaksi enam komponen per node serta
gaya ujung lokal dua belas komponen per elemen. Tipe ini tidak bergantung pada
OpenSees, sehingga solver OpenSees dan solver referensi dapat memakai bentuk
hasil yang sama.
"""

from __future__ import annotations

from dataclasses import dataclass, field

Vector6D = tuple[float, float, float, float, float, float]


@dataclass
class Frame3DResult:
    """Hasil analisis elastis rangka 3D.

    Attributes:
        displacements_by_node: node_tag -> ``(ux, uy, uz, rx, ry, rz)``.
        reactions_by_node: node_tag -> reaksi enam komponen (hanya tumpuan).
        element_end_forces: element_tag -> 12 gaya ujung lokal, urutan
            ``[N_i, Vy_i, Vz_i, T_i, My_i, Mz_i, N_j, ...]``.
        notes: Catatan tambahan, misalnya hasil gabungan gravitasi + lateral.
        status: ``"ok"`` bila analisis selesai.
    """

    displacements_by_node: dict[int, Vector6D]
    reactions_by_node: dict[int, Vector6D]
    element_end_forces: dict[int, tuple[float, ...]]
    notes: list[str] = field(default_factory=list)
    status: str = "ok"

    def _component(self, node_tag: int, index: int) -> float:
        try:
            return self.displacements_by_node[node_tag][index]
        except KeyError as exc:
            raise KeyError(f"Node {node_tag} tidak ada pada hasil 3D") from exc

    def ux(self, node_tag: int) -> float:
        """Perpindahan global X node (m)."""
        return self._component(node_tag, 0)

    def uy(self, node_tag: int) -> float:
        """Perpindahan global Y node (m)."""
        return self._component(node_tag, 1)

    def uz(self, node_tag: int) -> float:
        """Perpindahan global Z node (m)."""
        return self._component(node_tag, 2)

    def rx(self, node_tag: int) -> float:
        """Rotasi global X node (rad)."""
        return self._component(node_tag, 3)

    def ry(self, node_tag: int) -> float:
        """Rotasi global Y node (rad)."""
        return self._component(node_tag, 4)

    def rz(self, node_tag: int) -> float:
        """Rotasi global Z node (rad)."""
        return self._component(node_tag, 5)


__all__ = ["Frame3DResult", "Vector6D"]
