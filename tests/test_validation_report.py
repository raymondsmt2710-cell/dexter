"""Tes laporan validasi Fase 3.

Laporan validasi harus:
  - memuat disclaimer wajib,
  - menampilkan setiap kasus dan selisihnya,
  - menyatakan lulus/gagal secara eksplisit,
  - TIDAK menyembunyikan kegagalan,
  - menyebut batasan (belum ada validasi eksperimen/komersial).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from structcollapse import DISCLAIMER_ID
from structcollapse.validation.report import (
    format_validation_report,
    write_validation_report,
)
from structcollapse.validation.runner import (
    CaseResult,
    CheckResult,
    ValidationReport,
)


def _check(
    label: str,
    expected: float,
    actual: float,
    tolerance: float = 0.01,
    unit: str = "",
) -> CheckResult:
    error = abs(actual - expected) / abs(expected) if expected != 0.0 else abs(actual)
    return CheckResult(
        label=label,
        expected=expected,
        actual=actual,
        relative_error=error,
        tolerance=tolerance,
        passed=error <= tolerance,
        unit=unit,
    )


def _report(*, failing: bool = False) -> ValidationReport:
    checks = (
        _check("perpindahan ujung (m)", 1.44e-4, 1.44e-4),
        _check("momen dasar (N*m)", 30.0e3, 30.0e3),
    )
    if failing:
        checks = (*checks, _check("rotasi ujung (rad)", -7.2e-5, -6.0e-5))
    return ValidationReport(
        cases=(
            CaseResult(
                key="kantilever",
                name="Kantilever lateral",
                kind="analitik",
                reference="Gere & Goodno",
                checks=checks,
            ),
        )
    )


class TestFormat:
    def test_memuat_identitas_dan_disclaimer(self) -> None:
        text = format_validation_report(_report())
        assert "LAPORAN VALIDASI" in text
        assert "Kantilever lateral" in text
        assert "Gere & Goodno" in text
        assert DISCLAIMER_ID in text

    def test_menampilkan_selisih(self) -> None:
        text = format_validation_report(_report())
        assert "Selisih" in text or "selisih" in text
        assert "0.00%" in text

    def test_lulus_ditandai(self) -> None:
        text = format_validation_report(_report())
        assert "LULUS" in text
        assert "GAGAL" not in text

    def test_gagal_ditampilkan_jujur(self) -> None:
        text = format_validation_report(_report(failing=True))
        assert "GAGAL" in text
        assert "rotasi ujung" in text

    def test_menyebut_belum_validasi_eksperimen(self) -> None:
        text = format_validation_report(_report())
        assert "eksperimen" in text.lower()
        assert "belum" in text.lower()

    def test_daftar_kosong_ditolak(self) -> None:
        with pytest.raises(ValueError, match="kosong"):
            format_validation_report(ValidationReport(cases=()))


class TestWrite:
    def test_menulis_file_markdown(self, tmp_path: Path) -> None:
        path = write_validation_report(tmp_path / "VALIDASI.md", _report())
        assert path.exists()
        content = path.read_text(encoding="utf-8")
        assert "LAPORAN VALIDASI" in content
        assert DISCLAIMER_ID in content
