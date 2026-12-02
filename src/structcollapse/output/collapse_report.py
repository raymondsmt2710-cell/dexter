"""Laporan teks dan ekspor CSV untuk analisis keruntuhan progresif.

Laporan ini sengaja menjelaskan BATASAN metode di bagian atas, bukan
disembunyikan di lampiran. Pengguna harus tahu bahwa:
  - ini analisis statik dengan faktor dinamis, bukan riwayat waktu;
  - DCR hanya lentur;
  - model 2D dan penampang seragam.

Disclaimer wajib selalu disertakan di akhir laporan.
"""

from __future__ import annotations

import csv
from collections.abc import Sequence
from pathlib import Path

from structcollapse import DISCLAIMER_ID
from structcollapse.analysis.progressive_collapse import (
    CollapseStatus,
    ProgressiveCollapseResult,
)
from structcollapse.model.frame2d import Frame2DModel

_WIDTH = 78

_STATUS_LABEL: dict[CollapseStatus, str] = {
    CollapseStatus.STABLE: "STABIL",
    CollapseStatus.LOCAL_FAILURE: "KEGAGALAN LOKAL",
    CollapseStatus.PROGRESSIVE_COLLAPSE: "RUNTUH PROGRESIF",
}

_STATUS_CSV: dict[CollapseStatus, str] = {
    CollapseStatus.STABLE: "stabil",
    CollapseStatus.LOCAL_FAILURE: "kegagalan_lokal",
    CollapseStatus.PROGRESSIVE_COLLAPSE: "runtuh_progresif",
}

_STATUS_INTERPRETATION: dict[CollapseStatus, str] = {
    CollapseStatus.STABLE: (
        "Jalur beban alternatif memadai menurut model ini. Tidak ada elemen "
        "tambahan yang melewati kapasitas."
    ),
    CollapseStatus.LOCAL_FAILURE: (
        "Ada elemen yang gagal, tetapi kegagalan berhenti. Perlu pemeriksaan "
        "dan kemungkinan perkuatan pada elemen tersebut."
    ),
    CollapseStatus.PROGRESSIVE_COLLAPSE: (
        "Kegagalan meluas atau struktur tidak mampu memikul beban. Ini INDIKASI "
        "keruntuhan progresif, bukan vonis pasti; verifikasi dengan analisis "
        "yang lebih teliti."
    ),
}


def _status_label(status: CollapseStatus) -> str:
    return _STATUS_LABEL[status]


def _header_lines(
    model: Frame2DModel,
    results: Sequence[ProgressiveCollapseResult],
    yield_stress_mpa: float | None,
) -> list[str]:
    info = model.summary()
    configs = {result.scenario.config for result in results}
    dlf_text = (
        f"{next(iter(configs)).dynamic_load_factor:.2f}"
        if len({config.dynamic_load_factor for config in configs}) == 1
        else "bervariasi antar skenario"
    )
    criterion_text = (
        next(iter(configs)).failure_criterion.value
        if len({config.failure_criterion for config in configs}) == 1
        else "bervariasi"
    )
    lines = [
        "=" * _WIDTH,
        f"LAPORAN KERUNTUHAN PROGRESIF - {model.name}",
        "=" * _WIDTH,
        f"Konfigurasi    : {info['jumlah_lantai']} lantai, "
        f"{info['jumlah_kolom']} kolom, {info['jumlah_balok']} balok",
        f"Tinggi total   : {info['tinggi_total_m']} m",
        f"Jumlah skenario: {len(results)}",
    ]
    if yield_stress_mpa is not None:
        lines.append(
            f"fy ekuivalen   : {yield_stress_mpa:.2f} MPa (masukan pengguna; bukan nilai standar)"
        )
    lines.extend(
        [
            "",
            "-" * _WIDTH,
            "CATATAN METODE (BACA SEBELUM MEMAKAI HASIL)",
            "-" * _WIDTH,
            "  Analisis ini STATIK dengan faktor pembebanan dinamis (DLF). Ini",
            "  BUKAN analisis dinamis riwayat waktu; efek inersia tidak dihitung.",
            f"  DLF yang dipakai: {dlf_text}.",
            f"  Kriteria kegagalan elemen: {criterion_text}.",
            "  DCR = max(|M_i|, |M_j|) / Mp (LENTUR SAJA). Kapasitas aksial,",
            "  geser, dan tekuk lokal belum dimodelkan.",
            "  Model 2D, satu bidang, penampang seragam.",
            "  PERLU VERIFIKASI: nilai DLF dan ambang kegagalan harus mengikuti",
            "  GSA/UFC atau standar yang berlaku untuk proyek Anda.",
            "",
        ]
    )
    return lines


