"""Pembangkit model bangunan rangka 2D sederhana.

Tujuan: pengguna cukup menyebut "3 bentang x 4 lantai, tinggi 3.5 m" dan
generator membuat node, kolom, balok, serta tumpuan dengan tag yang
deterministik. Determinisme penting agar hasil simulasi bisa dibandingkan
antar-fase dan antar-skenario.

SKEMA PENOMORAN (stabil, dipakai di seluruh aplikasi)
=====================================================
Node:
    kolom grid i = 0..n_bays, lantai j = 0..n_stories
    tag_node = j * (n_bays + 1) + i + 1
    -> node dasar lantai j=0 memiliki tag 1..(n_bays+1)

Elemen kolom (vertikal, dari lantai j ke j+1 di grid i):
    tag_kolom = 1 + j * (n_bays + 1) + i
    (kolom diberi tag lebih kecil dulu, lalu balok)

Elemen balok (horizontal, pada lantai j, bentang i -> i+1):
    tag_balok = 1 + n_stories * (n_bays + 1) + j * n_bays + i
"""

from __future__ import annotations

from dataclasses import dataclass

from structcollapse.core.geometry import FrameElement, Node
from structcollapse.core.material import ElasticMaterial, RectangularSection
from structcollapse.model.frame2d import Frame2DModel


@dataclass(frozen=True)
class FrameGeneratorConfig:
    """Parameter untuk membangkitkan bangunan rangka 2D beraturan.

    Attributes:
        n_bays: Jumlah bentang (>= 1).
        n_stories: Jumlah lantai (1..10 sesuai lingkup MVP).
        bay_width: Lebar tiap bentang (m). Semua bentang sama panjang.
        story_height: Tinggi tiap lantai (m). Semua lantai sama tinggi.
        support_type: "fixed" (jepit) atau "pinned" (sendi) pada semua dasar kolom.
        name: Nama bangunan.

    Catatan: semua parameter TIDAK memiliki default numerik yang "benar"
    secara teknik. Nilai tipikal harus dipilih pengguna. Bangunan contoh di
    `examples/` memakai nilai tipikal yang DIBERI KOMENTAR asalnya dan
    ditandai PERLU VERIFIKASI.
    """

    n_bays: int
    n_stories: int
    bay_width: float
    story_height: float
    support_type: str = "fixed"
    name: str = "Bangunan Rangka 2D"

    def __post_init__(self) -> None:
        if self.n_bays < 1:
            raise ValueError("n_bays minimal 1")
        if not (1 <= self.n_stories <= 10):
            raise ValueError("n_stories harus antara 1 dan 10 (lingkup MVP)")
        if self.bay_width <= 0 or self.story_height <= 0:
            raise ValueError("bay_width dan story_height harus > 0")
        if self.support_type not in {"fixed", "pinned"}:
            raise ValueError("support_type harus 'fixed' atau 'pinned'")


def _node_tag(grid_index: int, story_index: int, n_bays: int) -> int:
    """Tag node untuk grid i dan lantai j. Lihat skema penomoran di atas."""
    return story_index * (n_bays + 1) + grid_index + 1


def _column_tag(grid_index: int, story_index: int, n_bays: int) -> int:
    """Tag elemen kolom pada grid i, lantai j (dari j ke j+1)."""
    return 1 + story_index * (n_bays + 1) + grid_index


def _beam_tag(grid_index: int, story_index: int, n_bays: int, n_stories: int) -> int:
    """Tag elemen balok pada lantai j, bentang i (dari i ke i+1)."""
    return 1 + n_stories * (n_bays + 1) + story_index * n_bays + grid_index


def generate_frame2d(
    config: FrameGeneratorConfig,
    material: ElasticMaterial,
    section: RectangularSection,
) -> Frame2DModel:
    """Bangun `Frame2DModel` dari konfigurasi grid beraturan.

    Kolom dibuat dari setiap node lantai j ke lantai j+1 pada grid yang sama.
    Balok dibuat pada setiap lantai (termasuk lantai dasar, sebagai pengikat
    pondasi) dari grid i ke grid i+1.

    Args:
        config: Parameter geometri.
        material: Material elastis.
        section: Penampang untuk semua elemen.

    Returns:
        Frame2DModel yang sudah tervalidasi.

    Example:
        >>> cfg = FrameGeneratorConfig(n_bays=2, n_stories=2, bay_width=6.0,
        ...                            story_height=3.5)
        >>> mat = ElasticMaterial("baja", 200e9, 0.3, 7850.0)
        >>> sec = RectangularSection(0.3, 0.5)
        >>> model = generate_frame2d(cfg, mat, sec)
        >>> model.summary()["jumlah_lantai"]
        2
    """
    n_bays = config.n_bays
    n_stories = config.n_stories

    # 1) Node.
    nodes: list[Node] = []
    for j in range(n_stories + 1):
        y = j * config.story_height
        for i in range(n_bays + 1):
            x = i * config.bay_width
            nodes.append(Node(tag=_node_tag(i, j, n_bays), x=x, y=y))

    # 2) Kolom: lantai j -> j+1.
    elements: list[FrameElement] = []
    for j in range(n_stories):
        for i in range(n_bays + 1):
            elements.append(
                FrameElement(
                    tag=_column_tag(i, j, n_bays),
                    node_i=_node_tag(i, j, n_bays),
                    node_j=_node_tag(i, j + 1, n_bays),
                    element_type="column",
                )
            )

    # 3) Balok: setiap lantai, bentang i -> i+1.
    for j in range(n_stories + 1):
        for i in range(n_bays):
            elements.append(
                FrameElement(
                    tag=_beam_tag(i, j, n_bays, n_stories),
                    node_i=_node_tag(i, j, n_bays),
                    node_j=_node_tag(i + 1, j, n_bays),
                    element_type="beam",
                )
            )

    # 4) Tumpuan pada semua node dasar.
    restraints: tuple[bool, bool, bool] = (
        (True, True, True) if config.support_type == "fixed" else (True, True, False)
    )

    supports: dict[int, tuple[bool, bool, bool]] = {
        _node_tag(i, 0, n_bays): restraints for i in range(n_bays + 1)
    }

    return Frame2DModel(
        nodes=nodes,
        elements=elements,
        material=material,
        section=section,
        supports=supports,
        name=config.name,
        story_height=config.story_height,
    )


def column_tags_per_story(model: Frame2DModel) -> dict[int, list[int]]:
    """Kelompokkan tag kolom per indeks lantai (0 = lantai dasar).

    Berguna untuk skenario kolom hilang (Fase 2) dan untuk pelaporan
    "kolom mana di lantai berapa".
    """
    by_story: dict[int, list[int]] = {}
    base = model.base_level
    for tag in model.column_tags():
        elem = model.get_element(tag)
        node_i = model.get_node(elem.node_i)
        node_j = model.get_node(elem.node_j)
        y_low = min(node_i.y, node_j.y)
        story_index = round((y_low - base) / model.story_height)
        by_story.setdefault(story_index, []).append(tag)
    return dict(sorted(by_story.items()))
