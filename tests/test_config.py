"""Unit test untuk konfigurasi terpusat.

Yang diuji:
  - File konfigurasi bawaan valid dan bisa dibaca.
  - Validasi menolak nilai tidak masuk akal.
  - Validasi menolak field yang tidak dikenal (mencegah typo diam-diam).
  - Konfigurasi TIDAK memuat parameter teknik desain (aturan anti-halusinasi).
"""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from structcollapse.config import (
    AnalysisConfig,
    FeatureFlags,
    PathsConfig,
    Settings,
    SolverConfig,
    UncertaintyConfig,
    ensure_directories,
    find_project_root,
    load_config,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class TestFindProjectRoot:
    def test_menemukan_akar_proyek(self) -> None:
        root = find_project_root()
        assert (root / "pyproject.toml").is_file()

    def test_dari_direktori_bersarang(self) -> None:
        nested = PROJECT_ROOT / "src" / "structcollapse"
        assert find_project_root(nested) == PROJECT_ROOT

    def test_gagal_bila_tidak_ada_penanda(self, tmp_path: Path) -> None:
        with pytest.raises(FileNotFoundError):
            find_project_root(tmp_path)


class TestLoadConfig:
    def test_konfigurasi_bawaan_valid(self) -> None:
        settings = load_config()
        assert settings.solver.backend == "opensees"
        assert settings.project.language == "id"

    def test_path_relatif_menjadi_absolut(self) -> None:
        settings = load_config()
        assert settings.paths.results_dir.is_absolute()

    def test_resolve_paths_false_menjaga_relatif(self) -> None:
        settings = load_config(resolve_paths=False)
        assert not settings.paths.results_dir.is_absolute()

    def test_file_tidak_ada(self, tmp_path: Path) -> None:
        with pytest.raises(FileNotFoundError, match="tidak ditemukan"):
            load_config(tmp_path / "tidak_ada.yaml")

    def test_yaml_bukan_mapping(self, tmp_path: Path) -> None:
        bad = tmp_path / "bad.yaml"
        bad.write_text("- ini\n- sebuah\n- list\n", encoding="utf-8")
        with pytest.raises(ValueError, match="mapping YAML"):
            load_config(bad)

    def test_variabel_lingkungan_config(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        custom = tmp_path / "custom.yaml"
        custom.write_text(
            "project:\n  name: Uji\n  version: '9.9'\n"
            "paths:\n  results_dir: out\n  dataset_dir: d\n"
            "  uploads_dir: u\n  logs_dir: l\n",
            encoding="utf-8",
        )
        monkeypatch.setenv("STRUCTCOLLAPSE_CONFIG", str(custom))
        settings = load_config()
        assert settings.project.name == "Uji"


class TestSolverConfigValidation:
    def test_toleransi_negatif_ditolak(self) -> None:
        with pytest.raises(ValidationError):
            SolverConfig(convergence_tol=-1.0)

    def test_max_iterations_nol_ditolak(self) -> None:
        with pytest.raises(ValidationError):
            SolverConfig(max_iterations=0)

    def test_field_tidak_dikenal_ditolak(self) -> None:
        """Typo seperti 'max_iteration' harus error, bukan diam-diam default."""
        with pytest.raises(ValidationError):
            SolverConfig.model_validate({"max_iteration": 50})

    def test_algoritma_tidak_dikenal_ditolak(self) -> None:
        with pytest.raises(ValidationError):
            SolverConfig.model_validate({"algorithm": "NewtonSuper"})


class TestAnalysisConfigValidation:
    def test_ambang_peringatan_harus_di_bawah_kritis(self) -> None:
        with pytest.raises(ValidationError, match="harus < 1.0"):
            AnalysisConfig(dcr_warning_threshold=1.0)

    def test_collapse_drift_harus_di_bawah_satu(self) -> None:
        with pytest.raises(ValidationError):
            AnalysisConfig(collapse_drift_ratio=1.5)


class TestUncertaintyConfig:
    def test_sampel_minimal_dua(self) -> None:
        with pytest.raises(ValidationError):
            UncertaintyConfig(default_samples=1)

    def test_metode_default_lhs(self) -> None:
        assert UncertaintyConfig().sampling_method == "lhs"


class TestFeatureFlags:
    def test_semua_fitur_mati_secara_bawaan(self) -> None:
        """Aturan #5: fitur belum tervalidasi harus mati."""
        flags = FeatureFlags()
        assert flags.enable_3d is False
        assert flags.enable_surrogate is False
        assert flags.enable_llm_report is False
        assert flags.enable_ifc_import is False


class TestAntiHalusinasi:
    """Konfigurasi global TIDAK boleh memuat parameter teknik desain.

    Ini penjaga aturan #4: parameter seperti Sds, R, fy, fc', atau batas
    drift izin harus datang dari pengguna per proyek, bukan dari file global.
    """

    _FORBIDDEN_KEYS = {
        "sds",
        "sd1",
        "r_factor",
        "importance_factor",
        "ct",
        "x_exponent",
        "tl",
        "fy",
        "fc",
        "fc_prime",
        "fck",
        "fcu",
        "drift_limit",
        "drift_limit_ratio",
        "live_mass_fraction",
        "load_factor_dead",
    }

    def test_tidak_ada_parameter_teknik_di_skema(self) -> None:
        all_fields = set()
        for model in (SolverConfig, AnalysisConfig, UncertaintyConfig, PathsConfig, FeatureFlags):
            all_fields |= set(model.model_fields)

        found = all_fields & self._FORBIDDEN_KEYS
        assert not found, (
            f"Parameter teknik {found} tidak boleh ada di konfigurasi global; "
            "harus diinput pengguna per proyek (aturan anti-halusinasi)."
        )

    def test_konfigurasi_yaml_tidak_memuat_sds(self) -> None:
        raw = (PROJECT_ROOT / "config" / "default.yaml").read_text(encoding="utf-8").lower()
        for token in ("sds:", "sd1:", "r_factor:", "f_y:", "fc':"):
            assert token not in raw, f"Ditemukan parameter teknik {token} di config global"


class TestEnsureDirectories:
    def test_membuat_direktori(self, tmp_path: Path) -> None:
        settings = Settings(
            project={"name": "uji", "version": "0.1"},  # type: ignore[arg-type]
            paths=PathsConfig(
                results_dir=tmp_path / "r",
                dataset_dir=tmp_path / "d",
                uploads_dir=tmp_path / "u",
                logs_dir=tmp_path / "l",
            ),
        )
        ensure_directories(settings)
        for name in ("r", "d", "u", "l"):
            assert (tmp_path / name).is_dir()


class TestSettingsImmutability:
    def test_settings_frozen(self) -> None:
        settings = load_config()
        with pytest.raises(ValidationError):
            settings.project.name = "berubah"  # type: ignore[misc]
