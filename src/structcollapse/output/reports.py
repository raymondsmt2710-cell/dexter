"""Pembuatan laporan teks/CSV dari hasil analisis.

Fase 1 menghasilkan dua jenis keluaran:
  1. Ringkasan teks (untuk terminal atau log).
  2. Tabel CSV (simpangan antar lantai dan gaya dalam elemen) untuk dibaca
     Excel atau dipakai sebagai dataset di Fase 5.

DISCLAIMER disertakan otomatis pada setiap laporan teks.
"""

from __future__ import annotations

import csv
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from structcollapse import DISCLAIMER_ID
from structcollapse.analysis.results import MemberForces, StoryDrift
from structcollapse.model.frame2d import Frame2DModel


@dataclass
class AnalysisBundle:
    """Kumpulan hasil satu skenario analisis yang siap dilaporkan.

    Attributes:
        label: Nama kasus, mis. "GRAVITASI" atau "GEMPA +X".
        drifts: Simpangan antar lantai.
        member_forces: Gaya dalam per elemen.
        base_shear_N: Gaya geser dasar (N), bila ada.
        period_s: Periode fundamental (s), bila dihitung.
        notes: Catatan tambahan.
    """

    label: str
    drifts: Sequence[StoryDrift]
    member_forces: dict[int, MemberForces]
    base_shear_N: float | None = None
    period_s: float | None = None
    notes: list[str] | None = None


def format_summary(
    model: Frame2DModel,
    bundles: Sequence[AnalysisBundle],
) -> str:
    """Buat ringkasan teks berbahasa Indonesia untuk terminal.

    Args:
        model: Model bangunan.
        bundles: Daftar hasil analisis.

    Returns:
        Teks multi-baris siap dicetak.
    """
    lines: list[str] = []
    tolerance_m = 1.0e-9  # ambang pukul rata untuk cetakan (hindari "-0.000")

    lines.append("=" * 72)
    lines.append(f"RINGKASAN ANALISIS - {model.name}")
    lines.append("=" * 72)
    info = model.summary()
    lines.append(f"Jumlah node      : {info['jumlah_node']}")
    lines.append(
        f"Jumlah elemen    : {info['jumlah_elemen']} "
        f"(kolom {info['jumlah_kolom']}, balok {info['jumlah_balok']})"
    )
    lines.append(f"Jumlah lantai    : {info['jumlah_lantai']}")
    lines.append(f"Tinggi total     : {info['tinggi_total_m']} m")
    lines.append("")

    for bundle in bundles:
        lines.append("-" * 72)
        lines.append(f"KASUS: {bundle.label}")
        lines.append("-" * 72)
        if bundle.period_s is not None:
            lines.append(f"Periode fundamental : {bundle.period_s:.4f} s")
        if bundle.base_shear_N is not None:
            lines.append(f"Gaya geser dasar    : {bundle.base_shear_N / 1000.0:.2f} kN")
        lines.append("")
        lines.append(
            f"{'Lantai':>6} {'Elevasi(m)':>11} {'h(m)':>7} {'Drift(mm)':>11} {'Drift/h':>9}"
        )
        for drift in bundle.drifts:
            drift_mm = drift.drift * 1000.0
            ratio = drift.drift_ratio
            if abs(drift_mm) < 1.0e-6:
                drift_mm = 0.0
            if abs(ratio) < 1.0e-12:
                ratio = 0.0
            lines.append(
                f"{drift.story_index + 1:>6} {drift.level:>11.3f} {drift.height:>7.3f} "
                f"{drift_mm:>11.3f} {ratio:>9.5f}"
            )
        if bundle.drifts:
            worst = max(bundle.drifts, key=lambda d: abs(d.drift_ratio))
            lines.append(
                f"Drift ratio maksimum: {abs(worst.drift_ratio):.5f} "
                f"pada lantai {worst.story_index + 1}"
            )
            if abs(worst.drift_ratio) <= tolerance_m:
                lines.append(
                    "Catatan: drift lateral nol pada kasus ini (beban simetris / "
                    "hanya gravitasi). Ini wajar."
                )
        lines.append("")

        if bundle.member_forces:
            heaviest = max(bundle.member_forces.values(), key=lambda f: f.max_abs_moment)
            lines.append(
                f"Momen ujung terbesar: {heaviest.max_abs_moment / 1000.0:.2f} kN*m "
                f"pada elemen {heaviest.element_tag}"
            )
            axial = max(bundle.member_forces.values(), key=lambda f: f.max_abs_axial)
            lines.append(
                f"Gaya aksial terbesar: {axial.max_abs_axial / 1000.0:.2f} kN "
                f"pada elemen {axial.element_tag} "
                f"({'tarik' if axial.is_tension else 'tekan'})"
            )
        for note in bundle.notes or []:
            lines.append(f"Catatan: {note}")
        lines.append("")

    lines.append("=" * 72)
    lines.append("DISCLAIMER")
    lines.append(DISCLAIMER_ID)
    lines.append("=" * 72)
    return "\n".join(lines)


def write_drift_csv(path: Path, bundle: AnalysisBundle) -> Path:
    """Tulis tabel simpangan antar lantai ke CSV.

    Args:
        path: Lokasi file CSV.
        bundle: Hasil analisis.

    Returns:
        Path yang ditulis.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["kasus", "lantai", "elevasi_m", "tinggi_m", "drift_m", "drift_ratio"])
        for d in bundle.drifts:
            writer.writerow(
                [
                    bundle.label,
                    d.story_index + 1,
                    f"{d.level:.6f}",
                    f"{d.height:.6f}",
                    f"{d.drift:.9e}",
                    f"{d.drift_ratio:.9e}",
                ]
            )
    return path


def write_member_forces_csv(path: Path, bundle: AnalysisBundle) -> Path:
    """Tulis gaya dalam elemen ke CSV.

    Args:
        path: Lokasi file CSV.
        bundle: Hasil analisis.

    Returns:
        Path yang ditulis.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["kasus", "elemen", "aksial_i_N", "geser_i_N", "momen_i_Nm", "momen_j_Nm"])
        for tag in sorted(bundle.member_forces):
            f = bundle.member_forces[tag]
            writer.writerow(
                [
                    bundle.label,
                    tag,
                    f"{f.axial_i:.6e}",
                    f"{f.shear_i:.6e}",
                    f"{f.moment_i:.6e}",
                    f"{f.moment_j:.6e}",
                ]
            )
    return path
