"""Tes CLI validasi Fase 4A untuk suite 3D (butuh OpenSeesPy)."""

from __future__ import annotations

from pathlib import Path

import pytest

from structcollapse import DISCLAIMER_ID
from structcollapse.engine.opensees_bridge import is_solver_available
from structcollapse.validation.__main__ import main

pytestmark = pytest.mark.skipif(not is_solver_available(), reason="OpenSeesPy tidak terpasang")


def test_cli_suite_3d(tmp_path: Path) -> None:
    target = tmp_path / "VALIDATION_3D_REPORT.md"
    exit_code = main(["--suite", "3d", "--out", str(target)])

    assert exit_code == 0
    content = target.read_text(encoding="utf-8")
    assert "LAPORAN VALIDASI 3D" in content
    assert DISCLAIMER_ID in content
    assert "Kantilever 3D aksial" in content
    assert "GAGAL" not in content


def test_cli_default_tetap_2d(tmp_path: Path) -> None:
    target = tmp_path / "VALIDATION_REPORT.md"
    exit_code = main(["--out", str(target)])

    assert exit_code == 0
    content = target.read_text(encoding="utf-8")
    assert "LAPORAN VALIDASI" in content
    assert "LAPORAN VALIDASI 3D" not in content


def test_cli_suite_all_menulis_dua_laporan(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    exit_code = main(["--suite", "all"])

    assert exit_code == 0
    report_2d = tmp_path / "docs" / "VALIDATION_REPORT.md"
    report_3d = tmp_path / "docs" / "VALIDATION_3D_REPORT.md"
    assert report_2d.exists()
    assert report_3d.exists()
    assert "LAPORAN VALIDASI 3D" in report_3d.read_text(encoding="utf-8")


def test_cli_suite_all_menolak_out(tmp_path: Path) -> None:
    with pytest.raises(SystemExit) as excinfo:
        main(["--suite", "all", "--out", str(tmp_path / "gabungan.md")])

    assert excinfo.value.code == 2
