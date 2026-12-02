"""Tes CLI validasi Fase 3 (butuh OpenSeesPy)."""

from __future__ import annotations

from pathlib import Path

import pytest

from structcollapse import DISCLAIMER_ID
from structcollapse.engine.opensees_bridge import is_solver_available
from structcollapse.validation.__main__ import main

pytestmark = pytest.mark.skipif(not is_solver_available(), reason="OpenSeesPy tidak terpasang")


def test_cli_menghasilkan_laporan_validasi(tmp_path: Path) -> None:
    target = tmp_path / "VALIDATION_REPORT.md"
    exit_code = main(["--out", str(target)])

    assert exit_code == 0
    assert target.exists()
    content = target.read_text(encoding="utf-8")
    assert "LAPORAN VALIDASI" in content
    assert DISCLAIMER_ID in content
    assert "Kantilever lateral" in content
    assert "GAGAL" not in content
