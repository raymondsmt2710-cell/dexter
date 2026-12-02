"""Model bangunan contoh untuk pengujian dan demonstrasi.

Semua nilai di sini adalah ANGKA UJI yang dipilih agar mudah dihitung
manual, BUKAN rekomendasi desain. Setiap nilai diberi komentar asal/cek.
"""

from __future__ import annotations

from structcollapse.core.geometry import FrameElement, Node
from structcollapse.core.material import ElasticMaterial, RectangularSection
from structcollapse.model.frame2d import Frame2DModel

# ---------------------------------------------------------------------- #
# Kasus 1: balok sederhana satu bentang (untuk verifikasi analitik)
# ---------------------------------------------------------------------- #
# Balok jepit-jepit? Bukan: kita pakai balok dengan ujung SENDI-SENDI pada
# arah rotasi agar momen tengah bentang mudah dihitung manual.
#   q = 10.000 N/m, L = 6 m  ->  M_mid = qL^2/8 = 45.000 N*m, V = 30.000 N
SIMPLE_BEAM_Q: float = 10_000.0
SIMPLE_BEAM_L: float = 6.0


def simple_beam_material() -> ElasticMaterial:
    """Material uji: E = 200 GPa, nu = 0.3, rho = 7850 kg/m^3 (nilai baja nominal)."""
    return ElasticMaterial(
        name="Uji baja", elastic_modulus=200.0e9, poisson_ratio=0.3, density=7850.0
    )


def simple_beam_section() -> RectangularSection:
    """Penampang uji: 200 mm x 400 mm."""
    return RectangularSection(width=0.2, depth=0.4)


def simple_supported_beam() -> Frame2DModel:
    """Balok sederhana 2 node, 1 elemen, tumpuan sendi-sendi.

    Node 1 di (0, 0) dengan tumpuan sendi (UX, UY ditahan).
    Node 2 di (6, 0) dengan tumpuan rol (UY ditahan).
    Model seperti ini adalah struktur STABIL karena elemen balok memberi
    kekakuan rotasi; satu ujung sendi dan satu ujung rol mencegah goyangan
    horizontal.

    Catatan: `Frame2DModel.validate` mensyaratkan minimal ada tumpuan UX.
    Model ini memenuhi syarat itu di node 1.
    """
    nodes = [Node(1, 0.0, 0.0), Node(2, SIMPLE_BEAM_L, 0.0)]
    elements = [FrameElement(tag=1, node_i=1, node_j=2, element_type="beam")]
    supports = {
        1: (True, True, False),  # sendi
        2: (False, True, False),  # rol (UY saja)
    }
    return Frame2DModel(
        nodes=nodes,
        elements=elements,
        material=simple_beam_material(),
        section=simple_beam_section(),
        supports=supports,
        name="Uji: balok sederhana 6 m",
        story_height=SIMPLE_BEAM_L,
    )


# ---------------------------------------------------------------------- #
# Kasus 2: kolom tunggal dengan beban aksial (verifikasi tanda aksial)
# ---------------------------------------------------------------------- #
COLUMN_LENGTH: float = 3.0
COLUMN_AXIAL_LOAD: float = 500_000.0  # 500 kN tekan


def single_column() -> Frame2DModel:
    """Kolom vertikal 3 m dengan tumpuan jepit di dasar.

    Ujung atas diberi pengekang UX supaya stabil terhadap goyangan
    (cantilever sudah stabil, tetapi pengekang ini membuat beban aksial
    murni tanpa momen lentur yang mengganggu verifikasi).
    """
    nodes = [Node(1, 0.0, 0.0), Node(2, 0.0, COLUMN_LENGTH)]
    elements = [FrameElement(tag=1, node_i=1, node_j=2, element_type="column")]
    supports = {1: (True, True, True), 2: (True, False, False)}
    return Frame2DModel(
        nodes=nodes,
        elements=elements,
        material=simple_beam_material(),
        section=simple_beam_section(),
        supports=supports,
        name="Uji: kolom tunggal 3 m",
        story_height=COLUMN_LENGTH,
    )


# ---------------------------------------------------------------------- #
# Kasus 3: rangka 2 bentang x 2 lantai (integrasi)
# ---------------------------------------------------------------------- #
def two_bay_two_story_material() -> ElasticMaterial:
    """Material rangka uji (baja nominal)."""
    return ElasticMaterial(
        name="Uji baja", elastic_modulus=200.0e9, poisson_ratio=0.3, density=7850.0
    )


def two_bay_two_story_section() -> RectangularSection:
    """Penampang rangka uji 300 mm x 500 mm."""
    return RectangularSection(width=0.3, depth=0.5)
