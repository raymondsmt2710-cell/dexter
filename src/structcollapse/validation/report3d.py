"""Laporan validasi 3D Markdown (Fase 4A).

Laporan ini menaruh batasan dan kegagalan di depan. Tujuannya bukan membuat
program terlihat hebat, tetapi membuat tingkat kepercayaan terlihat jelas.
"""

from __future__ import annotations

import math
from datetime import datetime
from pathlib import Path

from structcollapse import DISCLAIMER_ID
from structcollapse.validation.runner import CaseResult, ValidationReport


def _format_number(value: float) -> str:
    """Format angka dengan presisi cukup tanpa notasi yang membingungkan."""
    if math.isnan(value):
        return "NaN"
    if value in (float("inf"), float("-inf")):
        return "∞" if value > 0 else "-∞"
    if value == 0.0:
        return "0"
    return f"{value:.6g}"


def _format_percent(value: float) -> str:
    if math.isnan(value):
        return "NaN"
    if value == float("inf"):
        return "∞"
    return f"{value * 100:.2f}%"


def _format_tolerance(value: float) -> str:
    return f"{value * 100:.4g}%"


def _case_status(case: CaseResult) -> str:
    return "✅ LULUS" if case.passed else "❌ GAGAL"


def _summary_table(report: ValidationReport) -> list[str]:
    lines = [
        "## Ringkasan",
        "",
        "| # | Kasus | Jenis | Status | Selisih maks | Referensi |",
        "|---|-------|-------|--------|-------------:|-----------|",
    ]
    for number, case in enumerate(report.cases, start=1):
        lines.append(
            f"| {number} | {case.name} | {case.kind} | {_case_status(case)} | "
            f"{_format_percent(case.max_relative_error)} | {case.reference} |"
        )
    lines.append("")
    return lines


def _case_section(case: CaseResult, number: int) -> list[str]:
    lines = [
        f"### {number}. {case.name} (`{case.key}`)",
        "",
        f"- **Jenis:** {case.kind}",
        f"- **Referensi:** {case.reference}",
        f"- **Status:** {_case_status(case)}",
    ]
    if case.note:
        lines.append(f"- **Catatan:** {case.note}")
    lines.append("")

    if not case.checks:
        lines.extend(
            [
                "Tidak ada pemeriksaan numerik yang dihasilkan. Lihat catatan di atas.",
                "",
            ]
        )
        return lines

    lines.extend(
        [
            "| Pemeriksaan | Nilai acuan | Hasil | Selisih | Toleransi | Status |",
            "|-------------|------------:|------:|--------:|----------:|--------|",
        ]
    )
    for check in case.checks:
        status = "lulus" if check.passed else "**gagal**"
        label = f"{check.label} ({check.unit})" if check.unit else check.label
        lines.append(
            f"| {label} | {_format_number(check.expected)} | "
            f"{_format_number(check.actual)} | {_format_percent(check.relative_error)} | "
            f"{_format_tolerance(check.tolerance)} | {status} |"
        )
    lines.append("")
    return lines


def _limitations_section() -> list[str]:
    return [
        "## Batasan validasi ini",
        "",
        "- **Belum** ada perbandingan dengan eksperimen laboratorium.",
        "- **Belum** ada perbandingan dengan software komersial (SAP2000, ETABS, ABAQUS, ANSYS).",
        "- Model 3D **elastis linier**; belum ada fiber section, nonlinearitas, atau P-Delta.",
        "- **Belum** ada diafragma pelat atau beban terbagi; hanya balok, kolom, dan beban nodal.",
        "- **Belum** ada analisis kolom hilang atau keruntuhan progresif 3D.",
        "- Solver referensi memakai matriks dense; hanya cocok untuk model kecil.",
        "- Validasi ini **tidak** membuktikan bangunan aman. Ini hanya memeriksa "
        "apakah program menghitung kasus yang jawabannya diketahui.",
        "",
        "Validasi terhadap eksperimen dan software komersial adalah pekerjaan "
        "lanjutan yang belum diselesaikan. Jangan menyatakan hasil ini sebagai "
        "bukti keselamatan struktur.",
        "",
    ]


def format_validation_report_3d(report: ValidationReport) -> str:
    """Buat laporan validasi 3D Markdown.

    Args:
        report: Hasil ``run_all_3d()``.

    Returns:
        Teks Markdown.

    Raises:
        ValueError: Bila tidak ada kasus.
    """
    if not report.cases:
        raise ValueError("Daftar kasus validasi kosong; tidak ada yang bisa dilaporkan")

    overall = "✅ LULUS" if report.all_passed else "❌ ADA KEGAGALAN"
    lines = [
        "# LAPORAN VALIDASI 3D — StructCollapse AI",
        "",
        f"> **DISCLAIMER:** {DISCLAIMER_ID}",
        "",
        f"**Status keseluruhan:** {overall}",
        f"**Kasus lulus:** {report.passed_count} dari {len(report.cases)}",
        f"**Kasus gagal:** {report.failed_count}",
        f"**Dibuat:** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "",
        "Dokumen ini dihasilkan otomatis oleh "
        "`python -m structcollapse.validation --suite 3d`. "
        "Angka di bawah berasal dari eksekusi nyata, bukan perkiraan.",
        "",
        "---",
        "",
    ]
    lines.extend(_summary_table(report))
    lines.extend(["## Rincian", ""])
    for number, case in enumerate(report.cases, start=1):
        lines.extend(_case_section(case, number))
    lines.extend(["---", ""])
    lines.extend(_limitations_section())
    lines.extend(["---", "", f"**DISCLAIMER:** {DISCLAIMER_ID}", ""])
    return "\n".join(lines)


def write_validation_report_3d(path: Path, report: ValidationReport) -> Path:
    """Tulis laporan validasi 3D ke file Markdown.

    Args:
        path: Lokasi file tujuan.
        report: Hasil ``run_all_3d()``.

    Returns:
        Path file yang ditulis.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(format_validation_report_3d(report), encoding="utf-8")
    return path


__all__ = ["format_validation_report_3d", "write_validation_report_3d"]
