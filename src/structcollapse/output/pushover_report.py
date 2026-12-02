"""Laporan teks untuk hasil pushover dan kurva kapasitas.

Apa yang dilakukan modul ini
============================
Mengubah `PushoverResult` dan `CapacityMetrics` menjadi laporan teks
berbahasa Indonesia yang bisa dibaca insinyur maupun awam.

Setiap laporan menyertakan:
  - Sumber dan metode (agar bisa diperiksa ulang)
  - Ketidakpastian/peringatan yang relevan
  - Disclaimer wajib

Modul ini dipecah menjadi fungsi-fungsi kecil per bagian laporan agar
mudah diuji dan diubah tanpa menyentuh bagian lain.
"""

from __future__ import annotations

from structcollapse import DISCLAIMER_ID
from structcollapse.analysis.capacity import CapacityMetrics, compare_yield_methods
from structcollapse.engine.results import PushoverPoint, PushoverResult, TerminationReason
from structcollapse.model.frame2d import Frame2DModel

_REASON_TEXT: dict[TerminationReason, str] = {
    TerminationReason.TARGET_REACHED: "mencapai perpindahan target (analisis selesai normal)",
    TerminationReason.MAX_DISPLACEMENT: "mencapai batas perpindahan maksimum",
    TerminationReason.NONCONVERGENCE: (
        "gagal konvergen - INDIKASI STRUKTUR MENCAPAI KAPASITAS MAKSIMUM "
        "(limit point). Ini temuan, bukan bug."
    ),
    TerminationReason.NEGATIVE_STIFFNESS: "kekakuan negatif terdeteksi (melewati puncak)",
    TerminationReason.MAX_STEPS: "mencapai batas jumlah langkah",
}

_TABLE_WIDTH: int = 74


def _hinge_cell(point_ratio: float | None) -> str:
    """Format kolom 'hinge' pada tabel kurva."""
    return f"{point_ratio:8.2f}" if point_ratio is not None else f"{'-':>8}"