def _summary_lines(results: Sequence[ProgressiveCollapseResult]) -> list[str]:
    lines = [
        "-" * _WIDTH,
        "RINGKASAN SKENARIO",
        "-" * _WIDTH,
        f"{'Skenario':42s} {'Status':18s} {'Gagal tambahan':>14s}",
    ]
    for result in results:
        lines.append(
            f"{result.scenario.name[:42]:42s} "
            f"{_status_label(result.status):18s} "
            f"{len(result.additional_failed_tags):>14d}"
        )
    lines.append("")
    return lines


def _scenario_lines(result: ProgressiveCollapseResult) -> list[str]:
    scenario = result.scenario
    lines = [
        "-" * _WIDTH,
        f"SKENARIO: {scenario.name}",
        "-" * _WIDTH,
        f"Status          : {_status_label(result.status)}",
        f"Kolom dihapus   : {list(scenario.removed_element_tags)}",
        f"Gagal tambahan  : {list(result.additional_failed_tags)}",
        f"Fraksi gagal    : {result.failed_fraction * 100:.1f} % dari seluruh elemen",
        f"DLF             : {scenario.config.dynamic_load_factor:.2f}",
        "",
        "Iterasi:",
    ]
    if not result.iterations:
        lines.append("  (tidak ada iterasi tercatat)")
    for iteration in result.iterations:
        convergence = "konvergen" if iteration.converged else "TIDAK KONVERGEN"
        dcr_text = f"{iteration.max_dcr:.3f}" if iteration.max_dcr is not None else "tidak tersedia"
        lines.append(
            f"  {iteration.iteration}. {convergence}; DCR maks = {dcr_text}; "
            f"gagal baru = {list(iteration.newly_failed_tags)}"
        )
        if iteration.note:
            lines.append(f"     catatan: {iteration.note}")
    lines.extend(["", "Interpretasi:", f"  {_STATUS_INTERPRETATION[result.status]}"])
    if result.notes:
        lines.extend(["", "Catatan analisis:"])
        lines.extend(f"  - {note}" for note in result.notes)
    lines.append("")
    return lines


def _overall_lines(results: Sequence[ProgressiveCollapseResult]) -> list[str]:
    collapse_count = sum(result.status is CollapseStatus.PROGRESSIVE_COLLAPSE for result in results)
    local_count = sum(result.status is CollapseStatus.LOCAL_FAILURE for result in results)
    lines = ["-" * _WIDTH, "KESIMPULAN", "-" * _WIDTH]
    if collapse_count:
        lines.extend(
            [
                f"  [!] {collapse_count} dari {len(results)} skenario menunjukkan indikasi",
                "      keruntuhan progresif. Prioritaskan pemeriksaan skenario tersebut.",
            ]
        )
    if local_count:
        lines.append(f"  [!] {local_count} skenario mengalami kegagalan lokal yang berhenti.")
    if not collapse_count and not local_count:
        lines.append("  [OK] Tidak ada indikasi kegagalan tambahan pada skenario yang diuji.")
    lines.extend(
        [
            "",
            "  Hasil ini adalah SARINGAN AWAL. Model 2D, DCR lentur, dan DLF",
            "  statik tidak menangkap semua mekanisme keruntuhan nyata.",
            "",
        ]
    )
    return lines


