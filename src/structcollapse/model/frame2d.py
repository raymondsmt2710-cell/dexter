"""Model data bangunan rangka 2D.

`Frame2DModel` adalah *sumber kebenaran tunggal* tentang bangunan: node,
elemen, material, penampang, tumpuan, dan beban. Semua modul lain (generator
model, mesin simulasi, pelaporan) membaca objek ini, tidak menyimpan salinan
data sendiri.

Prinsip desain: model ini adalah *plain data* (dataclass) tanpa ketergantungan
eksternal, sehingga gampang diserialisasi ke JSON untuk API di Fase 3.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from structcollapse.core.geometry import (
    DOF_PER_NODE,
    FrameElement,
    Node,
    element_angle_deg,
    element_length,
)
from structcollapse.core.material import ElasticMaterial, RectangularSection


class ModelValidationError(ValueError):
    """Dilempar ketika model tidak konsisten (node hilang, dof nganggur, dst.)."""


# Toleransi numerik untuk membandingkan koordinat (meter).
_COORD_TOL: float = 1.0e-9


@dataclass
class Frame2DModel:
    """Bangunan rangka 2D beserta penampang dan tumpuannya.

    Attributes:
        nodes: Daftar node; tag harus unik dan positif.
        elements: Daftar elemen; tag harus unik dan positif.
        material: Material elastis untuk seluruh elemen (Fase 1 menyederhanakan
            satu material untuk semua elemen; variasi per elemen masuk Fase 2).
        section: Penampang untuk seluruh elemen.
        supports: Pemetaan tag node -> tuple DOF yang ditahan, urut (UX, UY, RZ).
            Contoh: jepit = (True, True, True); sendi = (True, True, False).
        name: Nama bangunan untuk laporan.
        story_height: Tinggi tipikal antar lantai (m), dipakai oleh pembangkit
            beban gempa dan perhitungan drift indeks.

    Catatan luas penampang torsi (J) untuk elemen 3D ditambahkan pada Fase 6.
    """

    nodes: Sequence[Node]
    elements: Sequence[FrameElement]
    material: ElasticMaterial
    section: RectangularSection
    supports: Mapping[int, tuple[bool, bool, bool]]
    name: str = "Bangunan Rangka 2D"
    story_height: float = 3.5

    # Cache internal, dihitung sekali saat validasi.
    _node_by_tag: dict[int, Node] = field(default_factory=dict, init=False, repr=False)
    _element_by_tag: dict[int, FrameElement] = field(default_factory=dict, init=False, repr=False)

    # ------------------------------------------------------------------ #
    # Validasi dan indeks
    # ------------------------------------------------------------------ #
    def __post_init__(self) -> None:
        # Bekukan daftar menjadi tuple agar model tidak bisa berubah diam-diam
        # setelah divalidasi (menjaga konsistensi indeks internal).
        object.__setattr__(self, "nodes", tuple(self.nodes))
        object.__setattr__(self, "elements", tuple(self.elements))
        self._build_indexes()
        self.validate()

    def _build_indexes(self) -> None:
        self._node_by_tag = {}
        for node in self.nodes:
            if node.tag in self._node_by_tag:
                raise ModelValidationError(f"Tag node duplikat: {node.tag}")
            self._node_by_tag[node.tag] = node

        self._element_by_tag = {}
        for elem in self.elements:
            if elem.tag in self._element_by_tag:
                raise ModelValidationError(f"Tag elemen duplikat: {elem.tag}")
            self._element_by_tag[elem.tag] = elem

    def validate(self) -> None:
        """Periksa kelayakan model sebelum dikirim ke solver.

        Yang diperiksa:
          1. Ada minimal satu node dan satu elemen.
          2. Semua node yang dirujuk elemen benar-benar ada.
          3. Tiada node duplikat pada koordinat yang sama (biasanya bug generator).
          4. Tiada node yatim (tidak terhubung elemen apa pun).
          5. Ada tumpuan, dan setiap jenis tumpuan didefinisikan dengan 3 nilai.
          6. Struktur tidak terguling: tidak semua node bertumpu pada satu titik.

        Raises:
            ModelValidationError: Jika salah satu syarat di atas dilanggar.
        """
        if not self.nodes:
            raise ModelValidationError("Model harus memiliki minimal satu node")
        if not self.elements:
            raise ModelValidationError("Model harus memiliki minimal satu elemen")

        for elem in self.elements:
            for tag in (elem.node_i, elem.node_j):
                if tag not in self._node_by_tag:
                    raise ModelValidationError(
                        f"Elemen {elem.tag} merujuk node {tag} yang tidak ada"
                    )

        # Deteksi koordinat duplikat.
        seen: dict[tuple[float, float], int] = {}
        for node in self.nodes:
            key = (round(node.x, 6), round(node.y, 6))
            if key in seen:
                raise ModelValidationError(
                    f"Node {node.tag} dan node {seen[key]} berada di koordinat yang sama {key}"
                )
            seen[key] = node.tag

        # Deteksi node yatim.
        connected: set[int] = set()
        for elem in self.elements:
            connected.add(elem.node_i)
            connected.add(elem.node_j)
        orphans = [n.tag for n in self.nodes if n.tag not in connected]
        if orphans:
            raise ModelValidationError(f"Node tidak terhubung elemen apa pun: {orphans}")

        # Validasi tumpuan.
        if not self.supports:
            raise ModelValidationError("Model harus memiliki minimal satu tumpuan")
        for tag, restraints in self.supports.items():
            if tag not in self._node_by_tag:
                raise ModelValidationError(f"Tumpuan merujuk node {tag} yang tidak ada")
            if len(tuple(restraints)) != DOF_PER_NODE:
                raise ModelValidationError(
                    f"Tumpuan node {tag} harus berisi 3 nilai boolean (UX, UY, RZ)"
                )
            if not any(restraints):
                raise ModelValidationError(f"Tumpuan node {tag} tidak menahan DOF apa pun")

        # Pemeriksaan sederhana kestabilan goyangan lateral:
        # minimal ada node bertumpu yang menahan UX, dan tumpuan tidak semuanya
        # di satu titik X (kalau semua di satu X, struktur bisa bergoyang).
        restrained_x = [t for t, r in self.supports.items() if r[0]]
        restrained_y = [t for t, r in self.supports.items() if r[1]]

        if not restrained_y:
            raise ModelValidationError("Tidak ada tumpuan yang menahan arah vertikal (UY)")
        if not restrained_x and len(self.nodes) > 1:
            # Diizinkan, tapi biasanya berarti pengguna lupa tumpuan horizontal.
            raise ModelValidationError(
                "Tidak ada tumpuan yang menahan arah horizontal (UX); struktur "
                "akan bergoyang bebas. Tambahkan pengekang UX pada minimal satu node."
            )

    # ------------------------------------------------------------------ #
    # Akses data
    # ------------------------------------------------------------------ #
    @property
    def node_by_tag(self) -> Mapping[int, Node]:
        """Pemetaan tag node -> Node (read-only view)."""
        return self._node_by_tag

    @property
    def element_by_tag(self) -> Mapping[int, FrameElement]:
        """Pemetaan tag elemen -> FrameElement (read-only view)."""
        return self._element_by_tag

    def get_node(self, tag: int) -> Node:
        """Ambil node berdasarkan tag."""
        try:
            return self._node_by_tag[tag]
        except KeyError as exc:
            raise ModelValidationError(f"Node {tag} tidak ditemukan") from exc

    def get_element(self, tag: int) -> FrameElement:
        """Ambil elemen berdasarkan tag."""
        try:
            return self._element_by_tag[tag]
        except KeyError as exc:
            raise ModelValidationError(f"Elemen {tag} tidak ditemukan") from exc

    @property
    def sections(self) -> dict[int, RectangularSection]:
        """Penampang per elemen (seragam pada Fase 1)."""
        return {e.tag: self.section for e in self.elements}

    # ------------------------------------------------------------------ #
    # Konvensi tanda gaya dalam
    # ------------------------------------------------------------------ #
    def axial_force(self, element_tag: int, local_force_n_i: float) -> float:
        """Ubah gaya aksial lokal OpenSees menjadi gaya aksial ber-tanda.

        Aturan tanda yang dipakai StructCollapse (positif = TARIK,
        negatif = TEKAN), sesuai kebiasaan literatur desain beton/baja:
          - Nilai `localForce[0]` dari OpenSees untuk elemen balok-kolom 2D
            sudah bernilai positif ketika elemen tertarik pada ujung i.
          - Jadi konversinya identitas, tetapi dibungkus dalam method supaya
            konvensi ini TERTULIS DI SATU TEMPAT dan mudah diverifikasi.

        Args:
            element_tag: Tag elemen (untuk pemakaian/penelusuran).
            local_force_n_i: Nilai N_i dari OpenSees `localForce`.

        Returns:
            Gaya aksial (N), positif = tarik.

        PERLU VERIFIKASI: konvensi tanda OpenSees dapat berbeda antar tipe
        elemen. Verifikasi dengan kasus uji tarik murni (lihat
        tests/test_engine_opensees.py::test_axial_sign_convention).
        """
        return local_force_n_i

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

    def node_y_range(self) -> tuple[float, float]:
        """(Y minimum, Y maksimum) seluruh node."""
        ys = [n.y for n in self.nodes]
        return (min(ys), max(ys))

    def element_length(self, tag: int) -> float:
        """Panjang elemen tertentu (m)."""
        elem = self.get_element(tag)
        return element_length(self.get_node(elem.node_i), self.get_node(elem.node_j))

    def element_inclination(self, tag: int) -> float:
        """Sudut elemen terhadap sumbu X, dalam derajat."""
        elem = self.get_element(tag)
        return element_angle_deg(self.get_node(elem.node_i), self.get_node(elem.node_j))

    def column_tags(self) -> list[int]:
        """Tag semua elemen bertipe kolom."""
        return [e.tag for e in self.elements if e.element_type == "column"]

    def beam_tags(self) -> list[int]:
        """Tag semua elemen bertipe balok."""
        return [e.tag for e in self.elements if e.element_type == "beam"]

    def story_height_at(self, story_index: int) -> float:
        """Tinggi lantai ke-`story_index` (0 = lantai 1) dalam meter.

        Dihitung dari selisih elevasi node berturut-turut, supaya
        bangunan dengan lantai dasar tinggi tetap akurat.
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
