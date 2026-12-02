"""Penampang plastis: properti penampang untuk analisis nonlinear.

Apa yang dilakukan modul ini
============================
Menghitung properti penampang yang dibutuhkan untuk analisis nonlinear
dengan sendi plastis:
  - Luas A, momen inersia I
  - Modulus penampang elastis S = b*h^2/6
  - Momen leleh My = S * fy  (untuk penampang persegi, tanpa aksial)
  - Modulus plastis Z = b*h^2/4
  - Momen plastis Mp = Z * fy
  - Kurvatur leleh phi_y = My / (E*I)

TEORI PUBLIK YANG DIPAKAI
=========================
Semua rumus di bawah adalah mekanika bahan standar untuk penampang persegi
empat (lihat Gere & Goodno, "Mechanics of Materials", bab lentur; atau
Setiawan, "Analisis Struktur Beton Bertulang"). Tidak ada yang disalin dari
program komersial.

  S = I / c = (b*h^3/12) / (h/2) = b*h^2 / 6
  Z = A_tekan * y_bar_tekan + A_tarik * y_bar_tarik
    = 2 * (b*h/2 * h/4) = b*h^2 / 4         (penampang persegi)
  My = S * fy
  Mp = Z * fy
  Mp / My = Z / S = 1.5                   (faktor bentuk penampang persegi)

PENTING - KETERBATASAN YANG DIAKUI
==================================
1. Rumus ini mengabaikan gaya aksial. Untuk kolom dengan aksial besar,
   momen leleh turun (interaksi M-P). Pada Fase 1 kita mendeteksi kondisi
   itu dan memperingatkan, tetapi belum mengoreksi My. Koreksi interaksi
   M-P masuk Fase 4 (fiber section dengan diagram interaksi).
   PERLU VERIFIKASI: untuk kolom dengan aksial > 0.2 * fy * A, hasil
   Fase 1 KURANG KONSERVATIF.
2. Untuk beton bertulang, "fy" di sini adalah tegangan leleh ekuivalen,
   bukan fy baja tulangan. Lebih baik gunakan `reinforced_concrete_moment_capacity`
   (belum diimplementasikan - Fase 4).
"""

from __future__ import annotations

from dataclasses import dataclass

from structcollapse.core.material import RectangularSection


@dataclass(frozen=True)
class PlasticSectionProperties:
    """Properti penampang dan titik leleh untuk model sendi plastis.

    Attributes:
        area: Luas penampang A (m^2).
        inertia: Momen inersia I (m^4).
        elastic_modulus: Modulus elastisitas E (Pa).
        yield_stress: Tegangan leleh fy (Pa). Untuk baja, ini fy material.
            Untuk pendekatan beton bertulang, lihat catatan modul.
        elastic_section_modulus: Modulus penampang elastis S (m^3).
        plastic_section_modulus: Modulus penampang plastis Z (m^3).
        yield_moment: Momen leleh My = S * fy (N*m).
        plastic_moment: Momen plastis Mp = Z * fy (N*m).
        yield_curvature: Kurvatur leleh phi_y = My / (E*I) (1/m).
    """

    area: float
    inertia: float
    elastic_modulus: float
    yield_stress: float
    elastic_section_modulus: float
    plastic_section_modulus: float
    yield_moment: float
    plastic_moment: float
    yield_curvature: float

    @property
    def shape_factor(self) -> float:
        """Faktor bentuk Z/S. 1.5 untuk persegi, ~1.7 untuk I-beam, ~1.12 lingkaran."""
        if self.elastic_section_modulus <= 0.0:
            return 0.0
        return self.plastic_section_modulus / self.elastic_section_modulus

    @property
    def flexural_rigidity(self) -> float:
        """Kekakuan lentur E*I (N*m^2)."""
        return self.elastic_modulus * self.inertia

    @property
    def axial_rigidity(self) -> float:
        """Kekakuan aksial E*A (N)."""
        return self.elastic_modulus * self.area

    @property
    def yield_rotation(self) -> float:
        """Rotasi leleh untuk sendi plastis dengan panjang lp (rad).

        Rotasi leleh yang terkonsentrasi di sendi plastis sepanjang lp
        adalah theta_y = phi_y * lp. Nilai ini dipakai sebagai skala
        rotasi pada material hinge.

        Args:
            Tidak ada; gunakan `yield_rotation_for_hinge`.

        PERLU VERIFIKASI: definisi theta_y bergantung implementasi sendi
        plastis. Lihat Scott & Fenves (2006) untuk integrasi sendi plastis.
        """
        return self.yield_curvature

    def yield_rotation_for_hinge(self, plastic_hinge_length: float) -> float:
        """Rotasi leleh terkonsentrasi di sendi plastis (rad).

        theta_y = phi_y * lp

        Args:
            plastic_hinge_length: Panjang sendi plastis lp (m).

        Returns:
            Rotasi leleh (rad).
        """
        if plastic_hinge_length <= 0.0:
            raise ValueError("plastic_hinge_length harus > 0")
        return self.yield_curvature * plastic_hinge_length


