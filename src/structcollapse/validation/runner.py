"""Menjalankan benchmark validasi dan menilai selisih (Fase 3).

Prinsip: satu kasus yang gagal TIDAK boleh menghentikan seluruh laporan.
Kegagalan dicatat dan ditampilkan. Itu inti dari gerbang validasi: kita
ingin tahu di mana model meleset, bukan menyembunyikannya.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from structcollapse.engine.frame2d_solver import Frame2DSolver
from structcollapse.model.nonlinear import NonlinearModel
from structcollapse.validation.benchmarks import (
    BenchmarkCase,
    ElasticBenchmark,
    PushoverBenchmark,
    build_benchmark_cases,
)


@dataclass(frozen=True)
class CheckResult:
    """Hasil satu pemeriksaan numerik."""

    label: str
    expected: float
    actual: float
    relative_error: float
    tolerance: float
    passed: bool
    unit: str = ""


@dataclass(frozen=True)
class CaseResult:
    """Hasil satu kasus benchmark."""

    key: str
    name: str
    kind: str
    reference: str
    checks: tuple[CheckResult, ...]
    note: str = ""

    @property
    def passed(self) -> bool:
        """True hanya bila ada pemeriksaan dan semuanya lulus."""
        return bool(self.checks) and all(check.passed for check in self.checks)

    @property
    def max_relative_error(self) -> float:
        """Selisih relatif terbesar; tak berhingga bila tidak ada hasil."""
        if not self.checks:
            return math.inf
        return max(check.relative_error for check in self.checks)


@dataclass(frozen=True)
class ValidationReport:
    """Kumpulan hasil validasi."""

    cases: tuple[CaseResult, ...]

    @property
    def passed_count(self) -> int:
        return sum(case.passed for case in self.cases)

    @property
    def failed_count(self) -> int:
        return len(self.cases) - self.passed_count

    @property
    def all_passed(self) -> bool:
        return bool(self.cases) and self.failed_count == 0


def _relative_error(expected: float, actual: float) -> float:
    """Selisih relatif |actual-expected|/|expected|.

    Bila nilai acuan nol, dipakai selisih absolut (tidak ada pembagi).
    Nilai tak berhingga/NaN otomatis dianggap selisih tak berhingga.
    """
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


def _run_elastic(case: ElasticBenchmark) -> CaseResult:
    solver = Frame2DSolver(case.model)
    result = solver.run_gravity(case.loads)
    if result.status != "ok":
        raise RuntimeError(f"Analisis elastis tidak konvergen: {result.status}")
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
    return CaseResult(
        key=case.key,
        name=case.name,
        kind=case.kind,
        reference=case.reference,
        checks=checks,
    )


def _run_pushover(case: PushoverBenchmark) -> CaseResult:
    solver = Frame2DSolver(
        case.model,
        nonlinear=NonlinearModel.PLASTIC_HINGE,
        yield_stress=case.yield_stress,
    )
    result = solver.run_pushover(case.gravity, case.lateral, case.settings)
    if not result.converged_points:
        raise RuntimeError("Pushover tidak menghasilkan satu pun titik konvergen")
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
    return CaseResult(
        key=case.key,
        name=case.name,
        kind=case.kind,
        reference=case.reference,
        checks=checks,
        note=f"Alasan berhenti: {result.termination.value}",
    )


def run_all(cases: Sequence[BenchmarkCase] | None = None) -> ValidationReport:
    """Jalankan semua benchmark dan kembalikan laporan.

    Args:
        cases: Daftar kasus. Bila None, dipakai `build_benchmark_cases()`.

    Returns:
        ValidationReport dengan satu CaseResult per kasus. Kasus yang
        analisisnya error tetap dicatat dengan `note` dan status gagal.
    """
    selected = tuple(build_benchmark_cases() if cases is None else cases)
    results: list[CaseResult] = []
    for case in selected:
        try:
            if isinstance(case, ElasticBenchmark):
                results.append(_run_elastic(case))
            elif isinstance(case, PushoverBenchmark):
                results.append(_run_pushover(case))
            else:  # pragma: no cover - pengaman tipe
                raise TypeError(f"Jenis benchmark tidak dikenal: {type(case)!r}")
        except Exception as exc:  # satu kasus gagal tidak boleh menghentikan laporan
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


__all__ = [
    "CaseResult",
    "CheckResult",
    "ValidationReport",
    "run_all",
]
