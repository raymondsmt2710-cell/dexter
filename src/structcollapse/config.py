"""Skema konfigurasi terpusat StructCollapse AI.

Apa yang dilakukan modul ini
============================
Membaca `config/default.yaml`, memvalidasinya, dan mengembalikannya sebagai
objek Python bertipe (`Settings`). Semua bagian kode lain memakai objek ini
alih-alih membaca file YAML sendiri-sendiri.

Mengapa pakai Pydantic?
-----------------------
1. **Validasi otomatis**: nilai salah (mis. `max_iterations: -5`) langsung
   ditolak dengan pesan jelas, bukan menghasilkan bug aneh nanti.
2. **Type hint lengkap**: editor bisa memberi autocomplete dan mypy bisa
   memeriksa kesalahan tipe.
3. **Dokumentasi hidup**: skema ini adalah dokumentasi konfigurasi yang
   selalu sinkron dengan yang benar-benar dibaca program.

Referensi: Pydantic v2 (lisensi MIT), https://docs.pydantic.dev

ATURAN PENTING (aturan #4 anti-halusinasi)
==========================================
Skema ini HANYA memvalidasi parameter OPERASIONAL. Parameter TEKNIK seperti
`Sds`, `R`, `fy`, `fc'`, atau batas drift TIDAK ada di sini, karena nilai
bawaan untuk parameter itu akan menjadi rekomendasi teknik yang tidak berdasar.
Parameter teknik wajib datang dari input pengguna per proyek.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator

# ---------------------------------------------------------------------- #
# Tipe literal untuk nilai yang dibatasi
# ---------------------------------------------------------------------- #
SolverBackend = Literal["opensees"]
SamplingMethod = Literal["mc", "lhs"]
LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
Algorithm = Literal["Newton", "ModifiedNewton", "KrylovNewton", "BFGS"]
SystemType = Literal["BandGeneral", "UmfPack", "SparseSYM", "FullGeneral"]


class _Base(BaseModel):
    """Basis model konfigurasi: tolak field yang tidak dikenal.

    `extra="forbid"` penting: bila pengguna salah menulis `max_iteration`
    (kurang 's'), program memberi error alih-alih diam-diam memakai default.
    Ini mencegah bug konfigurasi yang sangat sulit dilacak.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)


# ---------------------------------------------------------------------- #
# Bagian-bagian konfigurasi
# ---------------------------------------------------------------------- #
class ProjectInfo(_Base):
    """Identitas proyek untuk laporan."""

    name: str = Field(min_length=1)
    version: str = Field(min_length=1)
    language: Literal["id", "en"] = "id"


class PathsConfig(_Base):
    """Lokasi direktori kerja."""

    results_dir: Path = Path("results")
    dataset_dir: Path = Path("data/datasets")
    uploads_dir: Path = Path("data/uploads")
    logs_dir: Path = Path("logs")

    def resolve_all(self, root: Path) -> PathsConfig:
        """Ubah semua path relatif menjadi absolut terhadap `root`."""
        return PathsConfig(
            results_dir=root / self.results_dir,
            dataset_dir=root / self.dataset_dir,
            uploads_dir=root / self.uploads_dir,
            logs_dir=root / self.logs_dir,
        )


class SolverConfig(_Base):
    """Parameter numerik mesin simulasi.

    Semua field di sini adalah parameter NUMERIK/ALGORITMIK, bukan parameter
    desain. Nilai bawaannya adalah konvensi umum analisis nonlinear dan
    boleh diubah tanpa melanggar aturan anti-halusinasi.
    """

    backend: SolverBackend = "opensees"

    convergence_tol: float = Field(default=1.0e-8, gt=0.0, le=1.0)
    """Toleransi norma perpindahan. 1e-8 adalah konvensi umum analisis
    statik nonlinear. PERLU VERIFIKASI bila memakai standar tertentu."""

    max_iterations: int = Field(default=100, ge=1, le=10_000)
    """Iterasi maksimum per langkah sebelum dinyatakan tidak konvergen."""

    min_pushover_steps: int = Field(default=100, ge=10, le=100_000)

    initial_step_fraction: float = Field(default=0.01, gt=0.0, le=1.0)

    step_growth_factor: float = Field(default=1.5, gt=1.0, le=10.0)

    step_reduction_factor: float = Field(default=0.25, gt=0.0, lt=1.0)

    min_step_size: float = Field(default=1.0e-8, gt=0.0)

    algorithm: Algorithm = "KrylovNewton"
    """Pilihan algoritma Newton:
      - Newton          : paling cepat, kurang robust saat softening
      - ModifiedNewton  : tangen awal, robust tapi lambat
      - KrylovNewton    : rekomendasi untuk softening/limit point
      - BFGS            : alternatif kuasi-Newton
    Referensi: Scott & Fenves (2010), "Krylov subspace accelerated Newton
    algorithm", Earthquake Engineering & Structural Dynamics 39(3)."""

    system: SystemType = "BandGeneral"
    """Solver sistem persamaan linier:
      - BandGeneral : aman untuk pita terbatas, memori kecil
      - UmfPack     : cepat untuk model besar (butuh SuiteSparse)
      - SparseSYM   : simetris sparse
      - FullGeneral : lambat, hanya untuk model sangat kecil
    """


