"""Menjalankan benchmark validasi 3D dan menilai selisih (Fase 4A).

Satu kasus yang gagal tidak menghentikan laporan. Kegagalan dicatat dan
ditampilkan, sesuai prinsip validasi yang jujur.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

from structcollapse.engine.frame3d_solver import Frame3DSolver
from structcollapse.validation.benchmarks3d import (
    ElasticBenchmark3D,
    build_benchmark_cases_3d,
)
from structcollapse.validation.runner import CaseResult, CheckResult, ValidationReport


def _relative_error(expected: float, actual: float) -> float:
    """Selisih relatif; selisih absolut bila nilai acuan nol."""
    if not math.isfinite(expected) or not math.isfinite(actual):
        return math.inf
    if expected == 0.0:
        return abs(actual)
    return abs(actual - expected) / abs(expected)


def _evaluate(
    label: str,
    expected: float,
    actual: float,
    tolerance: float,
    unit: str,
) -> CheckResult:
    error = _relative_error(expected, actual)
    return CheckResult(
        label=label,
        expected=expected,
        actual=actual,
        relative_error=error,
        tolerance=tolerance,
        passed=error <= tolerance,
        unit=unit,
    )


def run_all_3d(
    cases: Sequence[ElasticBenchmark3D] | None = None,
) -> ValidationReport:
    """Jalankan semua benchmark 3D dan kembalikan laporan.

    Args:
        cases: Daftar kasus. Bila None, dipakai ``build_benchmark_cases_3d()``.

    Returns:
        ``ValidationReport`` dengan satu ``CaseResult`` per kasus. Kasus yang
        error tetap dicatat dengan ``note`` dan status gagal.
    """
    selected = tuple(build_benchmark_cases_3d() if cases is None else cases)
    results: list[CaseResult] = []
    for case in selected:
        try:
            solver = Frame3DSolver(case.model)
            result = solver.run_gravity(case.loads)
            checks = tuple(
                _evaluate(
                    check.label,
                    check.expected,
                    check.extract(result),
                    check.tolerance,
                    check.unit,
                )
                for check in case.checks
            )
            results.append(
                CaseResult(
                    key=case.key,
                    name=case.name,
                    kind=case.kind,
                    reference=case.reference,
                    checks=checks,
                )
            )
        except Exception as exc:  # satu kasus gagal tidak menghentikan laporan
            results.append(
                CaseResult(
                    key=case.key,
                    name=case.name,
                    kind=case.kind,
                    reference=case.reference,
                    checks=(),
                    note=f"Analisis gagal: {exc}",
                )
            )
    return ValidationReport(cases=tuple(results))


__all__ = ["run_all_3d"]
