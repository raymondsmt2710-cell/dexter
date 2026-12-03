"""Contoh rangka 3D elastis untuk Fase 4A.

PERINGATAN NILAI PARAMETER
==========================
Semua angka di file ini adalah ANGKA CONTOH agar program berjalan dan hasilnya
masuk akal secara orde besaran. Angka-angka ini BUKAN rekomendasi desain.

Bangunan contoh:
  - 2 bentang arah X, 1 bentang arah Z, 2 lantai
  - Lebar bentang 6 m (X) dan 5 m (Z), tinggi lantai 3,5 m
  - Penampang persegi ekuivalen 0,30 m x 0,50 m
  - Material baja nominal E = 200 GPa, nu = 0,30
  - Beban gravitasi contoh 20 kN per node lantai
  - Beban lateral contoh 15 kN di satu node atap

Yang BELUM ada di Fase 4A: fiber section, nonlinearitas, P-Delta, diafragma
pelat, beban terbagi, dan analisis kolom hilang 3D. Baca
``docs/PHASE4A_LIMITATIONS.md`` sebelum memakai hasil.
"""

from __future__ import annotations

from structcollapse import DISCLAIMER_ID
from structcollapse.core.material import ElasticMaterial, RectangularSection
from structcollapse.engine.frame3d_solver import Frame3DSolver
from structcollapse.model.frame3d import Frame3DModel
from structcollapse.model.generator3d import Frame3DGeneratorConfig, generate_frame3d

# --- Geometri bangunan contoh --------------------------------------------- #
N_BAYS_X: int = 2
N_BAYS_Z: int = 1
N_STORIES: int = 2
BAY_WIDTH_X_M: float = 6.0
BAY_WIDTH_Z_M: float = 5.0
STORY_HEIGHT_M: float = 3.5

# Beban contoh per node lantai (N). PERLU VERIFIKASI: hitung dari SNI 1727
# (beban mati + hidup) dan luas tributari node untuk proyek nyata.
GRAVITY_PER_FLOOR_NODE_N: float = 20.0e3

# Beban lateral contoh di satu node atap (N). PERLU VERIFIKASI: hitung dari
# SNI 1726 / ASCE 7 untuk lokasi dan sistem struktur proyek nyata.
LATERAL_TOP_N: float = 15.0e3


def example_material() -> ElasticMaterial:
    """Material contoh: baja nominal E = 200 GPa, nu = 0,30, rho = 7850 kg/m^3.

    PERLU VERIFIKASI: gunakan nilai dari sertifikat material untuk pekerjaan
    nyata.
    """
    return ElasticMaterial(
        name="Material contoh (E baja nominal)",
        elastic_modulus=200.0e9,
        poisson_ratio=0.30,
        density=7850.0,
    )


def example_section() -> RectangularSection:
    """Penampang persegi ekuivalen 0,30 m x 0,50 m (angka contoh).

    ``inertia_z`` memakai kedalaman 0,50 m; ``inertia_y`` memakai lebar
    0,30 m. PERLU VERIFIKASI: properti penampang nyata (mis. profil baja)
    untuk desain sesungguhnya.
    """
    return RectangularSection(width=0.30, depth=0.50)


def build_example_model() -> Frame3DModel:
    """Bangkitkan model rangka 3D contoh."""
    config = Frame3DGeneratorConfig(
        n_bays_x=N_BAYS_X,
        n_bays_z=N_BAYS_Z,
        n_stories=N_STORIES,
        bay_width_x=BAY_WIDTH_X_M,
        bay_width_z=BAY_WIDTH_Z_M,
        story_height=STORY_HEIGHT_M,
        support_type="fixed",
        name="Contoh: Rangka 3D 2x1 Bentang, 2 Lantai",
    )
    return generate_frame3d(config, example_material(), example_section())


def example_gravity_loads(
    model: Frame3DModel,
) -> dict[int, tuple[float, float, float, float, float, float]]:
    """Beban gravitasi contoh di semua node di atas dasar."""
    base = model.base_level
    return {
        node.tag: (0.0, -GRAVITY_PER_FLOOR_NODE_N, 0.0, 0.0, 0.0, 0.0)
        for node in model.nodes
        if node.y > base + 1.0e-6
    }


def example_lateral_loads(
    model: Frame3DModel,
) -> dict[int, tuple[float, float, float, float, float, float]]:
    """Beban lateral contoh di satu node atap (arah X positif)."""
    top_node = model.nodes_at_level(model.top_level)[0]
    return {top_node: (LATERAL_TOP_N, 0.0, 0.0, 0.0, 0.0, 0.0)}


def main() -> int:
    """Jalankan contoh dan cetak ringkasan hasil.

    Returns:
        0 bila analisis berhasil.
    """
    model = build_example_model()
    solver = Frame3DSolver(model)
    result = solver.run_lateral(example_gravity_loads(model), example_lateral_loads(model))

    print("=" * 74)
    print("CONTOH RANGKA 3D ELASTIS — FASE 4A")
    print("=" * 74)
    for key, value in model.summary().items():
        print(f"{key:22s}: {value}")

    print("-" * 74)
    print("Perpindahan node atap (m dan rad):")
    for tag in model.nodes_at_level(model.top_level):
        ux, uy, uz, rx, ry, rz = result.displacements_by_node[tag]
        print(
            f"  node {tag:3d}: UX={ux:+.6e}  UY={uy:+.6e}  UZ={uz:+.6e}  "
            f"RX={rx:+.6e}  RY={ry:+.6e}  RZ={rz:+.6e}"
        )

    print("-" * 74)
    print("Reaksi tumpuan (N dan N*m):")
    total = [0.0] * 6
    for tag in model.base_nodes:
        reaction = result.reactions_by_node[tag]
        for index, value in enumerate(reaction):
            total[index] += value
        print(
            f"  node {tag:3d}: FX={reaction[0]:+.6e}  FY={reaction[1]:+.6e}  "
            f"FZ={reaction[2]:+.6e}  MX={reaction[3]:+.6e}  "
            f"MY={reaction[4]:+.6e}  MZ={reaction[5]:+.6e}"
        )
    print(
        f"  TOTAL      : FX={total[0]:+.6e}  FY={total[1]:+.6e}  "
        f"FZ={total[2]:+.6e}  MX={total[3]:+.6e}  "
        f"MY={total[4]:+.6e}  MZ={total[5]:+.6e}"
    )

    print("-" * 74)
    print("Catatan: hasil adalah total gravitasi + lateral, elastis linier.")
    print("Hasil ini BUKAN bukti bangunan aman dan BUKAN desain.")
    print(DISCLAIMER_ID)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
