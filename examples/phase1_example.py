"""Contoh bangunan untuk Fase 1.

PERINGATAN NILAI PARAMETER
==========================
Angka di file ini adalah ANGKA CONTOH yang sengaja dipilih agar simulasi
berjalan dan hasilnya masuk akal secara orde besaran. Angka-angka ini BUKAN
rekomendasi desain. Setiap nilai diberi komentar apa yang harus diperiksa.

Bangunan contoh:
  - 2 bentang x 3 lantai, lebar bentang 6 m, tinggi lantai 3,5 m
  - Rangka baja sederhana, profil persegi ekuivalen 0,3 x 0,5 m
  - Beban gravitasi: 25 kN/m pada balok (mewakili beban mati + hidup tipikal
    pelat lantai; PERLU VERIFIKASI dengan SNI 1727 untuk bangunan Anda)
  - Gempa: parameter contoh, bukan peta gempa Indonesia
"""

from __future__ import annotations

from structcollapse.core.material import ElasticMaterial, RectangularSection
from structcollapse.loads.gravity import (
    DistributedLoad,
    GravityLoadCase,
    compute_story_weights,
    gravity_load_vector,
    gravity_weights_from_load_vector,
)
from structcollapse.loads.seismic import (
    SeismicParameters,
    equivalent_static_lateral_forces,
    story_forces_to_nodal,
)
from structcollapse.model.generator import FrameGeneratorConfig, generate_frame2d
from structcollapse.model.frame2d import Frame2DModel

# --- Isi bangunan contoh -------------------------------------------------- #
N_BAYS: int = 2
N_STORIES: int = 3
BAY_WIDTH_M: float = 6.0
STORY_HEIGHT_M: float = 3.5

# Beban merata pada semua balok (N/m). 25 kN/m kira-kira setara pelat beton
# 120 mm (0.12 * 24 kN/m^3 * 6 m = 17,3 kN/m) ditambah finishing dan beban
# hidup. PERLU VERIFIKASI: hitung ulang dari SNI 1727 (beban mati & hidup)
# untuk fungsi bangunan Anda.
UNIFORM_BEAM_LOAD_N_PER_M: float = 25.0e3


def steel_material_example() -> ElasticMaterial:
    """Material baja contoh: E = 200 GPa, nu = 0.30, rho = 7850 kg/m^3.

    Nilai-nilai ini adalah nilai nominal baja struktural yang lazim.
    PERLU VERIFIKASI: gunakan nilai dari sertifikat material atau standar
    produk untuk pekerjaan nyata.
    """
    return ElasticMaterial(
        name="Baja struktural (nilai contoh)",
        elastic_modulus=200.0e9,
        poisson_ratio=0.30,
        density=7850.0,
    )


def example_section() -> RectangularSection:
    """Penampang persegi ekuivalen 0,30 m x 0,50 m.

    Ini penampang GANTI untuk profil baja, hanya supaya contoh sederhana.
    Untuk pekerjaan nyata, ganti dengan properti penampang yang sebenarnya
    (mis. dari tabel profil WF).
    """
    return RectangularSection(width=0.30, depth=0.50)


def build_example_model() -> Frame2DModel:
    """Bangkitkan model bangunan contoh."""
    config = FrameGeneratorConfig(
        n_bays=N_BAYS,
        n_stories=N_STORIES,
        bay_width=BAY_WIDTH_M,
        story_height=STORY_HEIGHT_M,
        support_type="fixed",
        name="Contoh: Rangka Baja 2 Bentang x 3 Lantai",
    )
    return generate_frame2d(config, steel_material_example(), example_section())


def example_gravity_load(model: Frame2DModel) -> GravityLoadCase:
    """Kasus beban gravitasi contoh: beban merata pada semua balok."""
    distributed = [
        DistributedLoad(element_tag=tag, w_y=-UNIFORM_BEAM_LOAD_N_PER_M)
        for tag in model.beam_tags()
        # Balok di lantai dasar (pengikat pondasi) tidak dibebani.
        if model.get_node(model.get_element(tag).node_i).y > model.base_level + 1.0e-6
    ]
    return GravityLoadCase(name="GRAVITASI (D+L contoh)", distributed_loads=distributed)


def example_seismic_parameters() -> SeismicParameters:
    """Parameter gempa CONTOH untuk uji program (BUKAN untuk desain).

    Semua angka di sini adalah angka mainan yang dipilih agar program
    berjalan. Nilai sebenarnya harus diambil dari SNI 1726 edisi terbaru
    dan peta gempa Indonesia untuk lokasi proyek:
      - Sds, Sd1 : dari peta + faktor situs Fa, Fv
      - R, Ie    : dari tabel sistem penahan gempa & kategori risiko
      - Ct, x    : dari tabel koefisien periode aproksimasi
      - TL       : dari peta periode panjang
    """
    return SeismicParameters(
        sds=0.60,          # PERLU VERIFIKASI: peta gempa SNI 1726
        sd1=0.30,          # PERLU VERIFIKASI: peta gempa SNI 1726
        r_factor=8.0,      # PERLU VERIFIKASI: tabel R untuk sistem SRPM baja
        importance_factor=1.0,  # PERLU VERIFIKASI: kategori risiko
        ct=0.0724,         # PERLU VERIFIKASI: tabel Ct untuk SRPM baja
        x_exponent=0.8,    # PERLU VERIFIKASI: tabel x untuk SRPM baja
        tl=8.0,            # PERLU VERIFIKASI: peta TL
    )


def build_example_load_vectors(
    model: Frame2DModel,
) -> tuple[
    dict[int, tuple[float, float, float]],
    dict[int, tuple[float, float, float]],
    float,
    float,
]:
    """Siapkan vektor beban gravitasi dan gempa untuk model contoh.

    Returns:
        Tuple (vektor_beban_gravitasi, vektor_gaya_gempa, gaya_geser_dasar_N,
        periode_s).
    """
    load_case = example_gravity_load(model)
    gravity_vector = gravity_load_vector(model, load_case)

    weights_per_node = gravity_weights_from_load_vector(gravity_vector)
    story_weights = compute_story_weights(
        model,
        weights_per_node,
        live_load_tributary_N=None,
        live_mass_fraction=0.0,  # PERLU VERIFIKASI: faktor beban hidup utk massa
    )

    distribution = equivalent_static_lateral_forces(
        example_seismic_parameters(),
        story_weights,
        base_level=model.base_level,
        top_level=model.top_level,
    )

    nodes_by_level: dict[float, list[int]] = {}
    for level in {round(lv, 6) for lv in model.stories}:
        nodes_by_level[level] = model.nodes_at_level(level)

    seismic_vector = story_forces_to_nodal(distribution, nodes_by_level)
    return gravity_vector, seismic_vector, distribution.base_shear_N, distribution.period_s
