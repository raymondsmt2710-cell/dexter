"""Service yang menghubungkan skema API dengan generator dan solver 3D.

Lapisan ini sengaja tipis: validasi sudah dilakukan Pydantic, dan fisika
sudah divalidasi pada Fase 4A. Tugasnya hanya merakit model, menjalankan
analisis elastis linier, lalu menyerialisasikan hasil untuk frontend.
"""

from __future__ import annotations

import math
from time import perf_counter

from structcollapse import DISCLAIMER_ID
from structcollapse.api.schemas import (
    AnalysisOut,
    AnalyzeRequest,
    DisplacementOut,
    ElementOut,
    ModelOut,
    NodeOut,
    ReactionOut,
    SummaryOut,
)
from structcollapse.core.material import ElasticMaterial, RectangularSection
from structcollapse.engine.frame3d_solver import Frame3DSolver
from structcollapse.engine.results3d import Frame3DResult
from structcollapse.model.frame3d import Frame3DModel
from structcollapse.model.generator3d import Frame3DGeneratorConfig, generate_frame3d

Loads6D = dict[int, tuple[float, float, float, float, float, float]]


def _build_model(request: AnalyzeRequest) -> Frame3DModel:
    """Rakit model 3D dari request yang sudah tervalidasi."""
    config = Frame3DGeneratorConfig(
        n_bays_x=request.config.n_bays_x,
        n_bays_z=request.config.n_bays_z,
        n_stories=request.config.n_stories,
        bay_width_x=request.config.bay_width_x,
        bay_width_z=request.config.bay_width_z,
        story_height=request.config.story_height,
        support_type=request.config.support_type,
        name="Model GUI StructCollapse AI",
    )
    material = ElasticMaterial(
        name=request.material.name,
        elastic_modulus=request.material.elastic_modulus,
        poisson_ratio=request.material.poisson_ratio,
        density=request.material.density,
    )
    section = RectangularSection(
        width=request.section.width,
        depth=request.section.depth,
    )
    return generate_frame3d(config, material, section)


def _gravity_loads(model: Frame3DModel, magnitude: float) -> Loads6D:
    """Beban gravitasi vertikal di semua node di atas dasar."""
    base = model.base_level
    return {
        node.tag: (0.0, -magnitude, 0.0, 0.0, 0.0, 0.0)
        for node in model.nodes
        if node.y > base + 1.0e-6
    }


def _lateral_loads(
    model: Frame3DModel,
    magnitude: float,
    direction: str,
) -> Loads6D:
    """Beban lateral di satu node atap, arah X atau Z positif."""
    top_nodes = model.nodes_at_level(model.top_level)
    if not top_nodes:
        raise ValueError("Model tidak memiliki node atap")
    tag = top_nodes[0]
    if direction == "X":
        return {tag: (magnitude, 0.0, 0.0, 0.0, 0.0, 0.0)}
    if direction == "Z":
        return {tag: (0.0, 0.0, magnitude, 0.0, 0.0, 0.0)}
    raise ValueError("lateral_direction harus 'X' atau 'Z'")


def _translation_norm(values: tuple[float, ...]) -> float:
    """Norma translasi tiga komponen pertama."""
    return math.sqrt(values[0] ** 2 + values[1] ** 2 + values[2] ** 2)


def _summary(model: Frame3DModel, result: Frame3DResult) -> SummaryOut:
    """Hitung ringkasan angka yang ditampilkan UI."""
    max_node = max(
        model.nodes,
        key=lambda node: _translation_norm(result.displacements_by_node[node.tag]),
    )
    max_disp = _translation_norm(result.displacements_by_node[max_node.tag])

    top_nodes = model.nodes_at_level(model.top_level)
    if not top_nodes:
        raise ValueError("Model tidak memiliki node atap")
    top_tag = max(
        top_nodes,
        key=lambda tag: _translation_norm(result.displacements_by_node[tag]),
    )
    top = result.displacements_by_node[top_tag]

    total = [0.0] * 6
    for reaction in result.reactions_by_node.values():
        for index, value in enumerate(reaction):
            total[index] += value

    story_count = sum(1 for level in model.stories if level > model.base_level + 1.0e-6)

    return SummaryOut(
        max_displacement=max_disp,
        max_displacement_node=max_node.tag,
        top_node_tag=top_tag,
        top_ux=top[0],
        top_uy=top[1],
        top_uz=top[2],
        total_fx=total[0],
        total_fy=total[1],
        total_fz=total[2],
        total_mx=total[3],
        total_my=total[4],
        total_mz=total[5],
        node_count=len(model.nodes),
        element_count=len(model.elements),
        story_count=story_count,
        height=model.top_level - model.base_level,
    )


def _model_out(model: Frame3DModel) -> ModelOut:
    """Serialisasi geometri model untuk viewer."""
    return ModelOut(
        nodes=[NodeOut(tag=node.tag, x=node.x, y=node.y, z=node.z) for node in model.nodes],
        elements=[
            ElementOut(
                tag=element.tag,
                node_i=element.node_i,
                node_j=element.node_j,
                element_type=element.element_type,
            )
            for element in model.elements
        ],
    )


def _displacements_out(result: Frame3DResult) -> list[DisplacementOut]:
    """Serialisasi perpindahan semua node, terurut tag."""
    return [
        DisplacementOut(
            tag=tag,
            ux=values[0],
            uy=values[1],
            uz=values[2],
            rx=values[3],
            ry=values[4],
            rz=values[5],
        )
        for tag, values in sorted(result.displacements_by_node.items())
    ]


def _reactions_out(result: Frame3DResult) -> list[ReactionOut]:
    """Serialisasi reaksi tumpuan, terurut tag."""
    return [
        ReactionOut(
            tag=tag,
            fx=values[0],
            fy=values[1],
            fz=values[2],
            mx=values[3],
            my=values[4],
            mz=values[5],
        )
        for tag, values in sorted(result.reactions_by_node.items())
    ]


def analyze_request(request: AnalyzeRequest) -> AnalysisOut:
    """Jalankan analisis elastis linier 3D dan kembalikan response API.

    Args:
        request: Permintaan yang sudah divalidasi Pydantic.

    Returns:
        ``AnalysisOut`` berisi geometri, perpindahan, reaksi, dan ringkasan.

    Raises:
        ValueError: Bila model atau beban tidak sah.
        Frame3DAnalysisError: Bila solver OpenSees gagal.
    """
    start = perf_counter()
    model = _build_model(request)
    gravity = _gravity_loads(model, request.loads.gravity_per_floor_node)
    lateral = _lateral_loads(
        model,
        request.loads.lateral_top,
        request.loads.lateral_direction,
    )
    result = Frame3DSolver(model).run_lateral(gravity, lateral)
    elapsed_ms = (perf_counter() - start) * 1000.0

    notes = list(result.notes)
    notes.append(
        "Model grid elastis linier; belum ada nonlinearitas, P-Delta, "
        "diafragma pelat, atau beban terbagi."
    )

    return AnalysisOut(
        model=_model_out(model),
        displacements=_displacements_out(result),
        reactions=_reactions_out(result),
        summary=_summary(model, result),
        notes=notes,
        elapsed_ms=elapsed_ms,
        solver="OpenSeesPy",
        disclaimer=DISCLAIMER_ID,
    )


__all__ = ["analyze_request"]
