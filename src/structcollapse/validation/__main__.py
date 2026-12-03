"""CLI validasi StructCollapse AI.

Pemakaian:
    python -m structcollapse.validation
    python -m structcollapse.validation --suite 3d
    python -m structcollapse.validation --suite all
    python -m structcollapse.validation --suite 2d --out docs/VALIDATION_REPORT.md

Kode keluar 0 bila semua kasus lulus, 1 bila ada yang gagal. Ini disengaja:
validasi adalah gerbang, bukan sekadar laporan.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from structcollapse import DISCLAIMER_ID
from structcollapse.validation.report import write_validation_report
from structcollapse.validation.report3d import write_validation_report_3d
from structcollapse.validation.runner import ValidationReport, run_all
from structcollapse.validation.runner3d import run_all_3d

DEFAULT_REPORT_2D = Path("docs/VALIDATION_REPORT.md")
DEFAULT_REPORT_3D = Path("docs/VALIDATION_3D_REPORT.md")


def _print_report(label: str, report: ValidationReport, path: Path) -> None:
    print("-" * 74)
    print(label)
    print("-" * 74)
    for case in report.cases:
        status = "LULUS" if case.passed else "GAGAL"
        print(f"[{status:5s}] {case.key:24s} selisih maks {case.max_relative_error * 100:8.4f}%")
        if case.note:
            print(f"         catatan: {case.note}")
    print("-" * 74)
    print(f"Lulus: {report.passed_count} / {len(report.cases)}")
    print(f"Laporan: {path.resolve()}")


def main(argv: list[str] | None = None) -> int:
    """Jalankan benchmark validasi sesuai suite, tulis laporan, cetak ringkasan.

    Args:
        argv: Argumen baris perintah (tanpa nama program).

    Returns:
        0 bila semua kasus pada suite yang dipilih lulus, 1 bila ada yang gagal.

    Raises:
        SystemExit: Bila argumen tidak valid (ditangani ``argparse``).
    """
    parser = argparse.ArgumentParser(
        prog="structcollapse-validate",
        description=(
            "Jalankan benchmark validasi StructCollapse AI dan tulis laporan "
            "Markdown. Ini gerbang validasi, bukan analisis bangunan."
        ),
    )
    parser.add_argument(
        "--suite",
        choices=("2d", "3d", "all"),
        default="2d",
        help=(
            "Suite validasi yang dijalankan: 2d (default), 3d, atau all. "
            "Untuk all, --out tidak boleh dipakai karena ada dua laporan."
        ),
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help=(
            "Lokasi laporan Markdown. Default: docs/VALIDATION_REPORT.md untuk "
            "2d dan docs/VALIDATION_3D_REPORT.md untuk 3d. Tidak berlaku untuk all."
        ),
    )
    args = parser.parse_args(argv)

    if args.suite == "all" and args.out is not None:
        parser.error("--out hanya berlaku untuk --suite 2d atau 3d")

    all_passed = True

    if args.suite in ("2d", "all"):
        report_2d = run_all()
        path_2d = write_validation_report(
            DEFAULT_REPORT_2D if args.out is None else args.out, report_2d
        )
        _print_report("VALIDASI STRUCTCOLLAPSE AI (2D)", report_2d, path_2d)
        all_passed = all_passed and report_2d.all_passed

    if args.suite in ("3d", "all"):
        report_3d = run_all_3d()
        path_3d = write_validation_report_3d(
            DEFAULT_REPORT_3D if args.out is None else args.out, report_3d
        )
        _print_report("VALIDASI STRUCTCOLLAPSE AI (3D)", report_3d, path_3d)
        all_passed = all_passed and report_3d.all_passed

    print(DISCLAIMER_ID)
    return 0 if all_passed else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
