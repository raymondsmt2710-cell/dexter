"""Material dan penampang untuk elemen rangka 2D.

PENTING - TENTANG NILAI PARAMETER
=================================
Modul ini TIDAK memberikan nilai material bawaan (default) untuk beton atau
baja, karena nilai yang benar bergantung pada mutu material nyata yang dipilih
insinyur. Semua nilai harus dimasukkan eksplisit oleh pengguna.

Rumus yang dipakai di sini (lihat docstring masing-masing fungsi) adalah teori
publik yang tercantum di literatur terbuka, bukan salinan tabel standar:
  - Modulus elastisitas beton normal: ACI 318 (buku teks, persamaan 19.2.2.1)
    dan dapat dikorelasikan ke SNI 2847 (keduanya memakai bentuk Ec = 4700*sqrt(fc')).
    PERLU VERIFIKASI: cek edisi SNI 2847 yang berlaku di proyek Anda, karena
    edisi baru memakai faktor pembobotan agregat (wc) yang berbeda.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import pi, sqrt, tanh
from typing import Literal


@dataclass(frozen=True)
class ElasticMaterial:
    """Material elastis linier isotropik.

    Attributes:
        name: Nama untuk pelaporan.
        elastic_modulus: Modulus elastisitas E, dalam pascal (N/m^2).
        poisson_ratio: Rasio Poisson nu (0.2 untuk beton retak ringan, 0.3 baja).
        density: Massa jenis rho, dalam kg/m^3. Dipakai untuk massa seismik.

    Catatan teknik:
        Elemen rangka 2D di StructCollapse memakai model elastis linier pada
        Fase 1. Model inelastis (fiber section, plastic hinge) baru masuk pada
        Fase 2 ketika kita butuh simulasi kegagalan.
    """

    name: str
    elastic_modulus: float
    poisson_ratio: float
    density: float

    def __post_init__(self) -> None:
        if self.elastic_modulus <= 0:
            raise ValueError("elastic_modulus harus > 0 (dalam pascal)")
        if not (-1.0 < self.poisson_ratio < 0.5):
            raise ValueError("poisson_ratio harus di antara -1 dan 0.5 untuk material stabil")
        if self.density <= 0:
            raise ValueError("density harus > 0 (kg/m^3)")


@dataclass(frozen=True)
class RectangularSection:
    """Penampang persegi empat untuk elemen balok/kolom 2D.

    Attributes:
        width: Lebar b (m), dimensi tegak lurus bidang rangka.
        depth: Tinggi/kedalaman h (m), dimensi dalam bidang rangka.
    """

    width: float
    depth: float

    def __post_init__(self) -> None:
        if self.width <= 0 or self.depth <= 0:
            raise ValueError("Dimensi penampang harus > 0")

    @property
    def area(self) -> float:
        """Luas penampang A = b * h (m^2)."""
        return self.width * self.depth

    @property
    def inertia_z(self) -> float:
        """Momen inersia terhadap sumbu lokal z (sumbu kuat): b * h^3 / 12.

        Untuk rangka 2D dalam bidang X-Y, lentur terjadi terhadap sumbu Z
        yang tegak lurus bidang. Ini adalah I lama dan tetap menjadi default.
        """
        return self.width * self.depth**3 / 12.0

    @property
    def inertia_y(self) -> float:
        """Momen inersia terhadap sumbu lokal y (sumbu lemah): h * b^3 / 12.

        Dipakai elemen rangka 3D saat lentur terjadi terhadap sumbu lemah.
        """
        return self.depth * self.width**3 / 12.0

    @property
    def inertia(self) -> float:
        """Alias ``inertia_z`` untuk menjaga kompatibilitas kode 2D."""
        return self.inertia_z

    @property
    def torsion_constant(self) -> float:
        """Konstanta torsi St. Venant untuk penampang persegi panjang (m^4).

        Untuk sisi ``A >= B``:

        ``J = (A B^3 / 3) * [1 - (192 B / (pi^5 A)) *
        sum_{n odd} tanh(n pi A / (2 B)) / n^5]``

        Referensi: Timoshenko & Goodier, *Theory of Elasticity*; Roark's
        *Formulas for Stress and Strain*, tabel torsi persegi panjang.

        PERLU VERIFIKASI: edisi dan notasi yang dipakai; nilai baku persegi
        adalah ``J ~= 0.1406 s^4`` dan dipakai sebagai pemeriksaan tes.
        """
        a = max(self.width, self.depth)
        b = min(self.width, self.depth)
        series = 0.0
        for n in range(1, 100, 2):
            series += tanh(n * pi * a / (2.0 * b)) / n**5
        return (a * b**3 / 3.0) * (1.0 - (192.0 * b / (pi**5 * a)) * series)


def concrete_elastic_modulus(fc_mpa: float, unit_weight_kg_m3: float = 2320.0) -> float:
    """Modulus elastisitas beton normal menurut bentuk ACI 318 19.2.2.1a.

    Ec = 0.043 * wc^1.5 * sqrt(fc')   [wc dalam kg/m^3, fc' dan Ec dalam MPa]

    Bentuk ini adalah teori publik yang dipakai luas; ia muncul di ACI 318
    dan edisi-editian SNI 2847 yang mengadopsinya. Fungsi ini disediakan
    sebagai ALAT BANTU, bukan rujukan wajib: insinyur boleh memasukkan Ec
    hasil uji langsung.

    Args:
        fc_mpa: Kuat tekan silinder beton fc', dalam MPa.
        unit_weight_kg_m3: Berat isi beton, default 2320 kg/m^3 (beton normal).

    Returns:
        Ec dalam pascal.

    PERLU VERIFIKASI: nilai 0,043 dan eksponen 1,5 berasal dari edisi ACI yang
    berlaku saat kode ditulis. Periksa edisi standar yang digunakan proyek Anda.
    """
    if fc_mpa <= 0:
        raise ValueError("fc' harus > 0")
    ec_mpa: float = 0.043 * (unit_weight_kg_m3**1.5) * sqrt(fc_mpa)
    return ec_mpa * 1.0e6


def steel_elastic_modulus() -> float:
    """Modulus elastisitas baja struktural E = 200 GPa.

    Nilai 200.000 MPa adalah nilai nominal yang dipakai luas dalam praktik baja
    struktural (mis. AISC Specification, SNI 1729). Baja ASTM A36, A572, dan
    BJ-37 di Indonesia umumnya memakai nilai ini.

    PERLU VERIFIKASI: nilai E boleh berbeda untuk baja tertentu; cek sertifikat
    material atau standar produk yang dipakai.
    """
    return 200.0e9


def circular_inertia(diameter: float) -> float:
    """Momen inersia penampang lingkaran: I = pi * d^4 / 64 (m^4)."""
    if diameter <= 0:
        raise ValueError("diameter harus > 0")
    return pi * diameter**4 / 64.0


FrameType = Literal["concrete", "steel"]
