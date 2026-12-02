"""Pembangkit skenario kolom hilang (Fase 2).

Skenario dibuat deterministik dari geometri: satu skenario untuk setiap
kolom pada lantai yang dipilih. Untuk bangunan 2D, "kolom tepi" dan
"kolom tengah" dibedakan oleh koordinat X.

Referensi prosedur: GSA (2003/2016) *Progressive Collapse Analysis and
Design Guidelines*; UFC 4-023-03 *Design of Buildings to Resist
Progressive Collapse*. Keduanya menganjurkan skenario penghilangan satu
kolom penahan beban (biasanya di lantai dasar) sebagai pemeriksaan
*alternate load path*.

PERLU VERIFIKASI: standar yang Anda pakai mungkin mewajibkan kombinasi
kolom tertentu (mis. kolom sudut, kolom tepi panjang, kolom interior)
atau lebih dari satu kolom sekaligus. Modul ini menyediakan satu kolom
per skenario sebagai default yang transparan.
"""

from __future__ import annotations

from structcollapse.analysis.column_loss_config import ColumnLossConfig, ColumnLossScenario
from structcollapse.model.frame2d import Frame2DModel
from structcollapse.model.generator import column_tags_per_story


def ground_story_column_tags(model: Frame2DModel) -> list[int]:
    """Tag kolom pada lantai dasar (story index 0), urut menurut tag.

    Args:
        model: Model bangunan.

    Returns:
        Daftar tag kolom lantai dasar.
    """
    return list(column_tags_per_story(model).get(0, []))


def generate_column_loss_scenarios(
    model: Frame2DModel,
    *,
    story_index: int = 0,
    config: ColumnLossConfig | None = None,
) -> tuple[ColumnLossScenario, ...]:
    """Buat satu skenario kolom hilang untuk setiap kolom pada satu lantai.

    Args:
        model: Model bangunan.
        story_index: Indeks lantai (0 = lantai dasar).
        config: Konfigurasi analisis yang dipakai semua skenario. Bila
            None, dipakai `ColumnLossConfig()` (default konservatif).

    Returns:
        Tuple skenario, urut menurut tag elemen (deterministik).

    Raises:
        IndexError: Bila `story_index` tidak ada.
        TypeError: Bila `config` bukan ColumnLossConfig.
    """
    if config is not None and not isinstance(config, ColumnLossConfig):
        raise TypeError("config harus ColumnLossConfig atau None")
    by_story = column_tags_per_story(model)
    if story_index not in by_story:
        available = ", ".join(str(index) for index in sorted(by_story))
        raise IndexError(f"story_index {story_index} tidak ada; lantai tersedia: {available}")

    scenario_config = config or ColumnLossConfig()
    scenarios: list[ColumnLossScenario] = []
    for tag in sorted(by_story[story_index]):
        elem = model.get_element(tag)
        lower_node = min(
            (model.get_node(elem.node_i), model.get_node(elem.node_j)),
            key=lambda node: node.y,
        )
        scenarios.append(
            ColumnLossScenario(
                removed_element_tags=(tag,),
                name=f"Kolom hilang: lantai {story_index + 1}, x = {lower_node.x:.2f} m",
                description=(
                    f"Kolom tag {tag} pada lantai {story_index + 1} "
                    f"(grid x = {lower_node.x:.2f} m) dihilangkan seketika."
                ),
                config=scenario_config,
            )
        )
    return tuple(scenarios)


__all__ = ["generate_column_loss_scenarios", "ground_story_column_tags"]
