"""Tes benchmark validasi Fase 3 (butuh OpenSees untuk sebagian kasus).

Yang diperiksa:
  - Semua kasus elastis lulus terhadap jawaban analitik / solver referensi.
  - Kasus pushover lulus terhadap teori kekakuan awal dan beban leleh.
  - Setiap kasus punya referensi tertulis dan kunci unik.

Bila tes ini gagal, JANGAN langsung melonggarkan toleransi. Selidiki dulu
apakah model, rumus, atau implementasinya yang salah. Melonggarkan toleransi
tanpa alasan menghapus nilai validasi.
"""

from __future__ import annotations

import pytest

from structcollapse.engine.opensees_bridge import is_solver_available
from structcollapse.validation.benchmarks import build_benchmark_cases
from structcollapse.validation.runner import run_all

pytestmark = pytest.mark.skipif(not is_solver_available(), reason="OpenSeesPy tidak terpasang")


class TestDefinisiBenchmark:
    def test_kunci_unik(self) -> None:
        cases = build_benchmark_cases()
        keys = [case.key for case in cases]
        assert len(keys) == len(set(keys))

    def test_setiap_kasus_punya_referensi(self) -> None:
        for case in build_benchmark_cases():
            assert case.reference.strip(), f"Kasus {case.key} tidak punya referensi"

    def test_ada_kasus_analitik_dan_pembanding(self) -> None:
        kinds = {case.kind for case in build_benchmark_cases()}
        assert "analitik" in kinds
        assert "pembanding" in kinds
        assert "nonlinear" in kinds


class TestSemuaBenchmark:
    def test_semua_kasus_lulus(self) -> None:
        report = run_all()
        failed = [case for case in report.cases if not case.passed]
        assert not failed, "\n".join(
            f"{case.key}: "
            + "; ".join(
                f"{check.label} selisih {check.relative_error:.2%} "
                f"(toleransi {check.tolerance:.2%})"
                for check in case.checks
                if not check.passed
            )
            for case in failed
        )

    def test_jumlah_kasus_minimal(self) -> None:
        report = run_all()
        assert len(report.cases) >= 5

    def test_selisih_elastis_sangat_kecil(self) -> None:
        """Kasus elastis harus hampir eksak (bukan sekadar < toleransi)."""
        report = run_all()
        elastic = [case for case in report.cases if case.kind in {"analitik", "pembanding"}]
        assert elastic
        for case in elastic:
            assert case.max_relative_error < 1.0e-6, (
                f"{case.key} selisih {case.max_relative_error:.3e} terlalu besar "
                "untuk kasus elastis"
            )