def format_capacity_curve(result: PushoverResult, max_rows: int = 20) -> str:
    """Tabel kurva kapasitas (perpindahan vs gaya geser dasar).

    Args:
        result: Hasil pushover.
        max_rows: Jumlah baris maksimum (dipangkas merata).

    Returns:
        Teks tabel.
    """
    pts = result.converged_points
    if not pts:
        return "(tidak ada titik kurva konvergen)"

    stride = max(1, len(pts) // max_rows)
    lines = [f"{'Langkah':>7} {'d (mm)':>10} {'V (kN)':>10} {'drift %':>9} {'hinge':>8}"]

    def row(point: PushoverPoint) -> str:
        return (
            f"{point.step:>7} {point.control_displacement * 1000:>10.2f} "
            f"{point.base_shear / 1000.0:>10.2f} "
            f"{point.drift_ratio * 100:>9.3f} "
            f"{_hinge_cell(point.max_hinge_rotation_ratio)}"
        )

    sampled = pts[::stride]
    lines.extend(row(p) for p in sampled)
    if sampled[-1] is not pts[-1]:
        lines.append(row(pts[-1]))
    return "\n".join(lines)


def _header_lines(
    model: Frame2DModel, result: PushoverResult, yield_stress_mpa: float | None
) -> list[str]:
    """Baris pembuka laporan: identitas model dan parameter analisis."""
    info = model.summary()
    lines = [
        "=" * _TABLE_WIDTH,
        f"LAPORAN PUSHOVER - {model.name}",
        "=" * _TABLE_WIDTH,
        f"Konfigurasi    : {info['jumlah_lantai']} lantai, "
        f"{info['jumlah_kolom']} kolom, {info['jumlah_balok']} balok",
        f"Tinggi total   : {info['tinggi_total_m']} m",
    ]
    if yield_stress_mpa is not None:
        lines.append(
            f"fy ekuivalen   : {yield_stress_mpa:.2f} MPa (masukan pengguna; bukan nilai standar)"
        )
    lines.extend(
        [
            "",
            f"Node kontrol   : {result.control_node} (DOF {result.control_dof} = UX)",
            f"Alasan berhenti: {_REASON_TEXT.get(result.termination, result.termination.value)}",
            f"Jumlah titik   : {len(result.points)} ({len(result.converged_points)} konvergen)",
            "",
        ]
    )
    return lines


def _capacity_summary_lines(metrics: CapacityMetrics) -> list[str]:
    """Bagian 'RINGKASAN KAPASITAS' beserta interpretasi sederhana."""
    lines = [
        "-" * _TABLE_WIDTH,
        "RINGKASAN KAPASITAS",
        "-" * _TABLE_WIDTH,
        f"Kekakuan awal K0      : {metrics.initial_stiffness / 1e6:10.2f} MN/m",
        f"Kekuatan maks V_max   : {metrics.max_base_shear / 1e3:10.2f} kN",
        f"  pada perpindahan    : {metrics.displacement_at_max * 1000:10.2f} mm",
        f"Leleh efektif V_y     : {metrics.yield_base_shear / 1e3:10.2f} kN",
        f"  perpindahan leleh   : {metrics.yield_displacement * 1000:10.2f} mm",
        f"  metode leleh        : {metrics.yield_method.value}",
        f"Daktilitas mu         : {metrics.ductility:10.2f}",
        f"Penurunan pasca-puncak: {metrics.post_peak_drop_ratio * 100:10.1f} %",
        f"Kapasitas sisa        : {metrics.residual_capacity_ratio * 100:10.1f} %",
    ]
    if metrics.plastic_hinge_onset_step is not None:
        lines.append(f"Sendi plastis mulai   : langkah {metrics.plastic_hinge_onset_step}")
    lines.extend(["", "Interpretasi:"])
    if metrics.is_brittle:
        lines.extend(
            [
                "  [!] Daktilitas < 2 -> respons cenderung GETAS. Struktur",
                "      tidak banyak memberi peringatan sebelum gagal.",
            ]
        )
    else:
        lines.append("  [OK] Daktilitas >= 2 -> respons cukup DAKTIL.")
    if metrics.has_strength_degradation:
        lines.extend(
            [
                "  [!] Kekuatan turun > 20% setelah puncak -> indikasi",
                "      degradasi/softening. Periksa apakah stabil atau progresif.",
            ]
        )
    lines.append("")
    return lines


def _yield_method_lines(result: PushoverResult) -> list[str]:
    """Bagian perbandingan metode leleh (kejujuran ilmiah)."""
    methods = compare_yield_methods(result.points)
    if len(methods) <= 1:
        return []
    lines = [
        "-" * _TABLE_WIDTH,
        "SENSITIVITAS METODE LELEH (daktilitas bergantung metode)",
        "-" * _TABLE_WIDTH,
    ]
    for name, (dy, vy) in methods.items():
        lines.append(f"  {name:14s}: d_y = {dy * 1000:8.2f} mm, V_y = {vy / 1e3:8.2f} kN")
    lines.append("  Selisih antar metode menunjukkan ketidakpastian definisi leleh.")
    lines.append("")
    return lines


def _failure_note_lines(result: PushoverResult) -> list[str]:
    """Catatan bila analisis berhenti karena kegagalan numerik."""
    if not result.failure_detected:
        return []
    return [
        "  [!] Analisis berhenti karena kegagalan numerik. Ini menunjukkan",
        "      struktur sudah tidak mampu memikul beban (limit point).",
        "",
    ]


def _notes_lines(result: PushoverResult) -> list[str]:
    """Bagian 'CATATAN ANALISIS'."""
    if not result.notes:
        return []
    lines = ["-" * _TABLE_WIDTH, "CATATAN ANALISIS", "-" * _TABLE_WIDTH]
    lines.extend(f"  - {note}" for note in result.notes)
    lines.append("")
    return lines


def _curve_lines(result: PushoverResult) -> list[str]:
    """Bagian 'KURVA KAPASITAS' beserta keterangan kolom."""
    return [
        "-" * _TABLE_WIDTH,
        "KURVA KAPASITAS",
        "-" * _TABLE_WIDTH,
        format_capacity_curve(result),
        "",
        "Keterangan kolom 'hinge': rasio rotasi plastis terhadap rotasi leleh",
        "(0 = belum leleh). Nilai besar berarti daktilitas kurvatur lokal tinggi.",
        "",
    ]


def _disclaimer_lines() -> list[str]:
    """Footer disclaimer wajib."""
    return ["=" * _TABLE_WIDTH, "DISCLAIMER", DISCLAIMER_ID, "=" * _TABLE_WIDTH]


def format_pushover_report(
    model: Frame2DModel,
    result: PushoverResult,
    metrics: CapacityMetrics | None,
    *,
    yield_stress_mpa: float | None = None,
) -> str:
    """Laporan lengkap hasil pushover.

    Args:
        model: Model bangunan.
        result: Hasil pushover.
        metrics: Indikator kapasitas (boleh None bila kurva tidak valid).
        yield_stress_mpa: Tegangan leleh ekuivalen yang dipakai (MPa),
            untuk transparansi.

    Returns:
        Teks laporan multi-baris.
    """
    lines = _header_lines(model, result, yield_stress_mpa)

    if metrics is not None:
        lines.extend(_capacity_summary_lines(metrics))
        lines.extend(_failure_note_lines(result))

    lines.extend(_yield_method_lines(result))
    lines.extend(_notes_lines(result))
    lines.extend(_curve_lines(result))
    lines.extend(_disclaimer_lines())
    return "\n".join(lines)


def format_hinge_summary(
    element_infos: dict[int, object],
    hinge_rotations: dict[int, tuple[float, float]],
    top_n: int = 10,
) -> str:
    """Ringkas sendi plastis yang paling terdeformasi (indikasi lokasi lemah).

    Args:
        element_infos: Pemetaan tag -> ElementModelInfo.
        hinge_rotations: Pemetaan tag -> (rotasi_plastis_i, rotasi_plastis_j).
        top_n: Jumlah elemen teratas yang ditampilkan.

    Returns:
        Teks ringkasan.
    """
    if not hinge_rotations:
        return "(model tidak memakai sendi plastis)"

    rows: list[tuple[float, int, float, float]] = []
    for tag, (rot_i, rot_j) in hinge_rotations.items():
        worst = max(abs(rot_i), abs(rot_j))
        rows.append((worst, tag, rot_i, rot_j))
    rows.sort(reverse=True)

    lines = [f"{'Elemen':>7} {'rot_i (rad)':>14} {'rot_j (rad)':>14}"]
    for worst, tag, rot_i, rot_j in rows[:top_n]:
        if worst <= 0.0:
            continue
        lines.append(f"{tag:>7} {rot_i:>14.6e} {rot_j:>14.6e}")
    if len(lines) == 1:
        return "Tidak ada sendi plastis yang meleleh."
    lines.extend(
        [
            "",
            "Elemen dengan rotasi plastis terbesar adalah kandidat lokasi lemah,",
            "dan menjadi prioritas pemeriksaan/perkuatan.",
        ]
    )
    return "\n".join(lines)


__all__ = ["format_capacity_curve", "format_hinge_summary", "format_pushover_report"]
