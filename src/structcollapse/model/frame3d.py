"""Model data bangunan rangka 3D.

`Frame3DModel` adalah sumber kebenaran tunggal untuk node, elemen, material,
penampang, dan tumpuan rangka 3D. Modul ini sengaja terpisah dari model 2D
agar jalur 2D yang sudah divalidasi tidak berubah (lihat ADR-0012).

Konvensi (``docs/PHASE4A_DESIGN.md`` bagian 4 dan 7.1):

- ``Y`` vertikal ke atas.
- Enam DOF per node: ``(UX, UY, UZ, RX, RY, RZ)``.
- Tumpuan dinyatakan eksplisit sebagai enam boolean per node.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from structcollapse.core.geometry import FrameElement
from structcollapse.core.geometry3d import (
    DOF_PER_NODE_3D,
    Node3D,
    element_length_3d,
)
from structcollapse.core.material import ElasticMaterial, RectangularSection


class Model3DValidationError(ValueError):
    """Dilempar ketika model 3D tidak konsisten atau tidak stabil secara global."""


# Toleransi numerik untuk membandingkan koordinat (meter).
_COORD_TOL: float = 1.0e-9


@dataclass
class Frame3DModel:
    """Bangunan rangka 3D beserta material, penampang, dan tumpuannya.

    Attributes:
        nodes: Daftar node 3D; tag harus unik dan positif.
        elements: Daftar elemen; tag harus unik dan positif.
        material: Satu material elastis isotropik untuk seluruh elemen.
        section: Satu penampang persegi panjang untuk seluruh elemen.
        supports: Pemetaan tag node -> enam boolean
            ``(UX, UY, UZ, RX, RY, RZ)``.
        name: Nama bangunan untuk laporan.
        story_height: Tinggi tipikal antar lantai (m).
    """

    nodes: Sequence[Node3D]
    elements: Sequence[FrameElement]
    material: ElasticMaterial
    section: RectangularSection
    supports: Mapping[int, tuple[bool, bool, bool, bool, bool, bool]]
    name: str = "Bangunan Rangka 3D"
    story_height: float = 3.5

    # Cache internal, dihitung sekali saat validasi.
    _node_by_tag: dict[int, Node3D] = field(default_factory=dict, init=False, repr=False)
    _element_by_tag: dict[int, FrameElement] = field(default_factory=dict, init=False, repr=False)

    # ------------------------------------------------------------------ #
    # Validasi dan indeks
    # ------------------------------------------------------------------ #
    def __post_init__(self) -> None:
        # Bekukan daftar menjadi tuple agar model tidak berubah diam-diam
        # setelah indeks internal dibangun.
        object.__setattr__(self, "nodes", tuple(self.nodes))
        object.__setattr__(self, "elements", tuple(self.elements))
        self._build_indexes()
        self.validate()

    def _build_indexes(self) -> None:
        self._node_by_tag = {}
        for node in self.nodes:
            if node.tag in self._node_by_tag:
                raise Model3DValidationError(f"Tag node duplikat: {node.tag}")
            self._node_by_tag[node.tag] = node

        self._element_by_tag = {}
        for elem in self.elements:
            if elem.tag in self._element_by_tag:
                raise Model3DValidationError(f"Tag elemen duplikat: {elem.tag}")
            self._element_by_tag[elem.tag] = elem

    def validate(self) -> None:
        """Periksa kelayakan model 3D sebelum dikirim ke solver.

        Yang diperiksa (``docs/PHASE4A_DESIGN.md`` bagian 7.1):

        1. Ada minimal satu node dan satu elemen.
        2. Semua node yang dirujuk elemen benar-benar ada.
        3. Tiada dua node pada koordinat ``(x, y, z)`` yang sama.
        4. Tiada node yatim.
        5. Ada tumpuan, setiap tumpuan berisi 6 boolean, dan minimal satu
           tumpuan menahan ``UX``, satu ``UY``, satu ``UZ``.

        Pemeriksaan stabilitas torsi yang lebih rumit diserahkan ke solver
        (matriks singular) dengan pesan error yang jelas.

        Raises:
            Model3DValidationError: Jika salah satu syarat di atas dilanggar.
        """
        if not self.nodes:
            raise Model3DValidationError("Model harus memiliki minimal satu node")
        if not self.elements:
            raise Model3DValidationError("Model harus memiliki minimal satu elemen")
        self._validate_connectivity()
        self._validate_supports()

    def _validate_connectivity(self) -> None:
        """Periksa referensi node, koordinat duplikat, dan node yatim."""
        for elem in self.elements:
            for tag in (elem.node_i, elem.node_j):
                if tag not in self._node_by_tag:
                    raise Model3DValidationError(
                        f"Elemen {elem.tag} merujuk node {tag} yang tidak ada"
                    )

        # Deteksi koordinat duplikat dengan toleransi eksplisit. Pembulatan
        # bisa salah di dekat batas; model 3D berukuran kecil, jadi
        # pemeriksaan berpasangan masih murah dan jelas.
        seen: list[Node3D] = []
        for node in self.nodes:
            for other in seen:
                if (
                    abs(node.x - other.x) <= _COORD_TOL
                    and abs(node.y - other.y) <= _COORD_TOL
                    and abs(node.z - other.z) <= _COORD_TOL
                ):
                    raise Model3DValidationError(
                        f"Node {node.tag} dan node {other.tag} berada di koordinat "
                        f"yang sama ({node.x}, {node.y}, {node.z})"
                    )
            seen.append(node)

        # Deteksi node yatim.
        connected: set[int] = set()
        for elem in self.elements:
            connected.add(elem.node_i)
            connected.add(elem.node_j)
        orphans = [n.tag for n in self.nodes if n.tag not in connected]
        if orphans:
            raise Model3DValidationError(f"Node tidak terhubung elemen apa pun: {orphans}")

    def _validate_supports(self) -> None:
        """Periksa jumlah boolean tumpuan dan pengekangan translasi global."""
        if not self.supports:
            raise Model3DValidationError("Model harus memiliki minimal satu tumpuan")
        for tag, restraints in self.supports.items():
            if tag not in self._node_by_tag:
                raise Model3DValidationError(f"Tumpuan merujuk node {tag} yang tidak ada")
            if len(tuple(restraints)) != DOF_PER_NODE_3D:
                raise Model3DValidationError(
                    f"Tumpuan node {tag} harus berisi 6 nilai boolean (UX, UY, UZ, RX, RY, RZ)"
                )
            if not all(isinstance(value, bool) for value in restraints):
                raise Model3DValidationError(
                    f"Tumpuan node {tag} harus berisi nilai boolean, bukan angka lain"
                )
            if not any(restraints):
                raise Model3DValidationError(f"Tumpuan node {tag} tidak menahan DOF apa pun")

        # Cek global: minimal satu tumpuan menahan tiap translasi.
        if not any(r[0] for r in self.supports.values()):
            raise Model3DValidationError(
                "Tidak ada tumpuan yang menahan arah horizontal X (UX); "
                "struktur akan bergoyang bebas."
            )
        if not any(r[1] for r in self.supports.values()):
            raise Model3DValidationError("Tidak ada tumpuan yang menahan arah vertikal Y (UY).")
        if not any(r[2] for r in self.supports.values()):
            raise Model3DValidationError(
                "Tidak ada tumpuan yang menahan arah horizontal Z (UZ); "
                "struktur akan bergoyang bebas."
            )

    # ------------------------------------------------------------------ #
    # Akses data
    # ------------------------------------------------------------------ #
    @property
    def node_by_tag(self) -> Mapping[int, Node3D]:
        """Pemetaan tag node -> Node3D (read-only view)."""
        return self._node_by_tag

    @property
    def element_by_tag(self) -> Mapping[int, FrameElement]:
        """Pemetaan tag elemen -> FrameElement (read-only view)."""
        return self._element_by_tag

    def get_node(self, tag: int) -> Node3D:
        """Ambil node berdasarkan tag."""
        try:
            return self._node_by_tag[tag]
        except KeyError as exc:
            raise Model3DValidationError(f"Node {tag} tidak ditemukan") from exc

    def get_element(self, tag: int) -> FrameElement:
        """Ambil elemen berdasarkan tag."""
        try:
            return self._element_by_tag[tag]
        except KeyError as exc:
            raise Model3DValidationError(f"Elemen {tag} tidak ditemukan") from exc

    @property
    def sections(self) -> dict[int, RectangularSection]:
        """Penampang per elemen (seragam pada Fase 4A)."""
        return {e.tag: self.section for e in self.elements}

    # ------------------------------------------------------------------ #
    # Query geometri
    # ------------------------------------------------------------------ #
    @property
    def stories(self) -> list[float]:
        """Daftar elevasi lantai unik (Y > 0), terurut naik, dalam meter."""
        return sorted({round(n.y, 6) for n in self.nodes if n.y > _COORD_TOL})

    @property
    def base_level(self) -> float:
        """Elevasi dasar (minimum Y)."""
        return min(n.y for n in self.nodes)

    @property
    def base_nodes(self) -> list[int]:
        """Tag node yang berada pada elevasi dasar."""
        base = self.base_level
        return [n.tag for n in self.nodes if abs(n.y - base) <= _COORD_TOL]

    @property
    def top_level(self) -> float:
        """Elevasi tertinggi."""
        return max(n.y for n in self.nodes)

    def nodes_at_level(self, y: float, tol: float = 1.0e-6) -> list[int]:
        """Tag node yang berada pada elevasi tertentu (dengan toleransi)."""
        return [n.tag for n in self.nodes if abs(n.y - y) <= tol]

    def element_length(self, tag: int) -> float:
        """Panjang elemen tertentu (m)."""
        elem = self.get_element(tag)
        return element_length_3d(self.get_node(elem.node_i), self.get_node(elem.node_j))

    def column_tags(self) -> list[int]:
        """Tag semua elemen bertipe kolom."""
        return [e.tag for e in self.elements if e.element_type == "column"]

    def beam_tags(self) -> list[int]:
        """Tag semua elemen bertipe balok."""
        return [e.tag for e in self.elements if e.element_type == "beam"]

    def story_height_at(self, story_index: int) -> float:
        """Tinggi lantai ke-``story_index`` (0 = lantai 1) dalam meter.

        Dihitung dari selisih elevasi node berturut-turut agar bangunan
        dengan lantai dasar tinggi tetap akurat.
        """
        levels = self.stories
        base = self.base_level
        all_levels = [base] + [lv for lv in levels if lv > base]
        if story_index < 0 or story_index >= len(all_levels) - 1:
            raise IndexError(
                f"story_index {story_index} di luar jangkauan "
                f"(bangunan punya {len(all_levels) - 1} lantai)"
            )
        return all_levels[story_index + 1] - all_levels[story_index]

    def summary(self) -> dict[str, object]:
        """Ringkasan model untuk dicetak/ditampilkan di UI."""
        return {
            "name": self.name,
            "jumlah_node": len(self.nodes),
            "jumlah_elemen": len(self.elements),
            "jumlah_kolom": len(self.column_tags()),
            "jumlah_balok": len(self.beam_tags()),
            "jumlah_lantai": len([lv for lv in self.stories if lv > self.base_level]),
            "tinggi_total_m": round(self.top_level - self.base_level, 3),
            "jumlah_tumpuan": len(self.supports),
        }
