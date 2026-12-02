"""Tes konfigurasi skenario kolom hilang (Fase 2).

Tes ini mengunci keputusan penting:
  - default konservatif (DLF 2.0) tetapi dapat diubah,
  - nilai yang tidak fisik ditolak,
  - metode GRADUAL ditolak dengan pesan jelas (belum diimplementasikan).
"""

from __future__ import annotations

import pytest

from structcollapse.analysis.column_loss_config import (
    ColumnLossConfig,
    ColumnLossScenario,
    FailureCriterion,
    RemovalMethod,
)


class TestColumnLossConfig:
    def test_default_konservatif(self) -> None:
        config = ColumnLossConfig()
        assert config.removal_method is RemovalMethod.INSTANT
        assert config.failure_criterion is FailureCriterion.COMBINED
        assert config.dynamic_load_factor == pytest.approx(2.0)
        assert config.max_iterations == 10
        assert config.collapse_fraction == pytest.approx(0.20)
        assert config.dcr_threshold == pytest.approx(1.0)

    def test_dlf_kurang_dari_satu_ditolak(self) -> None:
        with pytest.raises(ValueError, match="dynamic_load_factor"):
            ColumnLossConfig(dynamic_load_factor=0.9)

    @pytest.mark.parametrize("fraction", [0.0, -0.1, 1.01])
    def test_fraksi_kolaps_di_luar_batas_ditolak(self, fraction: float) -> None:
        with pytest.raises(ValueError, match="collapse_fraction"):
            ColumnLossConfig(collapse_fraction=fraction)

    def test_max_iterations_harus_positif(self) -> None:
        with pytest.raises(ValueError, match="max_iterations"):
            ColumnLossConfig(max_iterations=0)

    def test_dcr_threshold_harus_positif(self) -> None:
        with pytest.raises(ValueError, match="dcr_threshold"):
            ColumnLossConfig(dcr_threshold=0.0)

    def test_batas_deformasi_harus_positif(self) -> None:
        with pytest.raises(ValueError, match="max_displacement_ratio"):
            ColumnLossConfig(max_displacement_ratio=0.0)

    def test_metode_gradual_belum_didukung(self) -> None:
        with pytest.raises(NotImplementedError, match="GRADUAL"):
            ColumnLossConfig(removal_method=RemovalMethod.GRADUAL)


class TestColumnLossScenario:
    def test_skenario_valid(self) -> None:
        scenario = ColumnLossScenario(
            removed_element_tags=(4,),
            name="Kolom tengah",
            description="Kolom lantai dasar grid tengah",
        )
        assert scenario.removed_element_tags == (4,)
        assert scenario.config.dynamic_load_factor == pytest.approx(2.0)

    def test_daftar_kosong_ditolak(self) -> None:
        with pytest.raises(ValueError, match="tidak boleh kosong"):
            ColumnLossScenario(removed_element_tags=())

    def test_tag_duplikat_ditolak(self) -> None:
        with pytest.raises(ValueError, match="duplikat"):
            ColumnLossScenario(removed_element_tags=(1, 1))