class AnalysisConfig(_Base):
    """Parameter indikator hasil analisis (bukan parameter desain)."""

    gravity_load_factor: float = Field(default=1.0, gt=0.0)

    collapse_drift_ratio: float = Field(default=0.10, gt=0.0, lt=1.0)
    """Ambang rasio drift yang dianggap keruntuhan untuk indikator otomatis.
    Nilai 0.10 (10% tinggi lantai) adalah konvensi literatur pushover
    (mis. ambang collapse prevention FEMA 356). PERLU VERIFIKASI terhadap
    standar yang berlaku di proyek Anda."""

    dcr_critical_threshold: float = Field(default=1.0, gt=0.0)
    dcr_warning_threshold: float = Field(default=0.8, gt=0.0)

    @field_validator("dcr_warning_threshold")
    @classmethod
    def _warn_less_than_critical(cls, value: float) -> float:
        if value >= 1.0:
            raise ValueError("dcr_warning_threshold harus < 1.0 (di bawah kritis)")
        return value


class UncertaintyConfig(_Base):
    """Parameter sampling untuk analisis probabilistik (Fase 7-8)."""

    sampling_method: SamplingMethod = "lhs"
    """lhs = Latin Hypercube Sampling (stratifikasi, konvergensi lebih cepat);
    mc = Monte Carlo murni. Referensi: McKay, Beckman & Conover (1979),
    "A Comparison of Three Methods for Selecting Values of Input Variables",
    Technometrics 21(2)."""

    default_samples: int = Field(default=100, ge=2, le=1_000_000)
    random_seed: int = Field(default=42, ge=0)


class ApiConfig(_Base):
    """Konfigurasi server API (Fase 5)."""

    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)
    max_upload_mb: int = Field(default=50, ge=1, le=10_000)


class LoggingConfig(_Base):
    """Konfigurasi logging."""

    level: LogLevel = "INFO"
    file: Path = Path("logs/structcollapse.log")
    structured: bool = False


class FeatureFlags(_Base):
    """Saklar fitur. Fitur yang belum lolos validasi harus False.

    Aturan #5 (validasi dulu): jangan menyalakan fitur sebelum fase
    validasinya lolos.
    """

    enable_3d: bool = False
    enable_surrogate: bool = False
    enable_pdf_report: bool = False
    enable_ifc_import: bool = False
    enable_llm_report: bool = False


class Settings(_Base):
    """Konfigurasi lengkap aplikasi."""

    project: ProjectInfo
    paths: PathsConfig
    solver: SolverConfig = SolverConfig()
    analysis: AnalysisConfig = AnalysisConfig()
    uncertainty: UncertaintyConfig = UncertaintyConfig()
    api: ApiConfig = ApiConfig()
    logging: LoggingConfig = LoggingConfig()
    features: FeatureFlags = FeatureFlags()


# ---------------------------------------------------------------------- #
# Pemuat konfigurasi
# ---------------------------------------------------------------------- #
def find_project_root(start: Path | None = None) -> Path:
    """Cari akar proyek dengan menelusuri ke atas sampai menemukan pyproject.toml.

    Args:
        start: Titik awal pencarian. Default: direktori file ini.

    Returns:
        Path akar proyek.

    Raises:
        FileNotFoundError: Bila pyproject.toml tidak ditemukan ke atas.
    """
    current = (start or Path(__file__).resolve()).resolve()
    for candidate in (current, *current.parents):
        if (candidate / "pyproject.toml").is_file():
            return candidate
    raise FileNotFoundError("Tidak menemukan pyproject.toml; jalankan dari dalam repo proyek")


def load_config(config_path: Path | None = None, *, resolve_paths: bool = True) -> Settings:
    """Baca dan validasi konfigurasi YAML.

    Urutan prioritas lokasi file:
      1. Argumen `config_path` bila diberikan.
      2. Variabel lingkungan `STRUCTCOLLAPSE_CONFIG` bila diisi.
      3. `<akar proyek>/config/default.yaml`.

    Args:
        config_path: Path file konfigurasi eksplisit (opsional).
        resolve_paths: Ubah path relatif menjadi absolut terhadap akar proyek.

    Returns:
        Objek `Settings` tervalidasi.

    Raises:
        FileNotFoundError: File konfigurasi tidak ada.
        ValueError: Isi YAML tidak valid atau tidak sesuai skema.
        yaml.YAMLError: YAML rusak.

    Example:
        >>> settings = load_config()
        >>> settings.solver.backend
        'opensees'
    """
    root = find_project_root()

    if config_path is None:
        env_value = os.environ.get("STRUCTCOLLAPSE_CONFIG")
        config_path = Path(env_value) if env_value else root / "config" / "default.yaml"

    config_path = config_path if config_path.is_absolute() else root / config_path

    if not config_path.is_file():
        raise FileNotFoundError(f"File konfigurasi tidak ditemukan: {config_path}")

    raw = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(
            f"Isi {config_path} harus berupa mapping YAML (kunci: nilai), "
            f"bukan {type(raw).__name__}"
        )

    settings = Settings.model_validate(raw)
    if resolve_paths:
        settings = settings.model_copy(update={"paths": settings.paths.resolve_all(root)})
    return settings


def ensure_directories(settings: Settings) -> None:
    """Buat semua direktori kerja bila belum ada."""
    for path in (
        settings.paths.results_dir,
        settings.paths.dataset_dir,
        settings.paths.uploads_dir,
        settings.paths.logs_dir,
    ):
        path.mkdir(parents=True, exist_ok=True)
