"""Jembatan ke OpenSeesPy.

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
    docs/LICENSES.md untuk pilihan seperti frame3dd (GPL, juga bermasalah
    untuk komersial), CalculiX (GPL), atau mesin FE original berbasis numpy).
Karena itu, OpenSeesPy TIDAK dijadikan dependensi wajib: ia dipasang lewat
extra `pip install .[solver]` dan diimpor secara lazy di modul ini.

SATUAN
======
Semua input ke OpenSees di sini sudah dalam SI (m, N, kg, s), dan OpenSees
tidak peduli satuan selama konsisten.
"""

from __future__ import annotations

from typing import Any

from structcollapse.model.frame2d import Frame2DModel


class SolverUnavailableError(RuntimeError):
    """Dilempar bila OpenSeesPy tidak terpasang atau gagal diimpor."""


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


def build_model_in_ops(ops: Any, model: Frame2DModel, ndm: int = 2, ndf: int = 3) -> None:
    """Bangun model di OpenSees: model domain, node, elemen, tumpuan.

    Urutan pemanggilan mengikuti alur standar OpenSees:
        model() -> node() -> fix() -> geomTransf() -> element() -> material

    Elemen yang dipakai adalah `elasticBeamColumn`, yang berbasis pada matriks
    kekakuan balok Euler-Bernoulli klasik (teori publik; lihat Cook et al.,
    "Concepts and Applications of Finite Element Analysis", bab elemen frame).
    Model ini elastis linier; elemen inelastis untuk simulasi kegagalan
    dimasukkan pada Fase 2.

    Args:
        ops: Modul openseespy.opensees.
        model: Model bangunan yang akan dibangun.
        ndm: Jumlah dimensi (2 untuk rangka bidang).
        ndf: Jumlah DOF per node (3 untuk rangka bidang).

    Raises:
        ValueError: Bila model berisi elemen miring (Fase 1 hanya untuk
            kolom vertikal dan balok horizontal agar verifikasi mudah).
    """
    ops.wipe()
    ops.model("basic", "-ndm", ndm, "-ndf", ndf)

    for node in model.nodes:
        ops.node(int(node.tag), float(node.x), float(node.y))

    for tag, restraints in model.supports.items():
        ops.fix(int(tag), *[1 if r else 0 for r in restraints])

    area = model.section.area
    inertia = model.section.inertia
    elastic_modulus = model.material.elastic_modulus

    # Satu transformasi geometri global dengan sumbu lokal z ke arah Z global.
    # Untuk rangka 2D semua elemen berada di bidang X-Y, jadi cukup satu.
    # Catatan: tag transformasi WAJIB integer (bukan numpy int).
    transformation_tag = 1
    ops.geomTransf("Linear", int(transformation_tag), -1.0, 0.0, 0.0)

    # SIGNATURE 2D (PENTING):
    #   element('elasticBeamColumn', eleTag, nodeI, nodeJ, Area, E, Iz, transfTag)
    # Berbeda dari versi 3D yang menerima (Area, E, G, J, Iy, Iz, transfTag).
    # Referensi: dokumentasi OpenSeesPy "Elastic Beam Column Element".
    for elem in model.elements:
        ops.element(
            "elasticBeamColumn",
            int(elem.tag),
            int(elem.node_i),
            int(elem.node_j),
            float(area),
            float(elastic_modulus),
            float(inertia),
            int(transformation_tag),
        )
