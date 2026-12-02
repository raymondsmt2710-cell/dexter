"""Tes end-to-end CLI Fase 1 + 2 (butuh OpenSeesPy).

Tes ini menjalankan alur lengkap seperti pengguna:
    structcollapse --out <dir> --dlf 1.0

Yang diperiksa: kode keluar, file keluaran, dan isi laporan.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from structcollapse import DISCLAIMER_ID
from structcollapse.cli.main import main
from structcollapse.engine.opensees_bridge import is_solver_available

pytestmark = pytest.mark.skipif(not is_solver_available(), reason="OpenSeesPy tidak terpasang")


def test_cli_menghasilkan_semua_keluaran(tmp_path: Path) -> None:
    exit_code = main(["--out", str(tmp_path), "--dlf", "1.0"])
    assert exit_code == 0

    expected = [
        "ringkasan.txt",
        "drift_gravitasi.csv",
        "drift_gempa.csv",
        "gaya_dalam_gravitasi.csv",
        "gaya_dalam_gempa.csv",
        "kurva_kapasitas.csv",
        "laporan_pushover.txt",
        "laporan_keruntuhan.txt",
        "keruntuhan_ringkasan.csv",
        "keruntuhan_iterasi.csv",
        "keruntuhan_demand.csv",
    ]
    for name in expected:
        assert (tmp_path / name).exists(), f"File keluaran hilang: {name}"

    report = (tmp_path / "laporan_keruntuhan.txt").read_text(encoding="utf-8")
    assert "LAPORAN KERUNTUHAN PROGRESIF" in report
    assert DISCLAIMER_ID in report
    assert "Kolom hilang" in report


def test_cli_menolak_dlf_kurang_dari_satu(tmp_path: Path) -> None:
    with pytest.raises(SystemExit) as excinfo:
        main(["--out", str(tmp_path), "--dlf", "0.5"])
    assert excinfo.value.code == 2
