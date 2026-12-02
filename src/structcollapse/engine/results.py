"""Hasil analisis: struktur data netral terhadap solver.

Modul ini mendefinisikan objek hasil yang TIDAK bergantung pada OpenSees.
Ini kunci abstraksi engine (ADR-0002): modul analisis dan pelaporan hanya
mengenal objek-objek ini, bukan `ops.*`.

Hierarki hasil:

    AnalysisResult      satu langkah analisis (perpindahan, reaksi, gaya dalam)
    PushoverPoint       satu titik pada kurva kapasitas
    PushoverResult      seluruh kurva kapasitas + riwayat
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Literal

AnalysisStatus = Literal["ok", "not_converged", "solver_error"]


class TerminationReason(StrEnum):
    """Mengapa analisis pushover berhenti.

    Penting untuk kejujuran pelaporan: "berhenti karena mencapai target"
    dan "berhenti karena tidak konvergen" adalah dua hal yang sangat berbeda,
    dan pengguna harus tahu yang mana.
    """

    TARGET_REACHED = "target_reached"
    """Perpindahan target tercapai. Analisis selesai normal."""

    MAX_DISPLACEMENT = "max_displacement"
    """Batas perpindahan aman tercapai sebelum target (mis. 10% tinggi)."""

    NONCONVERGENCE = "nonconvergence"
    """Solver gagal konvergen. Indikasi kuat kegagalan struktur (limit point)."""

    NEGATIVE_STIFFNESS = "negative_stiffness"
    """Kekakuan negatif terdeteksi: struktur melewati puncak kapasitas."""

    MAX_STEPS = "max_steps"
    """Batas jumlah langkah tercapai."""


@dataclass
class AnalysisResult:
    """Hasil satu langkah analisis dalam bentuk netral terhadap solver.

    Attributes:
        status: "ok" bila analisis konvergen.
        displacements_by_node: node_tag -> (ux, uy, rz) dalam m dan rad.
        reactions_by_node: node_tag -> (rx, ry, mz) dalam N dan N*m.
        element_forces: elemen_tag -> (N, V, M_i, M_j). N positif = TARIK.
        element_hinge_rotation: elemen_tag -> (rotasi_i, rotasi_j) dalam rad.
            Rotasi total pada sendi plastis. Hanya terisi untuk model
            sendi plastis.
        notes: Catatan tambahan.
    """

    status: AnalysisStatus
    displacements_by_node: dict[int, tuple[float, float, float]] = field(default_factory=dict)
    reactions_by_node: dict[int, tuple[float, float, float]] = field(default_factory=dict)
    element_forces: dict[int, tuple[float, float, float, float]] = field(default_factory=dict)
    element_hinge_rotation: dict[int, tuple[float, float]] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)

    def ux(self, node_tag: int) -> float:
        """Perpindahan horizontal node (m)."""
        return self.displacements_by_node[node_tag][0]

    def uy(self, node_tag: int) -> float:
        """Perpindahan vertikal node (m)."""
        return self.displacements_by_node[node_tag][1]

    def rz(self, node_tag: int) -> float:
        """Rotasi node (rad)."""
        return self.displacements_by_node[node_tag][2]


@dataclass(frozen=True)
class PushoverPoint:
    """Satu titik pada kurva kapasitas.

    Attributes:
        step: Nomor langkah (0 = kondisi setelah gravitasi).
        control_displacement: Perpindahan pada DOF kontrol (m). Positif.
        base_shear: Gaya geser dasar total (N). Positif ke arah dorong.
        drift_ratio: Rasio simpangan lantai teratas terhadap tinggi (tanpa satuan).
        max_hinge_rotation_ratio: Rasio rotasi PLASTIS sendi plastis terbesar
            terhadap rotasi lelehnya. 0.0 = belum leleh, 1.0 = rotasi plastis
            sebesar rotasi leleh. Nilai ini adalah **daktilitas kurvatur lokal
            dikurangi 1** (mu_phi - 1). Lihat catatan di `_hinge_rotation`.
            None bila bukan model sendi plastis.
        converged: True bila langkah ini konvergen.
    """

    step: int
    control_displacement: float
    base_shear: float
    drift_ratio: float
    max_hinge_rotation_ratio: float | None = None
    converged: bool = True

    @property
    def secant_stiffness(self) -> float:
        """Kekakuan sekant V/delta (N/m). Nol bila perpindahan nol."""
        if abs(self.control_displacement) < 1e-12:
            return 0.0
        return self.base_shear / self.control_displacement

    @property
    def hinge_yielded(self) -> bool:
        """True bila ada sendi plastis yang sudah melewati rotasi leleh."""
        return self.max_hinge_rotation_ratio is not None and self.max_hinge_rotation_ratio > 0.0


@dataclass
class PushoverResult:
    """Hasil lengkap analisis pushover (kurva kapasitas).

    Attributes:
        points: Titik-titik kurva kapasitas, terurut menurut perpindahan.
        termination: Alasan analisis berhenti.
        control_node: Node yang dikontrol perpindahannya.
        control_dof: DOF yang dikontrol (1 = UX).
        yield_displacement: Perpindahan leleh efektif (m), bila terdeteksi.
        yield_base_shear: Gaya geser dasar saat leleh (N), bila terdeteksi.
        ultimate_base_shear: Gaya geser dasar maksimum (N).
        ultimate_displacement: Perpindahan saat gaya geser maksimum (m).
        ductility: Daktilitas mu = ultimate_displacement / yield_displacement.
        notes: Catatan tambahan.
        gravity_result: Hasil analisis gravitasi awal (opsional).
    """

    points: list[PushoverPoint] = field(default_factory=list)
    termination: TerminationReason = TerminationReason.TARGET_REACHED
    control_node: int = 0
    control_dof: int = 1
    yield_displacement: float | None = None
    yield_base_shear: float | None = None
    ultimate_base_shear: float = 0.0
    ultimate_displacement: float = 0.0
    ductility: float | None = None
    notes: list[str] = field(default_factory=list)
    gravity_result: AnalysisResult | None = None

    @property
    def capacity_curve(self) -> list[tuple[float, float]]:
        """Kurva kapasitas sebagai daftar (perpindahan_m, gaya_geser_N)."""
        return [(p.control_displacement, p.base_shear) for p in self.points]

    @property
    def converged_points(self) -> list[PushoverPoint]:
        """Hanya titik yang konvergen (untuk plotting & analisis)."""
        return [p for p in self.points if p.converged]

    @property
    def is_complete(self) -> bool:
        """True bila analisis mencapai target tanpa kegagalan numerik."""
        return self.termination is TerminationReason.TARGET_REACHED

    @property
    def failure_detected(self) -> bool:
        """True bila analisis berhenti karena indikasi kegagalan struktur.

        Ini bukan "bug": pada analisis displacement-controlled, kegagalan
        konvergen adalah cara normal mendeteksi bahwa struktur sudah tidak
        mampu memikul beban (limit point).
        """
        return self.termination in (
            TerminationReason.NONCONVERGENCE,
            TerminationReason.NEGATIVE_STIFFNESS,
        )


__all__ = [
    "AnalysisResult",
    "AnalysisStatus",
    "PushoverPoint",
    "PushoverResult",
    "TerminationReason",
]
