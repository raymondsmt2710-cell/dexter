"""Analisis keruntuhan progresif akibat kolom hilang (Fase 2).

IDE DASAR (untuk pembaca non-teknik)
=====================================
Keruntuhan progresif = kegagalan satu elemen yang menjalar ke elemen lain,
seperti kartu domino. Bangunan bisa saja tidak runtuh karena kolom yang
hilang, TETAPI gaya yang tadinya dipikul kolom itu harus mencari jalur
lain (*alternate load path*). Bila jalur baru kelebihan beban, elemen
berikutnya gagal, dan seterusnya.

Prosedur yang dipakai (statik, iteratif):

    1. Terapkan beban gravitasi (dikalikan faktor dinamis DLF).
    2. Hapus kolom skenario, analisis struktur yang tersisa.
    3. Hitung demand/capacity ratio (DCR) setiap elemen.
    4. Bila ada elemen dengan DCR > 1 (atau rotasi plastis berlebih):
       anggap elemen itu gagal, hapus, ulangi langkah 2.
    5. Berhenti bila tidak ada elemen gagal (stabil), analisis tidak
       konvergen (keruntuhan), atau batas iterasi tercapai.

Referensi konsep:
  - GSA (2003/2016), *Progressive Collapse Analysis and Design Guidelines*.
  - UFC 4-023-03, *Design of Buildings to Resist Progressive Collapse*.
  - Starossek, U. (2009), *Progressive Collapse of Structures*.
  - Ellingwood & Dusenberry (2005), "Building design for abnormal loads
    and progressive collapse", Computer-Aided Civil and Infrastructure
    Engineering 20(3).

BATASAN PENTING (jujur)
=======================
  - Ini analisis STATIK dengan faktor dinamis, bukan analisis dinamis
    riwayat waktu. Efek inersia nyata tidak dihitung.
  - DCR hanya LENTUR. Kapasitas aksial/geser dan tekuk lokal belum
    dimodelkan.
  - Elemen yang "gagal" langsung dihapus (fraktur sempurna). Kontak,
    runtuhan, dan redistribusi lewat lantai tidak dimodelkan.
  - Model 2D, satu bidang, penampang seragam.

Semua batasan di atas dicatat di docs/PHASE2_LIMITATIONS.md. Hasil alat
ini adalah INDIKASI AWAL, bukan vonis keruntuhan.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Protocol

from structcollapse.analysis.column_loss_config import (
    ColumnLossConfig,
    ColumnLossScenario,
    FailureCriterion,
)
from structcollapse.engine.frame2d_solver import AnalysisError, Frame2DSolver
from structcollapse.engine.opensees_bridge import ElementModelInfo
from structcollapse.engine.results import AnalysisResult
from structcollapse.model.frame2d import Frame2DModel
from structcollapse.model.nonlinear import NonlinearModel, PlasticHingeConfig


class CollapseStatus(StrEnum):
    """Kesimpulan satu skenario kolom hilang."""

    STABLE = "stable"
    """Tidak ada elemen tambahan yang gagal. Jalur beban alternatif memadai."""

    LOCAL_FAILURE = "local_failure"
    """Ada elemen gagal, tetapi kegagalan berhenti dan fraksi masih di bawah
    ambang keruntuhan global. Perlu perhatian, belum tentu runtuh."""

    PROGRESSIVE_COLLAPSE = "progressive_collapse"
    """Kegagalan meluas melebihi ambang, atau analisis tidak konvergen
    (struktur tidak mampu memikul beban)."""


@dataclass(frozen=True)
class ElementDemand:
    """Demand dan kapasitas satu elemen pada satu iterasi.

    Attributes:
        element_tag: Tag elemen.
        element_type: "column", "beam", atau "brace".
        axial_force: Gaya aksial (N), positif tarik.
        moment_i: Momen ujung i (N*m).
        moment_j: Momen ujung j (N*m).
        moment_demand: max(|M_i|, |M_j|) (N*m).
        flexural_capacity: Kapasitas lentur yang dipakai (Mp, N*m).
        dcr: Demand/capacity ratio lentur.
        plastic_rotation_ratio: Rasio rotasi plastis terbesar terhadap
            rotasi leleh. None bila bukan model sendi plastis.
        is_failed: True bila kriteria kegagalan terlampaui.
        failure_reason: Penjelasan singkat (kosong bila tidak gagal).
    """

    element_tag: int
    element_type: str
    axial_force: float
    moment_i: float
    moment_j: float
    moment_demand: float
    flexural_capacity: float
    dcr: float
    plastic_rotation_ratio: float | None
    is_failed: bool
    failure_reason: str = ""

    @property
    def utilisation_percent(self) -> float:
        """DCR dalam persen (untuk laporan yang mudah dibaca)."""
        return self.dcr * 100.0


def assess_element_demands(
    model: Frame2DModel,
    result: AnalysisResult,
    element_infos: dict[int, ElementModelInfo],
    config: ColumnLossConfig,
) -> tuple[ElementDemand, ...]:
    """Hitung DCR dan status kegagalan setiap elemen pada hasil analisis.

    Args:
        model: Model bangunan (untuk tipe elemen).
        result: Hasil satu analisis (gaya dalam elemen aktif).
        element_infos: Properti sendi plastis per elemen. Wajib berisi
            semua elemen yang muncul di `result`.
        config: Konfigurasi kriteria kegagalan.

    Returns:
        Tuple ElementDemand, urut menurut tag elemen.

    Raises:
        ValueError: Bila `element_infos` kosong (model elastis) atau tidak
            memuat elemen yang ada di hasil. Keduanya adalah kesalahan
            pemakaian, bukan kondisi struktur.
    """
    if not element_infos:
        raise ValueError(
            "Penilaian DCR membutuhkan model sendi plastis (element_infos kosong). "
            "Jalankan solver dengan NonlinearModel.PLASTIC_HINGE dan yield_stress."
        )

    demands: list[ElementDemand] = []
    for tag in sorted(result.element_forces):
        info = element_infos.get(tag)
        if info is None:
            raise ValueError(
                f"Info kapasitas elemen {tag} tidak ditemukan; tidak bisa "
                "menghitung DCR secara jujur."
            )
        axial, _shear, moment_i, moment_j = result.element_forces[tag]
        moment_demand = max(abs(moment_i), abs(moment_j))
        capacity = info.plastic_moment
        if capacity <= 0.0:
            raise ValueError(f"Kapasitas lentur elemen {tag} tidak positif")
        dcr = moment_demand / capacity

        rotation_ratio: float | None = None
        rotation_pair = result.element_hinge_rotation.get(tag)
        if rotation_pair is not None and info.yield_rotation > 0.0:
            rotation_ratio = max(abs(rotation_pair[0]), abs(rotation_pair[1])) / (
                info.yield_rotation
            )

        dcr_failed = (
            config.failure_criterion in (FailureCriterion.DCR, FailureCriterion.COMBINED)
            and dcr > config.dcr_threshold
        )
        rotation_limit = (
            info.max_plastic_rotation / info.yield_rotation if info.yield_rotation > 0.0 else None
        )
        rotation_failed = (
            config.failure_criterion
            in (FailureCriterion.PLASTIC_ROTATION, FailureCriterion.COMBINED)
            and rotation_ratio is not None
            and rotation_limit is not None
            and rotation_ratio > rotation_limit
        )

        reasons: list[str] = []
        if dcr_failed:
            reasons.append(
                f"DCR {dcr:.2f} > {config.dcr_threshold:.2f} (M={moment_demand / 1e3:.1f} kNm, "
                f"Mp={capacity / 1e3:.1f} kNm)"
            )
        if rotation_failed and rotation_ratio is not None and rotation_limit is not None:
            reasons.append(f"rotasi plastis {rotation_ratio:.2f} > {rotation_limit:.2f} x theta_y")

        elem = model.element_by_tag[tag]
        demands.append(
            ElementDemand(
                element_tag=tag,
                element_type=elem.element_type,
                axial_force=axial,
                moment_i=moment_i,
                moment_j=moment_j,
                moment_demand=moment_demand,
                flexural_capacity=capacity,
                dcr=dcr,
                plastic_rotation_ratio=rotation_ratio,
                is_failed=dcr_failed or rotation_failed,
                failure_reason="; ".join(reasons),
            )
        )
    return tuple(demands)


@dataclass(frozen=True)
class CollapseIteration:
    """Satu putaran analisis dalam skenario kolom hilang.

    Attributes:
        iteration: Nomor iterasi (1 = skenario awal).
        removed_element_tags: Semua elemen yang dihapus pada iterasi ini
            (kumulatif, termasuk kolom skenario).
        converged: Apakah analisis gravitasi konvergen.
        demands: Demand setiap elemen aktif (kosong bila tidak konvergen).
        newly_failed_tags: Elemen yang BARU dinyatakan gagal pada iterasi ini.
        max_dcr: DCR terbesar (None bila tidak ada hasil).
        max_plastic_rotation_ratio: Rasio rotasi plastis terbesar (None bila
            bukan model sendi plastis).
        note: Catatan tambahan.
    """

    iteration: int
    removed_element_tags: tuple[int, ...]
    converged: bool
    demands: tuple[ElementDemand, ...] = ()
    newly_failed_tags: tuple[int, ...] = ()
    max_dcr: float | None = None
    max_plastic_rotation_ratio: float | None = None
    note: str = ""


@dataclass(frozen=True)
class ProgressiveCollapseResult:
    """Kesimpulan satu skenario kolom hilang.

    Attributes:
        scenario: Skenario yang dianalisis.
        status: STABLE, LOCAL_FAILURE, atau PROGRESSIVE_COLLAPSE.
        iterations: Riwayat iterasi.
        failed_element_tags: Semua elemen yang hilang/gagal (skenario +
            kegagalan tambahan).
        additional_failed_tags: Elemen yang gagal AKIBAT redistribusi
            (tidak termasuk kolom yang sengaja dihapus).
        failed_fraction: Fraksi elemen tambahan yang gagal terhadap jumlah
            seluruh elemen model.
        notes: Catatan analisis.
    """

    scenario: ColumnLossScenario
    status: CollapseStatus
    iterations: tuple[CollapseIteration, ...]
    failed_element_tags: tuple[int, ...]
    additional_failed_tags: tuple[int, ...]
    failed_fraction: float
    notes: tuple[str, ...] = field(default_factory=tuple)

    @property
    def is_collapse(self) -> bool:
        """True bila status menunjukkan keruntuhan progresif."""
        return self.status is CollapseStatus.PROGRESSIVE_COLLAPSE

    @property
    def needs_attention(self) -> bool:
        """True bila ada kegagalan lokal atau keruntuhan."""
        return self.status is not CollapseStatus.STABLE


class GravityEngine(Protocol):
    """Antarmuka minimum engine yang dibutuhkan analisis kolom hilang."""

    element_infos: dict[int, ElementModelInfo]

    def run_gravity(
        self,
        load_vector: dict[int, tuple[float, float, float]],
        *,
        load_steps: int = 1,
    ) -> AnalysisResult:
        """Jalankan analisis gravitasi dan kembalikan hasilnya."""
        ...


def _default_engine_factory(
    model: Frame2DModel,
    yield_stress: float,
    hinge_config: PlasticHingeConfig | None,
) -> Callable[[frozenset[int]], GravityEngine]:
    """Bangun factory engine OpenSees untuk skenario penghapusan elemen."""

    def factory(removed: frozenset[int]) -> GravityEngine:
        return Frame2DSolver(
            model,
            nonlinear=NonlinearModel.PLASTIC_HINGE,
            yield_stress=yield_stress,
            hinge_config=hinge_config,
            removed_element_tags=removed,
        )

    return factory


def _displacement_failure_note(
    model: Frame2DModel,
    analysis: AnalysisResult,
    config: ColumnLossConfig,
) -> str | None:
    """Catatan bila perpindahan nodal melebihi batas; None bila aman.

    Perpindahan besar bisa muncul walaupun solver mengembalikan kode
    konvergen (mis. solusi jauh pada struktur yang sudah menjadi mekanisme).
    Gaya dalam pada kondisi itu tidak dapat dipercaya.
    """
    height = max(model.top_level - model.base_level, 1.0e-9)
    max_translation = max(
        (
            max(abs(displacement[0]), abs(displacement[1]))
            for displacement in analysis.displacements_by_node.values()
        ),
        default=0.0,
    )
    ratio = max_translation / height
    if ratio <= config.max_displacement_ratio:
        return None
    return (
        f"Perpindahan nodal maksimum {max_translation:.3f} m "
        f"({ratio * 100:.1f}% tinggi) melebihi batas "
        f"{config.max_displacement_ratio * 100:.1f}%."
    )


def _assess_iteration(
    *,
    iteration: int,
    removed: set[int],
    model: Frame2DModel,
    analysis: AnalysisResult,
    element_infos: dict[int, ElementModelInfo],
    config: ColumnLossConfig,
) -> tuple[CollapseIteration, tuple[int, ...]]:
    """Hitung demand dan kemasan satu iterasi yang konvergen."""
    demands = assess_element_demands(model, analysis, element_infos, config)
    failed = [demand for demand in demands if demand.is_failed]
    new_tags = tuple(sorted({demand.element_tag for demand in failed} - removed))
    rotation_values = [
        demand.plastic_rotation_ratio
        for demand in demands
        if demand.plastic_rotation_ratio is not None
    ]
    record = CollapseIteration(
        iteration=iteration,
        removed_element_tags=tuple(sorted(removed)),
        converged=True,
        demands=demands,
        newly_failed_tags=new_tags,
        max_dcr=max((demand.dcr for demand in demands), default=None),
        max_plastic_rotation_ratio=max(rotation_values, default=None),
    )
    return record, new_tags


@dataclass(frozen=True)
class _IterationOutcome:
    """Hasil internal satu iterasi (bukan bagian API publik)."""

    record: CollapseIteration
    new_tags: tuple[int, ...] = ()
    status: CollapseStatus | None = None
    note: str = ""


def _run_iteration(
    *,
    iteration: int,
    removed: set[int],
    additional_failed: set[int],
    model: Frame2DModel,
    config: ColumnLossConfig,
    factory: Callable[[frozenset[int]], GravityEngine],
    factored_loads: dict[int, tuple[float, float, float]],
) -> _IterationOutcome:
    """Jalankan satu iterasi: analisis, cek deformasi, nilai demand.

    Fungsi ini memutasi `removed` dan `additional_failed` bila ada elemen
    baru yang gagal. Pemanggil hanya perlu membaca `outcome.status`.
    """
    engine = factory(frozenset(removed))
    if not hasattr(engine, "element_infos") or not hasattr(engine, "run_gravity"):
        raise TypeError(
            "engine_factory harus mengembalikan objek dengan atribut "
            "`element_infos` dan method `run_gravity`."
        )
    try:
        analysis = engine.run_gravity(factored_loads, load_steps=config.gravity_load_steps)
    except AnalysisError as exc:
        return _IterationOutcome(
            record=CollapseIteration(
                iteration=iteration,
                removed_element_tags=tuple(sorted(removed)),
                converged=False,
                note=str(exc),
            ),
            status=CollapseStatus.PROGRESSIVE_COLLAPSE,
            note=(
                f"Iterasi {iteration}: analisis TIDAK KONVERGEN. Dalam prosedur "
                "ini, ketidakmampuan memikul beban gravitasi dianggap indikasi "
                "keruntuhan. Periksa juga kemungkinan masalah numerik."
            ),
        )

    displacement_note = _displacement_failure_note(model, analysis, config)
    if displacement_note is not None:
        return _IterationOutcome(
            record=CollapseIteration(
                iteration=iteration,
                removed_element_tags=tuple(sorted(removed)),
                converged=True,
                note=displacement_note,
            ),
            status=CollapseStatus.PROGRESSIVE_COLLAPSE,
            note=(
                f"Iterasi {iteration}: {displacement_note} Hasil gaya dalam pada "
                "kondisi ini TIDAK dapat dipercaya; skenario dianggap runtuh."
            ),
        )

    record, new_tags = _assess_iteration(
        iteration=iteration,
        removed=removed,
        model=model,
        analysis=analysis,
        element_infos=dict(engine.element_infos),
        config=config,
    )
    if not new_tags:
        if additional_failed:
            status = CollapseStatus.LOCAL_FAILURE
            note = (
                "Kegagalan berhenti setelah redistribusi. Ada elemen yang "
                "gagal, tetapi struktur masih mampu memikul beban gravitasi."
            )
        else:
            status = CollapseStatus.STABLE
            note = (
                "Tidak ada elemen tambahan yang gagal. Jalur beban alternatif "
                "memadai untuk skenario ini (menurut model yang dipakai)."
            )
        return _IterationOutcome(record=record, status=status, note=note)
    removed.update(new_tags)
    additional_failed.update(new_tags)
    fraction = len(additional_failed) / len(model.elements)
    if fraction >= config.collapse_fraction:
        return _IterationOutcome(
            record=record,
            new_tags=new_tags,
            status=CollapseStatus.PROGRESSIVE_COLLAPSE,
            note=(
                f"Iterasi {iteration}: {len(additional_failed)} elemen tambahan gagal "
                f"({fraction * 100:.0f}% dari {len(model.elements)} elemen), melebihi "
                f"ambang {config.collapse_fraction * 100:.0f}%. Dianggap keruntuhan progresif."
            ),
        )
    if iteration == config.max_iterations:
        return _IterationOutcome(
            record=record,
            new_tags=new_tags,
            status=CollapseStatus.PROGRESSIVE_COLLAPSE,
            note=(
                f"Batas iterasi ({config.max_iterations}) tercapai; kegagalan masih "
                "berlanjut. Dianggap keruntuhan progresif yang belum stabil."
            ),
        )
    return _IterationOutcome(
        record=record,
        new_tags=new_tags,
        note=(
            f"Iterasi {iteration}: elemen {list(new_tags)} gagal dan dihapus; "
            "analisis diulang untuk memeriksa propagasi."
        ),
    )


def run_progressive_collapse(
    model: Frame2DModel,
    gravity_load_vector: dict[int, tuple[float, float, float]],
    scenario: ColumnLossScenario,
    *,
    yield_stress: float | None = None,
    hinge_config: PlasticHingeConfig | None = None,
    engine_factory: Callable[[frozenset[int]], GravityEngine] | None = None,
) -> ProgressiveCollapseResult:
    """Jalankan skenario kolom hilang secara iteratif.

    Prosedur:
      1. Kalikan beban gravitasi dengan DLF (kecuali dimatikan).
      2. Analisis struktur dengan elemen skenario dihapus.
      3. Hitung DCR/rotasi plastis; elemen yang gagal ditambahkan ke daftar
         elemen yang dihapus.
      4. Ulangi sampai stabil, tidak konvergen, atau batas iterasi.

    Args:
        model: Model bangunan.
        gravity_load_vector: Beban gravitasi (N).
        scenario: Skenario kolom hilang beserta konfigurasinya.
        yield_stress: Tegangan leleh ekuivalen (Pa). Wajib bila
            `engine_factory` tidak diberikan.
        hinge_config: Konfigurasi sendi plastis.
        engine_factory: Fungsi `frozenset[tag] -> engine`. Dipakai untuk
            pengujian atau mesin alternatif. Bila None, dipakai OpenSees
            dengan model sendi plastis.

    Returns:
        ProgressiveCollapseResult.

    Raises:
        ValueError: Bila `yield_stress` tidak diberikan dan tidak ada
            engine_factory, atau bila beban gravitasi kosong.
        TypeError: Bila engine_factory mengembalikan objek yang tidak
            memiliki `element_infos`/`run_gravity`.
    """
    if not gravity_load_vector:
        raise ValueError("Vektor beban gravitasi kosong")
    config = scenario.config

    factory: Callable[[frozenset[int]], GravityEngine]
    if engine_factory is None:
        if yield_stress is None:
            raise ValueError(
                "run_progressive_collapse membutuhkan `yield_stress` (fy, Pa) "
                "bila tidak memberikan engine_factory. Nilai ini tidak punya "
                "default karena harus berasal dari material nyata."
            )
        factory = _default_engine_factory(model, yield_stress, hinge_config)
    else:
        factory = engine_factory

    dlf = config.dynamic_load_factor if config.include_dynamic_factor_in_gravity else 1.0
    factored_loads = {
        tag: (fx * dlf, fy * dlf, mz * dlf) for tag, (fx, fy, mz) in gravity_load_vector.items()
    }

    removed: set[int] = set(scenario.removed_element_tags)
    initial_removed = frozenset(removed)
    additional_failed: set[int] = set()
    iterations: list[CollapseIteration] = []
    notes: list[str] = [
        f"Skenario: {scenario.name}",
        f"Metode: penghapusan {config.removal_method.value}, "
        f"DLF = {dlf:.2f}, kriteria = {config.failure_criterion.value}.",
        "Analisis statik iteratif: ini BUKAN analisis dinamis riwayat waktu.",
    ]
    status = CollapseStatus.STABLE

    for iteration in range(1, config.max_iterations + 1):
        outcome = _run_iteration(
            iteration=iteration,
            removed=removed,
            additional_failed=additional_failed,
            model=model,
            config=config,
            factory=factory,
            factored_loads=factored_loads,
        )
        iterations.append(outcome.record)
        if outcome.note:
            notes.append(outcome.note)
        if outcome.status is not None:
            status = outcome.status
            break

    total_failed = tuple(sorted(initial_removed | additional_failed))
    failed_fraction = len(additional_failed) / len(model.elements)
    return ProgressiveCollapseResult(
        scenario=scenario,
        status=status,
        iterations=tuple(iterations),
        failed_element_tags=total_failed,
        additional_failed_tags=tuple(sorted(additional_failed)),
        failed_fraction=failed_fraction,
        notes=tuple(notes),
    )


__all__ = [
    "CollapseIteration",
    "CollapseStatus",
    "ElementDemand",
    "GravityEngine",
    "ProgressiveCollapseResult",
    "assess_element_demands",
    "run_progressive_collapse",
]
