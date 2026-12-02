"""Pemeriksa kesiapan lingkungan (doctor).

Apa yang dilakukan
==================
Memeriksa apakah lingkungan memenuhi syarat menjalankan proyek: versi Python,
paket wajib, paket opsional (solver), konfigurasi, direktori kerja, dan
sumber daya mesin. Memberi laporan jelas dalam bahasa Indonesia.

Mengapa ada
===========
Sebagian besar waktu debugging pemula habis di "kenapa kode ini tidak jalan",
yang 80% penyebabnya adalah lingkungan: paket belum terpasang, versi Python
salah, atau konfigurasi tidak ditemukan. `doctor` memeriksa itu sekaligus.

Pemakaian:
    python -m structcollapse.tools.doctor
    structcollapse-doctor
"""

from __future__ import annotations

import importlib
import os
import platform
import shutil
import sys
from dataclasses import dataclass
from enum import StrEnum


class Status(StrEnum):
    """Status satu pemeriksaan."""

    OK = "OK"
    WARN = "PERINGATAN"
    FAIL = "GAGAL"
    SKIP = "DILEWATI"


@dataclass
class CheckResult:
    """Hasil satu pemeriksaan.

    Attributes:
        name: Nama pemeriksaan.
        status: Status hasil.
        detail: Penjelasan dalam bahasa Indonesia.
        hint: Saran perbaikan bila status bukan OK.
    """

    name: str
    status: Status
    detail: str
    hint: str = ""


# ---------------------------------------------------------------------- #
# Daftar pemeriksaan
# ---------------------------------------------------------------------- #
_REQUIRED_PACKAGES: list[tuple[str, str]] = [
    ("numpy", "numpy"),
    ("pydantic", "pydantic"),
    ("yaml", "PyYAML"),
]

_OPTIONAL_PACKAGES: list[tuple[str, str, str]] = [
    ("openseespy.opensees", "openseespy", "solver"),
    ("pytest", "pytest", "dev"),
]


def check_python_version() -> CheckResult:
    """Pastikan Python 3.10-3.13 (OpenSeesPy butuh >=3.10)."""
    major, minor = sys.version_info[:2]
    version = f"{major}.{minor}.{sys.version_info[2]}"
    if major == 3 and 10 <= minor <= 13:
        return CheckResult("Versi Python", Status.OK, f"Python {version}")
    return CheckResult(
        "Versi Python",
        Status.FAIL,
        f"Python {version} tidak didukung",
        "Gunakan Python 3.10-3.13. OpenSeesPy tidak menyediakan wheel untuk "
        "versi di luar rentang itu.",
    )


def check_package(import_name: str, display_name: str, extra: str | None) -> CheckResult:
    """Periksa apakah satu paket bisa diimpor.

    Args:
        import_name: Nama modul untuk `importlib.import_module`.
        display_name: Nama paket untuk pesan.
        extra: Nama extra pip bila paket opsional. None = wajib.

    Returns:
        CheckResult untuk paket tersebut.
    """
    try:
        module = importlib.import_module(import_name)
    except ImportError:
        if extra is None:
            return CheckResult(
                f"Paket {display_name}",
                Status.FAIL,
                "belum terpasang (wajib)",
                "pip install -e '.[dev]'",
            )
        return CheckResult(
            f"Paket {display_name}",
            Status.SKIP,
            f"belum terpasang (opsional, extra '{extra}')",
            f"pip install -e '.[{extra}]'",
        )

    version = getattr(module, "__version__", "?")
    return CheckResult(f"Paket {display_name}", Status.OK, f"versi {version}")


def check_solver_license_notice() -> CheckResult:
    """Ingatkan soal lisensi OpenSees bila solver terpasang."""
    try:
        importlib.import_module("openseespy.opensees")
    except ImportError:
        return CheckResult("Lisensi solver", Status.SKIP, "solver belum terpasang")
    return CheckResult(
        "Lisensi solver",
        Status.WARN,
        "OpenSeesPy terpasang dan lisensinya MEMBATASI penggunaan komersial",
        "Baca docs/LICENSES.md. Untuk produk komersial perlu izin UC Berkeley "
        "atau ganti mesin simulasi.",
    )


def check_config() -> CheckResult:
    """Pastikan konfigurasi bisa dibaca dan valid."""
    try:
        from structcollapse.config import load_config
    except ImportError:
        return CheckResult(
            "Konfigurasi",
            Status.FAIL,
            "paket structcollapse belum terpasang",
            "pip install -e .",
        )
    try:
        settings = load_config()
    except (FileNotFoundError, ValueError) as exc:
        return CheckResult("Konfigurasi", Status.FAIL, str(exc), "Periksa config/default.yaml")
    return CheckResult(
        "Konfigurasi",
        Status.OK,
        f"valid; solver='{settings.solver.backend}', bahasa='{settings.project.language}'",
    )


