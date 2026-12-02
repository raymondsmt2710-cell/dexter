"""CLI validasi Fase 3.

Pemakaian:
    python -m structcollapse.validation
    python -m structcollapse.validation --out docs/VALIDATION_REPORT.md
    structcollapse-validate --out docs/VALIDATION_REPORT.md

Kode keluar 0 bila semua kasus lulus, 1 bila ada yang gagal. Ini disengaja:
validasi adalah gerbang, bukan sekadar laporan.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from structcollapse import DISCLAIMER_ID
from structcollapse.validation.report import write_validation_report
from structcollapse.validation.runner import run_all


def main(argv: list[str] | None = None) -> int:
    """Jalankan semua benchmark, tulis laporan, cetak ringkasan.

    Args:
        argv: Argumen baris perintah (tanpa nama program).

    Returns:
        0 bila semua lulus, 1 bila ada kasus gagal.
    """
    parser = argparse.ArgumentParser(
        prog="structcollapse-validate",
        description=(
            "Jalankan benchmark validasi StructCollapse AI dan tulis laporan "
            "Markdown. Ini gerbang validasi, bukan analisis bangunan."
        ),
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("docs/VALIDATION_REPORT.md"),
        help="Lokasi laporan Markdown (default: docs/VALIDATION_REPORT.md)",
    )
    args = parser.parse_args(argv)

    report = run_all()
    path = write_validation_report(args.out, report)

    print("-" * 74)
    print("VALIDASI STRUCTCOLLAPSE AI")
    print("-" * 74)
    for case in report.cases:
        status = "LULUS" if case.passed else "GAGAL"
        print(f"[{status:5s}] {case.key:24s} selisih maks {case.max_relative_error * 100:8.4f}%")
        if case.note:
            print(f"         catatan: {case.note}")
    print("-" * 74)
    print(f"Lulus: {report.passed_count} / {len(report.cases)}")
    print(f"Laporan: {path.resolve()}")
    print(DISCLAIMER_ID)
    return 0 if report.all_passed else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
