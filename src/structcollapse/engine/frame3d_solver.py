"""Solver rangka 3D elastis berbasis OpenSeesPy.

Satu instance dipakai untuk satu model. Setiap pemanggilan ``run_*``
membangun ulang model dari nol karena objek ``ops`` adalah state global.

Fase 4A hanya mendukung analisis statik elastis linier dengan beban nodal
enam komponen. Tidak ada pushover, P-Delta, diafragma, atau beban terbagi.
"""

from __future__ import annotations

import math
from typing import Any

from structcollapse.engine.opensees_bridge import import_ops
from structcollapse.engine.opensees_bridge3d import build_elastic_model_3d
from structcollapse.engine.results3d import Frame3DResult, Vector6D
from structcollapse.model.frame3d import Frame3DModel

Loads6D = dict[int, tuple[float, float, float, float, float, float]]


class Frame3DAnalysisError(RuntimeError):
    """Dilempar ketika analisis OpenSees 3D gagal atau tidak konvergen."""


def _flatten(values: Any) -> list[float]:
    """Ubah hasil OpenSees menjadi list float."""
    return [float(value) for value in values]


def _vector6(values: Any) -> Vector6D:
    """Ambil enam nilai pertama sebagai tuple bertipe."""
    raw = _flatten(values)
    padded = raw + [0.0] * 6
    return (
        padded[0],
        padded[1],
        padded[2],
        padded[3],
        padded[4],
        padded[5],
    )


class Frame3DSolver:
    """Solver rangka 3D elastis berbasis OpenSeesPy."""

    def __init__(self, model: Frame3DModel, ops_module: Any | None = None) -> None:
        self.model = model
        self._ops = ops_module if ops_module is not None else import_ops()

    # ------------------------------------------------------------------ #
    # Validasi dan pembangunan model
    # ------------------------------------------------------------------ #
    def _validate_loads(self, loads: Loads6D) -> None:
        if not loads:
            raise ValueError("Vektor beban kosong; tidak ada yang bisa dianalisis")
        for tag, values in loads.items():
            if tag not in self.model.node_by_tag:
                raise ValueError(f"Node {tag} pada vektor beban tidak ada di model")
            if len(tuple(values)) != 6:
                raise ValueError(f"Beban node {tag} harus berisi 6 nilai (fx, fy, fz, mx, my, mz)")
            if not all(math.isfinite(value) for value in values):
                raise ValueError(f"Beban node {tag} mengandung nilai tidak berhingga")

    def _build(self) -> None:
        build_elastic_model_3d(self._ops, self.model)

    def _apply_pattern(
        self,
        loads: Loads6D,
        pattern_tag: int,
        time_series_tag: int,
    ) -> None:
        """Terapkan satu pola beban konstan enam komponen per node.

        Satu pemanggilan ``ops.load`` mengirim semua komponen sekaligus;
        memanggilnya per komponen akan saling menimpa.
        """
        self._ops.timeSeries("Constant", int(time_series_tag))
        self._ops.pattern("Plain", int(pattern_tag), int(time_series_tag))
        for tag, values in loads.items():
            self._ops.load(int(tag), *[float(value) for value in values])

    def _configure_linear_analysis(self) -> None:
        ops = self._ops
        ops.wipeAnalysis()
        ops.system("BandGeneral")
        ops.numberer("RCM")
        ops.constraints("Plain")
        ops.test("NormDispIncr", 1.0e-12, 10, 0)
        ops.algorithm("Linear")
        ops.integrator("LoadControl", 1.0)
        ops.analysis("Static")

    def _analyze(self, label: str) -> None:
        try:
            code = self._ops.analyze(1)
        except Exception as exc:  # pragma: no cover - bergantung solver
            raise Frame3DAnalysisError(f"[{label}] error dari OpenSees: {exc}") from exc
        if code != 0:
            raise Frame3DAnalysisError(
                f"[{label}] analisis tidak konvergen (kode {code}). "
                "Periksa tumpuan, modulus, dan besarnya beban."
            )

    # ------------------------------------------------------------------ #
    # Pengambilan hasil
    # ------------------------------------------------------------------ #
    def _collect(self) -> Frame3DResult:
        ops = self._ops
        # nodeReaction hanya benar setelah reactions() dipanggil.
        ops.reactions()

        displacements = {node.tag: _vector6(ops.nodeDisp(node.tag)) for node in self.model.nodes}
        reactions = {tag: _vector6(ops.nodeReaction(tag)) for tag in self.model.supports}

        element_end_forces: dict[int, tuple[float, ...]] = {}
        for element in self.model.elements:
            raw = _flatten(ops.eleResponse(element.tag, "localForce"))
            if len(raw) < 12:
                raise Frame3DAnalysisError(
                    f"Respons gaya ujung elemen {element.tag} tidak lengkap "
                    f"({len(raw)} nilai, seharusnya 12)"
                )
            element_end_forces[element.tag] = tuple(raw[:12])

        return Frame3DResult(
            displacements_by_node=displacements,
            reactions_by_node=reactions,
            element_end_forces=element_end_forces,
        )

    # ------------------------------------------------------------------ #
    # Analisis publik
    # ------------------------------------------------------------------ #
    def run_gravity(self, loads: Loads6D) -> Frame3DResult:
        """Analisis statik elastis dengan beban nodal 6 komponen.

        Args:
            loads: node_tag -> ``(fx, fy, fz, mx, my, mz)`` dalam N dan N*m.

        Returns:
            ``Frame3DResult`` berisi perpindahan, reaksi, dan gaya ujung.

        Raises:
            ValueError: Bila beban kosong atau tidak sah.
            Frame3DAnalysisError: Bila OpenSees gagal menganalisis.
        """
        self._validate_loads(loads)
        self._build()
        self._apply_pattern(loads, pattern_tag=1, time_series_tag=1)
        self._configure_linear_analysis()
        self._analyze("gravitasi")
        return self._collect()

    def run_lateral(
        self,
        gravity_loads: Loads6D,
        lateral_loads: Loads6D,
    ) -> Frame3DResult:
        """Analisis gravitasi lalu lateral; hasilnya total keduanya.

        Gravitasi diselesaikan lebih dulu, lalu load factor dibekukan dengan
        ``loadConst`` sebelum pola lateral ditambahkan. Ini mencegah beban
        gravitasi ikut terlipat ganda saat langkah lateral.

        Args:
            gravity_loads: Beban gravitasi 6 komponen per node.
            lateral_loads: Beban lateral 6 komponen per node.

        Returns:
            ``Frame3DResult`` total gravitasi + lateral.
        """
        self._validate_loads(lateral_loads)
        if gravity_loads:
            self._validate_loads(gravity_loads)

        self._build()
        if gravity_loads:
            self._apply_pattern(gravity_loads, pattern_tag=1, time_series_tag=1)
            self._configure_linear_analysis()
            self._analyze("gravitasi")

            # Bekukan beban gravitasi pada level saat ini sebelum menambah lateral.
            self._ops.loadConst("-time", 0.0)
        else:
            # Tanpa gravitasi, tidak perlu analisis kosong; langsung siapkan
            # analisis untuk pola lateral.
            self._configure_linear_analysis()

        self._apply_pattern(lateral_loads, pattern_tag=2, time_series_tag=2)
        self._analyze("lateral")

        result = self._collect()
        result.notes.append(
            "Perpindahan dan reaksi adalah total gravitasi + lateral (analisis elastis linier)."
        )
        return result


__all__ = ["Frame3DAnalysisError", "Frame3DSolver"]