def check_git() -> CheckResult:
    """Pastikan git tersedia (untuk versioning model & reprodusibilitas)."""
    exe = shutil.which("git")
    if exe is None:
        return CheckResult(
            "Git", Status.WARN, "tidak ditemukan", "Pasang Git untuk version control"
        )
    return CheckResult("Git", Status.OK, exe)


def check_docker() -> CheckResult:
    """Periksa Docker (opsional pada mesin pengembangan Windows)."""
    exe = shutil.which("docker")
    if exe is None:
        return CheckResult(
            "Docker",
            Status.SKIP,
            "tidak terpasang (opsional untuk pengembangan native)",
            "Docker hanya diperlukan untuk deploy/produksi. Lihat docs/ARCHITECTURE.md",
        )
    return CheckResult("Docker", Status.OK, exe)


def check_resources() -> CheckResult:
    """Laporkan jumlah CPU dan RAM, beri peringatan bila terbatas.

    Analisis nonlinear 3D membutuhkan RAM lebih besar; model 2D masih aman.
    """
    cpu_count = _cpu_count()
    ram_gb = _total_ram_gb()

    parts = [f"CPU logis: {cpu_count}"]
    if ram_gb is not None:
        parts.append(f"RAM: {ram_gb:.1f} GB")

    if cpu_count <= 2 or (ram_gb is not None and ram_gb < 8.0):
        return CheckResult(
            "Sumber daya mesin",
            Status.WARN,
            "; ".join(parts),
            "Mesin terbatas. Gunakan model 2D, dataset kecil, dan hindari "
            "analisis time history bersamaan. Lihat ADR-0006 (compute budget).",
        )
    return CheckResult("Sumber daya mesin", Status.OK, "; ".join(parts))


def _cpu_count() -> int:
    """Jumlah CPU logis, dengan fallback bila os.cpu_count() None."""
    return os.cpu_count() or 1


def _total_ram_gb() -> float | None:
    """Perkiraan total RAM (GB); None bila tidak bisa dideteksi."""
    try:
        if hasattr(os, "sysconf"):  # POSIX
            pages = os.sysconf("SC_PHYS_PAGES")
            page_size = os.sysconf("SC_PAGE_SIZE")
            return float(pages * page_size) / (1024**3)
    except (ValueError, OSError):
        pass

    if platform.system() == "Windows":  # pragma: no cover - khusus Windows
        try:
            import ctypes

            class _MemoryStatusEx(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            status = _MemoryStatusEx()
            status.dwLength = ctypes.sizeof(_MemoryStatusEx)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return float(status.ullTotalPhys) / (1024**3)
        except (AttributeError, OSError):
            pass
    return None


def run_all_checks() -> list[CheckResult]:
    """Jalankan seluruh pemeriksaan.

    Returns:
        Daftar CheckResult sesuai urutan pemeriksaan.
    """
    results: list[CheckResult] = [check_python_version()]

    results.extend(
        check_package(import_name, display_name, None)
        for import_name, display_name in _REQUIRED_PACKAGES
    )
    results.extend(
        check_package(import_name, display_name, extra)
        for import_name, display_name, extra in _OPTIONAL_PACKAGES
    )
    results.extend(
        [
            check_config(),
            check_git(),
            check_docker(),
            check_resources(),
            check_solver_license_notice(),
        ]
    )
    return results


def format_report(results: list[CheckResult]) -> str:
    """Buat laporan teks berbahasa Indonesia.

    Args:
        results: Hasil pemeriksaan.

    Returns:
        Teks multi-baris.
    """
    lines = [
        "=" * 70,
        "StructCollapse AI - Pemeriksaan Lingkungan",
        "=" * 70,
        f"Sistem  : {platform.system()} {platform.release()}",
        f"Python  : {sys.executable}",
        "",
    ]
    width = max(len(r.name) for r in results) if results else 10
    for result in results:
        lines.append(f"[{result.status.value:<10}] {result.name:<{width}}  {result.detail}")
        if result.hint:
            lines.append(f"{'':<12} {result.hint}")

    failures = sum(1 for r in results if r.status is Status.FAIL)
    warnings = sum(1 for r in results if r.status is Status.WARN)
    lines.extend(
        [
            "",
            f"Ringkasan: {failures} gagal, {warnings} peringatan, "
            f"{sum(1 for r in results if r.status is Status.OK)} OK",
            "",
        ]
    )
    if failures:
        lines.append("Lingkungan BELUM siap. Perbaiki item berstatus GAGAL di atas.")
    else:
        lines.append("Lingkungan SIAP untuk Fase 0 dan Fase 1.")
    return "\n".join(lines)


def main() -> int:
    """Entry point CLI doctor.

    Returns:
        0 bila tidak ada kegagalan, 1 bila ada.
    """
    results = run_all_checks()
    print(format_report(results))
    return 1 if any(r.status is Status.FAIL for r in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = [
    "CheckResult",
    "Status",
    "format_report",
    "main",
    "run_all_checks",
]