def rectangular_section_properties(
    section: RectangularSection,
    elastic_modulus: float,
    yield_stress: float,
) -> PlasticSectionProperties:
    """Hitung properti penampang persegi untuk analisis sendi plastis.

    Args:
        section: Penampang persegi (lebar b, tinggi h).
        elastic_modulus: Modulus elastisitas E (Pa).
        yield_stress: Tegangan leleh fy (Pa).

    Returns:
        PlasticSectionProperties lengkap.

    Raises:
        ValueError: Bila modulus atau tegangan leleh tidak positif.

    Example:
        >>> from structcollapse.core.material import RectangularSection
        >>> props = rectangular_section_properties(RectangularSection(0.3, 0.5), 200e9, 240e6)
        >>> round(props.yield_moment / 1000)   # dalam kN*m
        3000
        >>> round(props.shape_factor, 2)
        1.5
    """
    if elastic_modulus <= 0.0:
        raise ValueError("elastic_modulus harus > 0")
    if yield_stress <= 0.0:
        raise ValueError("yield_stress harus > 0")

    b = section.width
    h = section.depth
    area = section.area
    inertia = section.inertia

    elastic_modulus_section = b * h**2 / 6.0
    plastic_modulus = b * h**2 / 4.0
    yield_moment = elastic_modulus_section * yield_stress
    plastic_moment = plastic_modulus * yield_stress
    yield_curvature = yield_moment / (elastic_modulus * inertia)

    return PlasticSectionProperties(
        area=area,
        inertia=inertia,
        elastic_modulus=elastic_modulus,
        yield_stress=yield_stress,
        elastic_section_modulus=elastic_modulus_section,
        plastic_section_modulus=plastic_modulus,
        yield_moment=yield_moment,
        plastic_moment=plastic_moment,
        yield_curvature=yield_curvature,
    )


def equivalent_yield_stress_from_moment(
    section: RectangularSection,
    target_yield_moment: float,
) -> float:
    """Tegangan leleh ekuivalen yang menghasilkan momen leleh tertentu.

    Ini memungkinkan pengguna memasukkan KAPASITAS MOMEN yang mereka ketahui
    (mis. dari hasil analisis penampang beton, atau dari tabel profil)
    tanpa harus memetakan ke tegangan leleh. Lebih jujur daripada memaksa
    pengguna menebak "fy ekuivalen" untuk beton.

    Args:
        section: Penampang persegi.
        target_yield_moment: Momen leleh yang diinginkan My (N*m).

    Returns:
        Tegangan leleh ekuivalen (Pa) sehingga S * fy_equiv = My.

    Example:
        >>> from structcollapse.core.material import RectangularSection
        >>> fy = equivalent_yield_stress_from_moment(RectangularSection(0.3, 0.5), 120e3)
        >>> round(fy / 1e6, 2)   # MPa
        9.6
    """
    if target_yield_moment <= 0.0:
        raise ValueError("target_yield_moment harus > 0")
    elastic_section = section.width * section.depth**2 / 6.0
    return target_yield_moment / elastic_section


def plastic_hinge_length_estimate(depth: float, length: float) -> float:
    """Perkiraan panjang sendi plastis lp (m).

    Rumus yang dipakai luas dalam literatur (PERLU VERIFIKASI terhadap
    sumber yang akan dikutip di laporan Anda):

        lp = 0.08 * L + 0.022 * h * fy / sqrt(fy)   [Paulay & Priestley, 1992]

    Bentuk yang lebih umum dipakai pada analisis pushover untuk elemen
    rangka adalah:

        lp = 0.5 * h                     (Priestley & Park, 1987 - sederhana)
        lp = 0.08*L + 0.022*d_b*fy       (Paulay & Priestley, 1992)

    Di sini kita memakai heuristik sederhana dan KONSERVATIF yang tidak
    bergantung mutu material (karena fy tidak selalu diketahui saat ini):

        lp = min(0.5 * h, 0.1 * L)

    Ini hanya perkiraan untuk lokalisasi plastisitas. Untuk pekerjaan nyata,
    gunakan rumus empiris yang sesuai tipe struktur & verifikasi terhadap
    pengujian.

    PENTING: panjang sendi plastis memengaruhi DUKTILITAS yang dapat
    diprediksi, bukan kekuatan awal. Kekuatan (My, Mp) tetap teoretis.

    Args:
        depth: Tinggi penampang h (m).
        length: Panjang elemen L (m).

    Returns:
        Panjang sendi plastis lp (m).
    """
    if depth <= 0.0 or length <= 0.0:
        raise ValueError("depth dan length harus > 0")
    return min(0.5 * depth, 0.1 * length)


__all__ = [
    "PlasticSectionProperties",
    "equivalent_yield_stress_from_moment",
    "plastic_hinge_length_estimate",
    "rectangular_section_properties",
]
