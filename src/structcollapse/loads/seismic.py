"""Gempa: gaya lateral statik ekuivalen (equivalent static lateral force).

REFERENSI METODE (teori publik, bukan salinan teks standar)
===========================================================
Metode gaya lateral ekuivalen yang dipakai di sini adalah prosedur standar
yang dirumuskan di:
  - ASCE 7, "Minimum Design Loads and Associated Criteria for Buildings and
    Other Structures", Bab 12.8 (Equivalent Lateral Force Procedure).
  - SNI 1726, "Tata cara perencanaan ketahanan gempa untuk struktur bangunan
    gedung dan nongedung", pasal tentang analisis statik ekuivalen, yang
    mengadopsi kerangka ASCE 7.
  - FEMA P-750 / NEHRP Recommended Seismic Provisions (penjelasan pedagogis).

Rumus inti:
    V      = Cs * W                                    (gaya geser dasar)
    Cs     = Sds / (R / Ie)                            (koefisien respons)
    Cs_min = 0.044 * Sds * Ie              >= 0.01*W   (batas bawah, bila S1 < 0.2)
    Ta     = Ct * hn^x                                 (periode aproksimasi)
    Cs_max = Sd1 / (T * (R/Ie))    untuk T > TL: pakai Sd1*TL/T^2

    Distribusi vertikal (struktur beraturan):
        Cvx = wx * hx^k / sum(wi * hi^k)
        Fx  = Cvx * V
    dengan k = 1.0 untuk T <= 0.5 s, k = 1.0..2.0 interpolasi linier untuk
    0.5 < T < 2.5 s, dan k = 2.0 untuk T >= 2.5 s (ASCE 7 Tabel 12.8-2).

PENTING - SEMUA NILAI PARAMETER PETA (Sds, Sd1, Ct, x, R, Ie, TL) ADALAH
MASUKAN WAJIB DARI PENGGUNA dan HARUS diambil dari SNI 1726 edisi yang
berlaku beserta peta gempa Indonesia terkini. Kami TIDAK menyediakan nilai
bawaan peta gempa, karena salah mengarang nilai Sds akan menghasilkan
gaya gempa yang tidak aman. Setiap nilai di `SeismicParameters` diberi
komentar sumber apa yang harus dicek.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from math import isfinite

from structcollapse.core.units import GRAVITY
from structcollapse.loads.gravity import SeismicMass, StoryWeight


class SeismicParameterError(ValueError):
    """Dilempar bila parameter gempa tidak lengkap atau tidak fisik."""


@dataclass(frozen=True)
class SeismicParameters:
    """Parameter desain gempa untuk metode statik ekuivalen.

    Attributes:
        sds: Parameter spektrum respons percepatan pada periode pendek (g).
            PERLU VERIFIKASI: ambil dari peta gempa SNI 1726 terbaru untuk
            lokasi proyek, dikalikan faktor amplifikasi situs Fa.
        sd1: Parameter spektrum respons pada periode 1 detik (g).
            PERLU VERIFIKASI: sama, dengan faktor Fv.
        r_factor: Faktor modifikasi respons R. PERLU VERIFIKASI: tabel R
            bergantung sistem penahan gaya gempa (rangka momen beton,
            rangka baja, dinding geser, dst.) - lihat SNI 1726.
        importance_factor: Faktor keutamaan gempa Ie. PERLU VERIFIKASI:
            bergantung kategori risiko bangunan di SNI 1726.
        ct: Koefisien periode aproksimasi Ct. PERLU VERIFIKASI: bergantung
            tipe sistem struktur (SNI 1726 tabel koefisien Ct dan x).
        x_exponent: Eksponen x untuk Ta = Ct * hn^x. PERLU VERIFIKASI: idem.
        tl: Periode panjang transisi spektrum (s). PERLU VERIFIKASI: dari
            peta SNI 1726 untuk lokasi proyek.
        rho_redundancy: Faktor redundansi rho. Default 1.0 adalah pilihan
            KONSERVATIF (tanpa reduksi); bila ingin memakai rho < 1.0,
            periksa syarat redundansi SNI 1726.
        apply_minimum: Terapkan batas bawah Cs (0.044*Sds*Ie >= 0.01).
    """

    sds: float
    sd1: float
    r_factor: float
    importance_factor: float
    ct: float
    x_exponent: float
    tl: float = 8.0
    rho_redundancy: float = 1.0
    apply_minimum: bool = True

    def __post_init__(self) -> None:
        for field_name in ("sds", "sd1", "r_factor", "importance_factor", "ct", "x_exponent"):
            value = getattr(self, field_name)
            if not isfinite(value) or value <= 0.0:
                raise SeismicParameterError(
                    f"{field_name} harus berupa angka positif dan hingga; "
                    "lihat docstring SeismicParameters untuk sumber nilai yang benar"
                )
        if self.r_factor < 1.0:
            raise SeismicParameterError("r_factor harus >= 1.0")
        if self.importance_factor < 1.0:
            raise SeismicParameterError("importance_factor (Ie) harus >= 1.0")
        if self.tl <= 0.0:
            raise SeismicParameterError("tl harus > 0")
        if not (1.0 <= self.rho_redundancy <= 1.5):
            raise SeismicParameterError("rho_redundancy biasanya antara 1.0 dan 1.5")


@dataclass(frozen=True)
class LateralForceDistribution:
    """Hasil analisis statik ekuivalen gempa.

    Attributes:
        base_shear_N: Gaya geser dasar V (N).
        period_s: Periode aproksimasi Ta (s).
        cs: Koefisien respons seismik yang terpakai (setelah batas atas/bawah).
        cs_min: Batas bawah Cs yang dihitung.
        cs_max: Batas atas Cs yang dihitung (berbasis periode).
        story_forces_N: Gaya lateral per lantai (N), terurut dari bawah ke atas.
        story_levels_m: Elevasi lantai (m), sejajar dengan story_forces_N.
        k_exponent: Eksponen k yang dipakai dalam distribusi vertikal.
    """

    base_shear_N: float
    period_s: float
    cs: float
    cs_min: float
    cs_max: float
    story_forces_N: Sequence[float]
    story_levels_m: Sequence[float]
    k_exponent: float

    def total_force_N(self) -> float:
        """Jumlah gaya lateral seluruh lantai (harus sama dengan V)."""
        return float(sum(self.story_forces_N))


def approximate_period(hn: float, ct: float, x_exponent: float) -> float:
    """Periode fundamental aproksimasi Ta = Ct * hn^x (detik).

    Args:
        hn: Tinggi total bangunan dari dasar sampai atap (m).
        ct: Koefisien Ct (masukan pengguna dari standar).
        x_exponent: Eksponen x (masukan pengguna dari standar).

    Returns:
        Ta dalam detik.
    """
    if hn <= 0.0:
        raise SeismicParameterError("hn harus > 0")
    period: float = ct * hn**x_exponent
    return period


def k_distribution_exponent(period_s: float) -> float:
    """Eksponen k untuk distribusi gaya lateral vertikal (ASCE 7 Tabel 12.8-2).

    Aturan:
        T <= 0.5 s        -> k = 1.0
        0.5 < T < 2.5 s   -> k = 1.0 + (T - 0.5)   (interpolasi linier)
        T >= 2.5 s        -> k = 2.0

    Args:
        period_s: Periode fundamental (s).

    Returns:
        Nilai k.
    """
    if period_s <= 0.5:
        return 1.0
    if period_s >= 2.5:
        return 2.0
    return 1.0 + (period_s - 0.5)


def design_response_coefficient(
    params: SeismicParameters,
    period_s: float,
) -> tuple[float, float, float]:
    """Hitung koefisien respons seismik Cs beserta batas bawah dan atasnya.

    Rumus (ASCE 7 §12.8.1.1 / SNI 1726 pasal sejenis):
        Cs_calc = Sds / (R / Ie)
        Cs_max  = Sd1 / (T * (R / Ie))            untuk T <= TL
                = Sd1 * TL / (T^2 * (R / Ie))     untuk T >  TL
        Cs_min  = max(0.044 * Sds * Ie, 0.01)     (bila S1 < 0.2 g)

    Cs yang dipakai adalah nilai terkecil antara Cs_calc dan Cs_max, tetapi
    tidak kurang dari Cs_min.

    Args:
        params: Parameter desain gempa.
        period_s: Periode fundamental yang dipakai (harus > 0).

    Returns:
        Tuple (Cs_dipakai, Cs_min, Cs_max).
    """
    if period_s <= 0.0:
        raise SeismicParameterError("period_s harus > 0")

    r_over_ie = params.r_factor / params.importance_factor
    cs_calc = params.sds / r_over_ie

    if period_s <= params.tl:
        cs_max = params.sd1 / (period_s * r_over_ie)
    else:
        cs_max = params.sd1 * params.tl / (period_s**2 * r_over_ie)

    cs_min = max(0.044 * params.sds * params.importance_factor, 0.01)

    cs = min(cs_calc, cs_max)
    if params.apply_minimum:
        cs = max(cs, cs_min)
    return cs, cs_min, cs_max


def vertical_distribution(
    total_shear_N: float,
    story_weights: Sequence[StoryWeight],
    k_exponent: float,
    base_level: float,
) -> list[tuple[float, float]]:
    """Distribusikan gaya geser dasar ke tiap lantai (ASCE 7 §12.8.3).

    Fx = (wx * hx^k / sum(wi * hi^k)) * V

    dengan hx adalah tinggi lantai diukur dari dasar.

    Args:
        total_shear_N: Gaya geser dasar V (N).
        story_weights: Berat per lantai.
        k_exponent: Eksponen k.
        base_level: Elevasi dasar (m), supaya hx = level - base_level.

    Returns:
        Daftar (elevasi_m, gaya_N) terurut dari bawah ke atas.
    """
    if total_shear_N <= 0.0:
        raise SeismicParameterError("Gaya geser dasar harus > 0")
    if not story_weights:
        raise SeismicParameterError("Daftar berat lantai tidak boleh kosong")

    heavisides = []
    for sw in story_weights:
        hx = sw.level - base_level
        if hx <= 0.0:
            raise SeismicParameterError(f"Berat lantai pada elevasi {sw.level} tidak di atas dasar")
        heavisides.append(sw.weight_N * hx**k_exponent)

    denominator = sum(heavisides)
    if denominator <= 0.0:
        raise SeismicParameterError("Total wx*hx^k nol; periksa berat lantai")

    return [
        (sw.level, total_shear_N * value / denominator)
        for sw, value in zip(story_weights, heavisides, strict=True)
    ]


def equivalent_static_lateral_forces(
    params: SeismicParameters,
    story_weights: Sequence[StoryWeight],
    base_level: float,
    top_level: float,
    period_override_s: float | None = None,
) -> LateralForceDistribution:
    """Lengkapi prosedur gaya lateral ekuivalen dari awal sampai akhir.

    Langkah:
        1. hn = top_level - base_level
        2. Ta = Ct * hn^x  (atau pakai period_override_s bila diberikan)
        3. Cs = min(Sds/(R/Ie), Cs_max), tidak kurang dari Cs_min
        4. V  = Cs * W_total
        5. W_total = jumlah berat semua lantai
        6. Distribusi Fx dengan rumus ASCE 7 §12.8.3

    Args:
        params: Parameter desain gempa.
        story_weights: Berat seismik per lantai (tidak termasuk dasar).
        base_level: Elevasi dasar (m).
        top_level: Elevasi atap (m).
        period_override_s: Bila diisi, pakai periode ini alih-alih Ta
            (mis. hasil analisis modal pada Fase berikutnya). Nilai ini
            tetap harus diperiksa terhadap batas Cu*Ta dari standar.

    Returns:
        LateralForceDistribution lengkap.

    Example:
        >>> p = SeismicParameters(sds=0.6, sd1=0.3, r_factor=8.0,
        ...                       importance_factor=1.0, ct=0.0466, x_exponent=0.9)
        >>> w = [StoryWeight(3.5, 1.0e6), StoryWeight(7.0, 1.0e6)]
        >>> dist = equivalent_static_lateral_forces(p, w, 0.0, 7.0)
        >>> round(dist.total_force_N(), 1) == round(dist.base_shear_N, 1)
        True
    """
    if not story_weights:
        raise SeismicParameterError("Tidak ada berat lantai untuk analisis gempa")

    hn = top_level - base_level
    period = (
        period_override_s
        if period_override_s is not None
        else approximate_period(hn, params.ct, params.x_exponent)
    )
    if period <= 0.0:
        raise SeismicParameterError("Periode harus > 0")

    cs, cs_min, cs_max = design_response_coefficient(params, period)
    total_weight = sum(sw.weight_N for sw in story_weights)
    base_shear = cs * total_weight

    k = k_distribution_exponent(period)
    forces = vertical_distribution(base_shear, story_weights, k, base_level)

    return LateralForceDistribution(
        base_shear_N=base_shear,
        period_s=period,
        cs=cs,
        cs_min=cs_min,
        cs_max=cs_max,
        story_forces_N=[f for _lv, f in forces],
        story_levels_m=[lv for lv, _f in forces],
        k_exponent=k,
    )


def story_forces_to_nodal(
    distribution: LateralForceDistribution,
    node_tags_by_level: dict[float, Sequence[int]],
) -> dict[int, tuple[float, float, float]]:
    """Bagi gaya lateral lantai secara merata ke node-node pada elevasi itu.

    Asumsi: diaphragm lantai kaku dan massa terbagi rata antar grid. Ini
    tepat untuk bangunan beraturan dengan denah simetris. Untuk denah tidak
    beraturan (pusat massa berbeda dari pusat kekakuan), dibutuhkan analisis
    3D dengan eksentrisitas - masuk Fase 6.

    Args:
        distribution: Hasil analisis statik ekuivalen.
        node_tags_by_level: Pemetaan elevasi (dibulatkan 6 desimal) -> tag node.

    Returns:
        Pemetaan node_tag -> (fx, fy, mz) dalam N.
    """
    nodal: dict[int, tuple[float, float, float]] = {}
    for level, force in zip(distribution.story_levels_m, distribution.story_forces_N, strict=True):
        key = round(level, 6)
        tags = node_tags_by_level.get(key)
        if not tags:
            continue
        share = force / len(tags)
        for tag in tags:
            prev = nodal.get(tag, (0.0, 0.0, 0.0))
            nodal[tag] = (prev[0] + share, prev[1], prev[2])
    return nodal


__all__ = [
    "GRAVITY",
    "LateralForceDistribution",
    "SeismicMass",
    "SeismicParameterError",
    "SeismicParameters",
    "approximate_period",
    "design_response_coefficient",
    "equivalent_static_lateral_forces",
    "k_distribution_exponent",
    "story_forces_to_nodal",
    "vertical_distribution",
]
