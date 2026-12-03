from dataclasses import replace
from pathlib import Path

import pytest

from structcollapse import DISCLAIMER_ID
from structcollapse.engine.opensees_bridge import is_solver_available
from structcollapse.validation.benchmarks3d import build_benchmark_cases_3d
from structcollapse.validation.report3d import (
    format_validation_report_3d,
    write_validation_report_3d,
)
from structcollapse.validation.runner3d import run_all_3d

pytestmark = pytest.mark.skipif(not is_solver_available(), reason="OpenSeesPy tidak terpasang")


def test_kunci_unik_dan_referensi_ada() -> None:
    cases = build_benchmark_cases_3d()
    keys = [case.key for case in cases]
    assert len(keys) == len(set(keys))
    assert all(case.reference.strip() for case in cases)


def test_ada_enam_kasus() -> None:
    assert len(build_benchmark_cases_3d()) >= 6


def test_semua_kasus_lulus() -> None:
    report = run_all_3d()
    failed = [case for case in report.cases if not case.passed]
    assert not failed, "\n".join(
        f"{case.key}: "
        + "; ".join(
            f"{check.label} selisih {check.relative_error:.2%}"
            for check in case.checks
            if not check.passed
        )
        for case in failed
    )


def test_selisih_elastis_kecil() -> None:
    report = run_all_3d()
    for case in report.cases:
        assert case.max_relative_error < 1.0e-6, case.key


def test_laporan_memuat_disclaimer_dan_batasan() -> None:
    text = format_validation_report_3d(run_all_3d())
    assert "LAPORAN VALIDASI 3D" in text
    assert DISCLAIMER_ID in text
    assert "eksperimen" in text.lower()
    assert "belum" in text.lower()


def test_kegagalan_ditampilkan_jujur() -> None:
    case = build_benchmark_cases_3d()[0]
    bad_check = replace(case.checks[0], expected=case.checks[0].expected * 2.0)
    bad_case = replace(case, checks=(bad_check,))
    report = run_all_3d((bad_case,))
    assert report.failed_count == 1
    assert "GAGAL" in format_validation_report_3d(report)


def test_menulis_file(tmp_path: Path) -> None:
    path = write_validation_report_3d(tmp_path / "VALIDASI_3D.md", run_all_3d())
    assert path.exists()
    assert "LAPORAN VALIDASI 3D" in path.read_text(encoding="utf-8")
