"""Tes CLI validasi Fase 4A untuk suite 3D.

Tes yang benar-benar menjalankan solver ditandai ``requires_solver``. Tes
argumen dan pemilihan suite tetap berjalan tanpa OpenSeesPy agar logika CLI
tidak lolos tanpa diuji di CI tanpa solver.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from structcollapse import DISCLAIMER_ID
from structcollapse.engine.opensees_bridge import is_solver_available
from structcollapse.validation import __main__ as validation_cli
from structcollapse.validation.runner import CaseResult, CheckResult, ValidationReport

requires_solver = pytest.mark.skipif(not is_solver_available(), reason="OpenSeesPy tidak terpasang")


def _passing_report() -> ValidationReport:
    check = CheckResult("uji", 1.0, 1.0, 0.0, 1.0e-6, True)
    case = CaseResult("uji", "Uji", "analitik", "referensi", (check,))
    return ValidationReport(cases=(case,))


@requires_solver
def test_cli_suite_3d(tmp_path: Path) -> None:
    target = tmp_path / "VALIDATION_3D_REPORT.md"
    exit_code = validation_cli.main(["--suite", "3d", "--out", str(target)])

    assert exit_code == 0
    content = target.read_text(encoding="utf-8")
    assert "LAPORAN VALIDASI 3D" in content
    assert DISCLAIMER_ID in content
    assert "Kantilever 3D aksial" in content
    assert "GAGAL" not in content


@requires_solver
def test_cli_default_tetap_2d(tmp_path: Path) -> None:
    target = tmp_path / "VALIDATION_REPORT.md"
    exit_code = validation_cli.main(["--out", str(target)])

    assert exit_code == 0
    content = target.read_text(encoding="utf-8")
    assert "LAPORAN VALIDASI" in content
    assert "LAPORAN VALIDASI 3D" not in content


@requires_solver
def test_cli_suite_all_menulis_dua_laporan(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    exit_code = validation_cli.main(["--suite", "all"])

    assert exit_code == 0
    report_2d = tmp_path / "docs" / "VALIDATION_REPORT.md"
    report_3d = tmp_path / "docs" / "VALIDATION_3D_REPORT.md"
    assert report_2d.exists()
    assert report_3d.exists()
    assert "LAPORAN VALIDASI 3D" in report_3d.read_text(encoding="utf-8")


def test_cli_suite_all_menolak_out(tmp_path: Path) -> None:
    with pytest.raises(SystemExit) as excinfo:
        validation_cli.main(["--suite", "all", "--out", str(tmp_path / "gabungan.md")])

    assert excinfo.value.code == 2


def test_default_suite_2d_tanpa_solver(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []

    def fake_run_all() -> ValidationReport:
        calls.append("2d")
        return _passing_report()

    def fake_run_all_3d() -> ValidationReport:
        calls.append("3d")
        return _passing_report()

    monkeypatch.setattr(validation_cli, "run_all", fake_run_all)
    monkeypatch.setattr(validation_cli, "run_all_3d", fake_run_all_3d)
    monkeypatch.setattr(validation_cli, "write_validation_report", lambda path, report: path)
    monkeypatch.setattr(validation_cli, "write_validation_report_3d", lambda path, report: path)

    exit_code = validation_cli.main(["--out", str(tmp_path / "laporan.md")])

    assert exit_code == 0
    assert calls == ["2d"]
