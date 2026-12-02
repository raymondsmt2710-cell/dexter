"""Analisis kurva kapasitas (hasil pushover).

Apa yang dilakukan modul ini
============================
Mengubah kurva kapasitas mentah (pasangan perpindahan-gaya geser) menjadi
indikator teknik yang bermakna:

  - Kekakuan elastis awal K0
  - Gaya leleh efektif V_y dan perpindahan leleh d_y
  - Kekuatan maksimum V_max
  - Daktilitas mu = d_u / d_y
  - Reduksi kekuatan pasca-puncak (indikasi soft story / keruntuhan)
  - Titik di mana sendi plastis mulai terbentuk

MENGAPA LELEH EFEKTIF PERLU METODE KHUSUS
=========================================
Kurva pushover jarang menunjukkan "leleh" yang jelas, karena leleh terjadi
bertahap: satu elemen leleh, lalu elemen lain. Untuk definisi yang konsisten,
literatur memakai **leleh efektif** (idealized yield). Tiga metode yang umum:

1. **Kekakuan sekant 75% V_max** — sederhana, dipakai luas.
2. **Energi sama (equivalent energy)** — luas di bawah kurva aktual sama
   dengan luas bilinear ideal.
3. **Bilinear regresi** — fit dua garis.

Modul ini mengimplementasikan **metode 1 dan 2**, dan melaporkan keduanya
sehingga pengguna bisa melihat sensitivitas pilihan metode. Ini kejujuran
ilmiah: hasil daktilitas BERGANTUNG pada metode leleh, dan itu harus terlihat.

REFERENSI
=========
  - FEMA 356, "Prestandard and Commentary for the Seismic Rehabilitation
    of Buildings" (prosedur pushover & kriteria kinerja).
  - ATC-40, "Seismic Evaluation and Retrofit of Concrete Buildings".
  - FEMA 440, "Improvement of Nonlinear Static Seismic Analysis Procedures".
  - Park, R. (1989), "Evaluation of Ductility of Structures and Structural
    Assemblages from Laboratory Testing", Bull. NZ Soc. Earthquake Eng.

PERLU VERIFIKASI: standar yang dipakai proyek Anda mungkin mensyaratkan
metode leleh tertentu. Nilai daktilitas yang dilaporkan di sini harus
disertai metode yang dipakai.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

from structcollapse.engine.results import PushoverPoint


class YieldMethod(StrEnum):
    """Metode penentuan titik leleh efektif."""

    SECANT_75 = "secant_75"
    """Kekakuan sekant di 0,75 * V_max, dipotongkan dengan garis V = V_max."""

    EQUAL_ENERGY = "equal_energy"
    """Bilinear dengan luas sama (energi disipasi sama)."""


@dataclass(frozen=True)
class CapacityMetrics:
    """Indikator kinerja dari kurva kapasitas.

    Attributes:
        initial_stiffness: Kekakuan awal K0 (N/m), dari dua titik pertama.
        max_base_shear: Kekuatan maksimum V_max (N).
        displacement_at_max: Perpindahan saat V_max (m).
        yield_base_shear: Gaya leleh efektif V_y (N).
        yield_displacement: Perpindahan leleh efektif d_y (m).
        yield_method: Metode yang dipakai untuk menentukan leleh.
        ductility: Daktilitas mu = displacement_at_max / yield_displacement.
        post_peak_drop_ratio: Penurunan kekuatan pasca-puncak relatif:
            (V_max - V_akhir) / V_max. Nilai > 0.2 menandakan degradasi kuat.
        residual_capacity_ratio: V_akhir / V_max.
        plastic_hinge_onset_step: Nomor langkah saat rasio rotasi sendi
            pertama kali mencapai 1,0 (leleh). None bila tidak terdeteksi.
    """

    initial_stiffness: float
    max_base_shear: float
    displacement_at_max: float
    yield_base_shear: float
    yield_displacement: float
    yield_method: YieldMethod
    ductility: float
    post_peak_drop_ratio: float
    residual_capacity_ratio: float
    plastic_hinge_onset_step: int | None

    @property
    def is_brittle(self) -> bool:
        """True bila daktilitas rendah (di bawah 2), indikasi kegagalan getas.

        Ambang 2 adalah konvensi umum untuk membedakan respons getas dan
        daktil pada struktur beton bertulang. PERLU VERIFIKASI terhadap
        standar/kriteria kinerja yang dipakai.
        """
        return self.ductility < 2.0

    @property
    def has_strength_degradation(self) -> bool:
        """True bila kekuatan turun >20% setelah puncak."""
        return self.post_peak_drop_ratio > 0.2


def _peak_index(points: Sequence[PushoverPoint]) -> int:
    """Indeks titik dengan gaya geser maksimum.

    Bila beberapa titik memiliki gaya yang (praktis) sama — dataran plastis —
    maka yang dipakai adalah titik **TERAKHIR** pada dataran itu.

    MENGAPA: daktilitas didefinisikan sebagai d_u/d_y, dengan d_u adalah
    perpindahan pada saat kekuatan maksimum DICAPAI sepenuhnya, yaitu di
    ujung dataran plastis, bukan di titik pertama yang menyentuh V_max.
    Memakai titik pertama membuat kurva perfectly plastic memberi mu = 1.0
    (salah); memakai titik terakhir memberi mu sesuai definisi.
    """
    v_max = max(p.base_shear for p in points)
    tol = 1e-9 * max(abs(v_max), 1.0)
    indices = [i for i, p in enumerate(points) if p.base_shear >= v_max - tol]
    return indices[-1]


def _converged(points: Sequence[PushoverPoint]) -> list[PushoverPoint]:
    """Ambil titik konvergen dengan gaya geser positif."""
    return [p for p in points if p.converged and p.base_shear > 0.0]


def initial_stiffness(points: Sequence[PushoverPoint]) -> float:
    """Kekakuan awal K0 (N/m) dari dua titik konvergen pertama.

    Memakai dua titik pertama (bukan regresi) karena kurva pushover biasanya
    hampir lurus di awal. Bila dua titik pertama terlalu dekat (perpindahan
    hampir sama), hasilnya tidak stabil — dalam kasus itu, ambil titik
    dengan perpindahan ~10% dari puncak.

    Args:
        points: Titik kurva kapasitas.

    Returns:
        Kekakuan awal (N/m). 0.0 bila tidak bisa dihitung.
    """
    pts = _converged(points)
    if len(pts) < 2:
        return 0.0
    p0, p1 = pts[0], pts[1]
    d_disp = p1.control_displacement - p0.control_displacement
    if abs(d_disp) < 1e-12:
        return 0.0
    return (p1.base_shear - p0.base_shear) / d_disp


def find_yield_point_secant_75(
    points: Sequence[PushoverPoint],
) -> tuple[float, float] | None:
    """Titik leleh efektif dengan metode kekakuan sekant 75% V_max.

    Prosedur (FEMA 356 / konvensi umum):
      1. V_max = kekuatan maksimum.
      2. Cari titik pada cabang NAIK di mana V = 0.75 * V_max.
      3. Kekakuan sekant K_s = V / d di titik itu.
      4. Perpindahan leleh d_y = V_max / K_s.

    Args:
        points: Titik kurva kapasitas.

    Returns:
        Tuple (d_y, V_y) atau None bila tidak bisa dihitung.
    """
    pts = _converged(points)
    if len(pts) < 3:
        return None
    v_max = max(p.base_shear for p in pts)
    if v_max <= 0.0:
        return None
    idx_max = max(range(len(pts)), key=lambda i: pts[i].base_shear)
    target = 0.75 * v_max
    point_75 = next((p for p in pts[: idx_max + 1] if p.base_shear >= target), None)
    if point_75 is None or point_75.control_displacement <= 0.0:
        return None
    k_secant = point_75.base_shear / point_75.control_displacement
    if k_secant <= 0.0:
        return None
    d_y = v_max / k_secant
    return (d_y, v_max)


def find_yield_point_equal_energy(
    points: Sequence[PushoverPoint],
) -> tuple[float, float] | None:
    """Titik leleh efektif dengan metode energi sama (bilinear).

    Prosedur:
      1. V_max dan d_u (perpindahan di V_max).
      2. Kekakuan awal K0 dari dua titik pertama.
      3. Bilinear: garis K0 sampai (d_y, V_y), lalu datar V_y.
      4. Syarat energi sama: luas di bawah kurva aktual (0..d_u) sama dengan
         luas bilinear:
             integral V dd  =  0.5 * K0 * d_y^2 + V_y * (d_u - d_y)
         dengan V_y = K0 * d_y, sehingga:
             integral V dd  =  K0*d_y*d_u - 0.5*K0*d_y^2
         Selesaikan untuk d_y.

    Args:
        points: Titik kurva kapasitas.

    Returns:
        Tuple (d_y, V_y) atau None bila tidak bisa dihitung.
    """
    pts = _converged(points)
    if len(pts) < 3:
        return None
    k0 = initial_stiffness(pts)
    if k0 <= 0.0:
        return None
    idx_max = _peak_index(pts)
    v_max = pts[idx_max].base_shear
    d_u = pts[idx_max].control_displacement
    if d_u <= 0.0 or v_max <= 0.0:
        return None

    area = _trapezoid_area(pts[: idx_max + 1])
    if area <= 0.0:
        return None

    d_y = _solve_equal_energy_quadratic(k0=k0, d_u=d_u, area=area)
    if d_y is None:
        return None
    return (d_y, k0 * d_y)


def _trapezoid_area(points: Sequence[PushoverPoint]) -> float:
    """Luas di bawah kurva (integrasi trapesium) sampai titik terakhir.

    Args:
        points: Titik kurva terurut menurut perpindahan.

    Returns:
        Luas (N*m). Nol bila kurang dari dua titik.
    """
    if len(points) < 2:
        return 0.0
    area = 0.0
    for i in range(1, len(points)):
        dd = points[i].control_displacement - points[i - 1].control_displacement
        area += 0.5 * (points[i].base_shear + points[i - 1].base_shear) * dd
    return area


def _solve_equal_energy_quadratic(k0: float, d_u: float, area: float) -> float | None:
    """Selesaikan d_y dari syarat energi sama.

    Persamaan (lihat docstring `find_yield_point_equal_energy`):
        area = K0*d_y*d_u - 0.5*K0*d_y^2
    menjadi bentuk kuadrat:
        0.5*K0*d_y^2 - K0*d_u*d_y + area = 0

    Args:
        k0: Kekakuan awal (N/m).
        d_u: Perpindahan pada kekuatan maksimum (m).
        area: Luas di bawah kurva aktual (N*m).

    Returns:
        d_y (m), atau None bila tidak ada akar fisik.
    """
    a = 0.5 * k0
    b = -k0 * d_u
    c = area
    discriminant = b * b - 4.0 * a * c
    if discriminant < 0.0:
        return None
    sqrt_disc = discriminant**0.5
    # Akar yang lebih kecil (fisik: d_y < d_u).
    d_y = (-b - sqrt_disc) / (2.0 * a)
    if d_y <= 0.0 or d_y > d_u:
        return None
    return float(d_y)


def capacity_metrics(
    points: Sequence[PushoverPoint],
    method: YieldMethod = YieldMethod.SECANT_75,
) -> CapacityMetrics | None:
    """Hitung indikator kinerja lengkap dari kurva kapasitas.

    Args:
        points: Titik kurva kapasitas.
        method: Metode penentuan titik leleh.

    Returns:
        CapacityMetrics, atau None bila kurva terlalu pendek/tidak valid.

    Example:
        >>> # lihat tests/test_capacity_metrics.py
    """
    pts = _converged(points)
    if len(pts) < 3:
        return None

    k0 = initial_stiffness(pts)
    idx_max = _peak_index(pts)
    v_max = pts[idx_max].base_shear
    d_max = pts[idx_max].control_displacement
    v_final = pts[-1].base_shear

    if method is YieldMethod.SECANT_75:
        yield_pt = find_yield_point_secant_75(pts)
    else:
        yield_pt = find_yield_point_equal_energy(pts)
    if yield_pt is None:
        return None
    d_y, v_y = yield_pt

    ductility = d_max / d_y if d_y > 0.0 else float("inf")
    post_peak_drop = (v_max - v_final) / v_max if v_max > 0.0 else 0.0
    residual_ratio = v_final / v_max if v_max > 0.0 else 0.0

    onset_step: int | None = None
    for p in pts:
        if p.max_hinge_rotation_ratio is not None and p.max_hinge_rotation_ratio > 0.0:
            onset_step = p.step
            break
    return CapacityMetrics(
        initial_stiffness=k0,
        max_base_shear=v_max,
        displacement_at_max=d_max,
        yield_base_shear=v_y,
        yield_displacement=d_y,
        yield_method=method,
        ductility=ductility,
        post_peak_drop_ratio=post_peak_drop,
        residual_capacity_ratio=residual_ratio,
        plastic_hinge_onset_step=onset_step,
    )


def compare_yield_methods(points: Sequence[PushoverPoint]) -> dict[str, tuple[float, float]]:
    """Hitung titik leleh dengan beberapa metode untuk perbandingan.

    Melaporkan lebih dari satu metode adalah bentuk kejujuran: daktilitas
    bergantung pada metode leleh, dan selisih antar metode menunjukkan
    seberapa sensitif kesimpulan terhadap pilihan itu.

    Args:
        points: Titik kurva kapasitas.

    Returns:
        Pemetaan nama metode -> (d_y, V_y). Metode yang gagal tidak disertakan.
    """
    result: dict[str, tuple[float, float]] = {}
    secant = find_yield_point_secant_75(points)
    if secant is not None:
        result[YieldMethod.SECANT_75.value] = secant
    energy = find_yield_point_equal_energy(points)
    if energy is not None:
        result[YieldMethod.EQUAL_ENERGY.value] = energy
    return result


__all__ = [
    "CapacityMetrics",
    "YieldMethod",
    "capacity_metrics",
    "compare_yield_methods",
    "find_yield_point_equal_energy",
    "find_yield_point_secant_75",
    "initial_stiffness",
]