def format_collapse_report(
    model: Frame2DModel,
    results: Sequence[ProgressiveCollapseResult],
    *,
    yield_stress_mpa: float | None = None,
) -> str:
    """Buat laporan teks lengkap untuk satu atau beberapa skenario.

    Args:
        model: Model bangunan.
        results: Hasil skenario (minimal satu).
        yield_stress_mpa: Tegangan leleh ekuivalen yang dipakai (MPa).

    Returns:
        Teks laporan multi-baris.

    Raises:
        ValueError: Bila `results` kosong.
    """
    if not results:
        raise ValueError("Daftar hasil skenario kosong; tidak ada yang bisa dilaporkan")
    lines = _header_lines(model, results, yield_stress_mpa)
    lines.extend(_summary_lines(results))
    for result in results:
        lines.extend(_scenario_lines(result))
    lines.extend(_overall_lines(results))
    lines.extend(["=" * _WIDTH, "DISCLAIMER", DISCLAIMER_ID, "=" * _WIDTH])
    return "\n".join(lines)


def write_collapse_summary_csv(path: Path, results: Sequence[ProgressiveCollapseResult]) -> Path:
    """Tulis ringkasan satu baris per skenario."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "skenario",
                "status",
                "kolom_dihapus",
                "elemen_gagal_tambahan",
                "fraksi_gagal",
                "jumlah_iterasi",
                "dlf",
                "kriteria",
                "catatan",
            ]
        )
        for result in results:
            writer.writerow(
                [
                    result.scenario.name,
                    _STATUS_CSV[result.status],
                    " ".join(str(tag) for tag in result.scenario.removed_element_tags),
                    " ".join(str(tag) for tag in result.additional_failed_tags),
                    f"{result.failed_fraction:.6f}",
                    len(result.iterations),
                    f"{result.scenario.config.dynamic_load_factor:.4f}",
                    result.scenario.config.failure_criterion.value,
                    " | ".join(result.notes),
                ]
            )
    return path


def write_collapse_iterations_csv(path: Path, results: Sequence[ProgressiveCollapseResult]) -> Path:
    """Tulis rincian setiap iterasi (satu baris per iterasi)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "skenario",
                "iterasi",
                "elemen_dihapus",
                "konvergen",
                "dcr_maks",
                "rotasi_plastis_maks",
                "elemen_gagal_baru",
                "catatan",
            ]
        )
        for result in results:
            for iteration in result.iterations:
                writer.writerow(
                    [
                        result.scenario.name,
                        iteration.iteration,
                        " ".join(str(tag) for tag in iteration.removed_element_tags),
                        int(iteration.converged),
                        "" if iteration.max_dcr is None else f"{iteration.max_dcr:.6f}",
                        (
                            ""
                            if iteration.max_plastic_rotation_ratio is None
                            else f"{iteration.max_plastic_rotation_ratio:.6f}"
                        ),
                        " ".join(str(tag) for tag in iteration.newly_failed_tags),
                        iteration.note,
                    ]
                )
    return path


def write_collapse_demands_csv(path: Path, results: Sequence[ProgressiveCollapseResult]) -> Path:
    """Tulis demand setiap elemen pada setiap iterasi.

    File ini bisa besar untuk bangunan besar; pemanggil boleh melewatinya.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "skenario",
                "iterasi",
                "elemen",
                "tipe",
                "dcr",
                "momen_Nm",
                "kapasitas_Nm",
                "aksial_N",
                "rotasi_plastis_rasio",
                "gagal",
                "alasan",
            ]
        )
        for result in results:
            for iteration in result.iterations:
                for demand in iteration.demands:
                    writer.writerow(
                        [
                            result.scenario.name,
                            iteration.iteration,
                            demand.element_tag,
                            demand.element_type,
                            f"{demand.dcr:.6f}",
                            f"{demand.moment_demand:.6e}",
                            f"{demand.flexural_capacity:.6e}",
                            f"{demand.axial_force:.6e}",
                            (
                                ""
                                if demand.plastic_rotation_ratio is None
                                else f"{demand.plastic_rotation_ratio:.6f}"
                            ),
                            int(demand.is_failed),
                            demand.failure_reason,
                        ]
                    )
    return path


__all__ = [
    "format_collapse_report",
    "write_collapse_demands_csv",
    "write_collapse_iterations_csv",
    "write_collapse_summary_csv",
]
