"""Jembatan ke OpenSeesPy: membangun model untuk analisis linier DAN nonlinear.

LISENSI - BACA SEBELUM MEMAKAI
==============================
OpenSeesPy (dan OpenSees di bawahnya) TIDAK memakai lisensi open-source
OSI seperti MIT atau GPL. Teks `COPYRIGHT` dari repositori OpenSees
menyatakan bahwa The Regents of the University of California memberi izin
tanpa biaya hanya untuk:
  (a) penggunaan, reproduksi, dan distribusi oleh entitas pendidikan,
      penelitian, dan nirlaba UNTUK TUJUAN NON-KOMERSIAL saja; dan
  (b) penggunaan, reproduksi, dan modifikasi oleh entitas lain HANYA untuk
      kepentingan internal.
Untuk memasukkan perangkat lunak ini ke produk yang didistribusikan secara
komersial, izin harus diminta langsung ke UC Office of Technology Licensing.

Konsekuensi untuk proyek StructCollapse AI:
  - Untuk tugas kuliah, penelitian, dan prototipe internal: aman dipakai.
  - Untuk produk komersial yang dijual: HARUS minta lisensi komersial ke
    Universitas California, ATAU pakai mesin alternatif (lihat
    docs/LICENSES.md).
Karena itu, OpenSeesPy TIDAK dijadikan dependensi wajib: ia dipasang lewat
extra `pip install .[solver]` dan diimpor secara lazy di modul ini.

STRATEGI ELEMEN
===============
Dua jenis elemen didukung:

1. `elasticBeamColumn` (elastis linier)
   Signature 2D: element(tag, i, j, A, E, Iz, transfTag)
   Dipakai untuk analisis gravitasi dan verifikasi awal.

2. `forceBeamColumn` + `HingeRadau` (sendi plastis)
   Dipakai untuk pushover dan analisis nonlinear.
   Referensi: Scott, M.H. & Fenves, G.L. (2006), "Plastic Hinge Integration
   Methods for Force-Based Beam-Column Elements", J. Struct. Eng. 132(2).

   Section sendi = `Aggregator` berisi tiga uniaxialMaterial:
       P  -> Elastic(EA)
       Vy -> Elastic(GA_eff)
       Mz -> Hardening(EI, My, Hiso, Hkin)
   Section interior = `Elastic(E, A, I)`.

   CATATAN PENTING (temuan pengujian): `Aggregator` TIDAK menerima objek
   section lain, hanya pasangan (materialTag, dof). Kekakuan aksial dan
   geser HARUS lewat uniaxialMaterial juga. Bila tidak, muncul error
   "could not read matTag input".

SATUAN
======
Semua input ke OpenSees di sini sudah dalam SI (m, N, kg, s), dan OpenSees
tidak peduli satuan selama konsisten.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from structcollapse.core.geometry import FrameElement
from structcollapse.core.material import RectangularSection
from structcollapse.core.plastic_section import (
    PlasticSectionProperties,
    plastic_hinge_length_estimate,
    rectangular_section_properties,
)
from structcollapse.model.frame2d import Frame2DModel
from structcollapse.model.nonlinear import NonlinearModel, PlasticHingeConfig

# Tag yang dipakai di OpenSees. Diberi konstanta agar tidak bentrok.
_TRANSF_TAG: int = 1
_SECTION_ELASTIC: int = 1
_SECTION_HINGE: int = 2
_INTEGRATION_HINGE: int = 1
_MAT_HINGE_BASE: int = 1000
_MAT_AXIAL: int = 1001
_MAT_SHEAR: int = 1002


class SolverUnavailableError(RuntimeError):
    """Dilempar bila OpenSeesPy tidak terpasang atau gagal diimpor."""


class ModelBuildError(RuntimeError):
    """Dilempar bila model tidak bisa dibangun di OpenSees."""


def import_ops() -> Any:
    """Impor modul `openseespy.opensees` secara lazy.

    Returns:
        Modul openseespy.opensees.

    Raises:
        SolverUnavailableError: Bila paket tidak terpasang.
    """
    try:
        import openseespy.opensees as ops
    except Exception as exc:  # pragma: no cover - bergantung lingkungan
        raise SolverUnavailableError(
            "OpenSeesPy tidak tersedia. Pasang dengan: "
            "pip install .[solver]  (lihat docs/LICENSES.md untuk batasan lisensi)"
        ) from exc
    return ops


def is_solver_available() -> bool:
    """True bila OpenSeesPy bisa diimpor di lingkungan ini."""
    try:
        import_ops()
    except SolverUnavailableError:
        return False
    return True


@dataclass(frozen=True)
class ElementModelInfo:
    """Informasi model nonlinear satu elemen, untuk pelaporan dan pemeriksaan.

    Attributes:
        element_tag: Tag elemen.
        length: Panjang elemen (m).
        hinge_length: Panjang sendi plastis lp (m).
        yield_moment: Momen leleh My (N*m).
        plastic_moment: Momen plastis Mp (N*m).
        yield_curvature: Kurvatur leleh phi_y (1/m).
        yield_rotation: Rotasi leleh terkonsentrasi theta_y = phi_y * lp (rad).
        max_plastic_rotation: Rotasi plastis maksimum sebelum gagal (rad).
    """

    element_tag: int
    length: float
    hinge_length: float
    yield_moment: float
    plastic_moment: float
    yield_curvature: float
    yield_rotation: float
    max_plastic_rotation: float


def compute_element_infos(
    model: Frame2DModel,
    yield_stress: float,
    hinge_config: PlasticHingeConfig,
) -> dict[int, ElementModelInfo]:
    """Hitung properti sendi plastis untuk setiap elemen.

    Args:
        model: Model bangunan.
        yield_stress: Tegangan leleh ekuivalen fy (Pa).
        hinge_config: Konfigurasi sendi plastis.

    Returns:
        Pemetaan element_tag -> ElementModelInfo.

    Example:
        >>> # lihat tests/test_plastic_hinge.py
    """
    props: PlasticSectionProperties = rectangular_section_properties(
        model.section, model.material.elastic_modulus, yield_stress
    )
    infos: dict[int, ElementModelInfo] = {}
    for elem in model.elements:
        length = model.element_length(elem.tag)
        hinge_length = (
            plastic_hinge_length_estimate(model.section.depth, length)
            * hinge_config.hinge_length_ratio
        )
        theta_y = props.yield_rotation_for_hinge(hinge_length)
        infos[elem.tag] = ElementModelInfo(
            element_tag=elem.tag,
            length=length,
            hinge_length=hinge_length,
            yield_moment=props.yield_moment,
            plastic_moment=props.plastic_moment,
            yield_curvature=props.yield_curvature,
            yield_rotation=theta_y,
            max_plastic_rotation=theta_y * hinge_config.max_plastic_rotation_ratio,
        )
    return infos


def _effective_shear_rigidity(
    section: RectangularSection, elastic_modulus: float, poisson: float
) -> float:
    """Kekakuan geser efektif GA_eff (N) untuk uniaxial material geser.

    G = E / (2*(1+nu))                       modulus geser
    A_eff = (5/6) * A                        luas geser efektif penampang persegi
    GA_eff = G * A_eff

    Faktor 5/6 adalah faktor koreksi geser untuk penampang persegi
    (Teori Timoshenko; lihat Gere & Goodno, "Mechanics of Materials",
    atau Cook et al. untuk elemen balok dengan deformasi geser).
    """
    shear_modulus = elastic_modulus / (2.0 * (1.0 + poisson))
    return shear_modulus * (5.0 / 6.0) * section.area


def _active_elements(
    model: Frame2DModel, removed_element_tags: frozenset[int]
) -> tuple[FrameElement, ...]:
    """Elemen yang masih aktif setelah skenario penghapusan.

    Args:
        model: Model bangunan.
        removed_element_tags: Tag elemen yang dihapus.

    Returns:
        Tuple elemen aktif, urutan tetap seperti model asli.
    """
    return tuple(e for e in model.elements if e.tag not in removed_element_tags)


def _active_node_tags(model: Frame2DModel, elements: tuple[FrameElement, ...]) -> set[int]:
    """Node yang harus dibuat di OpenSees.

    Node yang tidak terhubung elemen aktif DAN bukan tumpuan tidak dibuat.
    Alasannya: node bebas tanpa elemen memiliki kekakuan nol -> matriks
    singular. Node tumpuan tetap dibuat karena semua DOF-nya terkekang.

    Args:
        model: Model bangunan.
        elements: Elemen aktif.

    Returns:
        Himpunan tag node yang perlu dibuat.
    """
    connected: set[int] = set()
    for elem in elements:
        connected.add(elem.node_i)
        connected.add(elem.node_j)
    connected.update(model.supports)
    return connected


def build_elastic_model(
    ops: Any,
    model: Frame2DModel,
    *,
    removed_element_tags: frozenset[int] = frozenset(),
) -> None:
    """Bangun model elastis linier (`elasticBeamColumn`).

    Args:
        ops: Modul openseespy.opensees.
        model: Model bangunan.
        removed_element_tags: Tag elemen yang tidak dibuat (skenario
            kolom hilang). Node yang menjadi yatim (tidak terhubung elemen
            aktif dan bukan tumpuan) juga tidak dibuat.
    """
    active = _active_elements(model, removed_element_tags)
    _build_nodes_and_supports(ops, model, _active_node_tags(model, active))
    ops.geomTransf("Linear", _TRANSF_TAG, -1.0, 0.0, 0.0)

    area = model.section.area
    inertia = model.section.inertia
    elastic_modulus = model.material.elastic_modulus

    # SIGNATURE 2D: element('elasticBeamColumn', tag, i, j, A, E, Iz, transfTag)
    for elem in active:
        ops.element(
            "elasticBeamColumn",
            int(elem.tag),
            int(elem.node_i),
            int(elem.node_j),
            float(area),
            float(elastic_modulus),
            float(inertia),
            _TRANSF_TAG,
        )


def build_plastic_hinge_model(
    ops: Any,
    model: Frame2DModel,
    yield_stress: float,
    hinge_config: PlasticHingeConfig,
    pdelta: bool = True,
    *,
    removed_element_tags: frozenset[int] = frozenset(),
) -> dict[int, ElementModelInfo]:
    """Bangun model sendi plastis (`forceBeamColumn` + `HingeRadau`).

    Struktur section yang dibangun:
        matElasticAxial = Elastic(E*A)
        matElasticShear = Elastic(GA_eff)
        matHinge        = Hardening(E*I, My, Hiso, Hkin)
        sectionHinge    = Aggregator(P=matAxial, Vy=matShear, Mz=matHinge)
        sectionElastic  = Elastic(E, A, I)
        integration     = HingeRadau(
                              secI=sectionHinge, lpI,
                              secJ=sectionHinge, lpJ,
                              secE=sectionElastic)

    Args:
        ops: Modul openseespy.opensees.
        model: Model bangunan.
        yield_stress: Tegangan leleh ekuivalen fy (Pa).
        hinge_config: Konfigurasi sendi plastis.
        pdelta: Aktifkan transformasi P-Delta. Direkomendasikan untuk
            pushover karena efek orde kedua penting pada drift besar.
        removed_element_tags: Tag elemen yang tidak dibuat (skenario
            kolom hilang).

    Returns:
        Pemetaan element_tag -> ElementModelInfo (untuk pelaporan).
    """
    props = rectangular_section_properties(
        model.section, model.material.elastic_modulus, yield_stress
    )
    infos = compute_element_infos(model, yield_stress, hinge_config)
    active = _active_elements(model, removed_element_tags)

    _build_nodes_and_supports(ops, model, _active_node_tags(model, active))
    # P-Delta menangkap efek orde kedua (buckling global, amplifikasi drift).
    # Referensi: konsep standar analisis orde kedua; lihat McGuire et al.
    ops.geomTransf("PDelta" if pdelta else "Linear", _TRANSF_TAG, -1.0, 0.0, 0.0)

    # Material global (sama untuk semua elemen pada Fase 1).
    ops.uniaxialMaterial("Elastic", _MAT_AXIAL, float(props.axial_rigidity))
    ops.uniaxialMaterial(
        "Elastic",
        _MAT_SHEAR,
        float(
            _effective_shear_rigidity(
                model.section, model.material.elastic_modulus, model.material.poisson_ratio
            )
        ),
    )
    # Hardening: uniaxialMaterial('Hardening', tag, E, sigmaY, H_iso, H_kin, eta)
    #
    # PENTING (temuan pengujian, bukan dugaan): `H_iso` dan `H_kin` adalah
    # MODULUS ABSOLUT, bukan rasio terhadap E. Dokumentasi OpenSeesPy
    # menyebutnya "isotropic hardening Modulus" / "kinematic hardening Modulus".
    # Menuliskan 0.01 (maksudnya "1% dari E") menghasilkan hardening 0.01 Pa
    # -> praktis perfectly plastic -> sendi langsung leleh pada langkah
    # pertama dan kekuatan terkunci di My (K0 tampak = My/H). Ini bug yang
    # tertangkap oleh tes perbandingan dengan teori.
    #
    # Karena itu konfigurasi menyimpan RASIO (mudah dipahami pengguna),
    # lalu dikalikan E*I di sini untuk memperoleh modulus absolut.
    flexural_rigidity = props.flexural_rigidity
    ops.uniaxialMaterial(
        "Hardening",
        _MAT_HINGE_BASE,
        float(flexural_rigidity),
        float(props.yield_moment),
        float(hinge_config.hardening_ratio_iso * flexural_rigidity),
        float(hinge_config.hardening_ratio_kin * flexural_rigidity),
    )
    ops.section(
        "Aggregator", _SECTION_HINGE, _MAT_AXIAL, "P", _MAT_SHEAR, "Vy", _MAT_HINGE_BASE, "Mz"
    )
    ops.section(
        "Elastic",
        _SECTION_ELASTIC,
        float(props.elastic_modulus),
        float(props.area),
        float(props.inertia),
    )

    # Panjang sendi plastis per elemen bisa berbeda. Karena HingeRadau
    # memiliki satu tag integrasi dengan lp tetap, kita buat integrasi
    # terpisah per nilai lp yang unik (biasanya 1-2 nilai saja).
    integration_by_lp: dict[float, int] = {}
    next_integration_tag = _INTEGRATION_HINGE
    for lp in sorted({round(info.hinge_length, 9) for info in infos.values()}):
        ops.beamIntegration(
            "HingeRadau",
            next_integration_tag,
            _SECTION_HINGE,
            float(lp),
            _SECTION_HINGE,
            float(lp),
            _SECTION_ELASTIC,
        )
        integration_by_lp[lp] = next_integration_tag
        next_integration_tag += 1

    for elem in active:
        info = infos[elem.tag]
        tag = integration_by_lp[round(info.hinge_length, 9)]
        ops.element(
            "forceBeamColumn",
            int(elem.tag),
            int(elem.node_i),
            int(elem.node_j),
            _TRANSF_TAG,
            int(tag),
        )
    return infos


def _build_nodes_and_supports(
    ops: Any, model: Frame2DModel, node_tags: set[int] | None = None
) -> None:
    """Bangun domain, node, dan tumpuan (langkah bersama kedua jenis elemen).

    Args:
        ops: Modul openseespy.opensees.
        model: Model bangunan.
        node_tags: Bila diberikan, hanya node dengan tag ini yang dibuat.
            Dipakai untuk skenario penghapusan elemen agar node yatim
            (kekakuan nol) tidak membuat matriks singular.
    """
    ops.wipe()
    ops.model("basic", "-ndm", 2, "-ndf", 3)
    selected = model.nodes if node_tags is None else [n for n in model.nodes if n.tag in node_tags]
    for node in selected:
        ops.node(int(node.tag), float(node.x), float(node.y))
    for tag, restraints in model.supports.items():
        if node_tags is not None and tag not in node_tags:
            continue
        ops.fix(int(tag), *[1 if r else 0 for r in restraints])


def build_model_in_ops(
    ops: Any,
    model: Frame2DModel,
    nonlinear: NonlinearModel = NonlinearModel.ELASTIC,
    yield_stress: float | None = None,
    hinge_config: PlasticHingeConfig | None = None,
    *,
    removed_element_tags: frozenset[int] = frozenset(),
) -> dict[int, ElementModelInfo]:
    """Bangun model di OpenSees dengan strategi elemen yang dipilih.

    Args:
        ops: Modul openseespy.opensees.
        model: Model bangunan.
        nonlinear: Strategi elemen.
        yield_stress: Tegangan leleh fy (Pa). WAJIB untuk PLASTIC_HINGE.
            Tidak punya nilai bawaan karena bergantung material nyata
            (aturan anti-halusinasi).
        hinge_config: Konfigurasi sendi plastis. Default PlasticHingeConfig().
        removed_element_tags: Tag elemen yang tidak dibuat (skenario
            kolom hilang Fase 2).

    Returns:
        Pemetaan element_tag -> ElementModelInfo (kosong untuk ELASTIC).

    Raises:
        ModelBuildError: Bila parameter yang dibutuhkan tidak diberikan,
            atau strategi belum didukung.
    """
    if nonlinear is NonlinearModel.ELASTIC:
        build_elastic_model(ops, model, removed_element_tags=removed_element_tags)
        return {}

    if nonlinear is NonlinearModel.PLASTIC_HINGE:
        if yield_stress is None:
            raise ModelBuildError(
                "Analisis sendi plastis membutuhkan `yield_stress` (fy, Pa). "
                "Nilai ini TIDAK punya default karena harus berasal dari material "
                "nyata (aturan anti-halusinasi). Masukkan lewat parameter "
                "atau gunakan equivalent_yield_stress_from_moment() bila Anda "
                "mengetahui kapasitas momen penampang."
            )
        config = hinge_config or PlasticHingeConfig()
        return build_plastic_hinge_model(
            ops,
            model,
            yield_stress,
            config,
            removed_element_tags=removed_element_tags,
        )

    if nonlinear is NonlinearModel.FIBER:
        raise ModelBuildError(
            "Model FIBER belum diimplementasikan (direncanakan Fase 4). "
            "Gunakan NonlinearModel.PLASTIC_HINGE untuk Fase 1-3."
        )

    raise ModelBuildError(f"Strategi nonlinear tidak dikenal: {nonlinear}")


__all__ = [
    "ElementModelInfo",
    "ModelBuildError",
    "SolverUnavailableError",
    "build_elastic_model",
    "build_model_in_ops",
    "build_plastic_hinge_model",
    "compute_element_infos",
    "import_ops",
    "is_solver_available",
]
