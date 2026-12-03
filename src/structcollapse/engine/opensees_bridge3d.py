"""Jembatan ke OpenSeesPy untuk rangka 3D elastis.

LISENSI
=======
OpenSeesPy/OpenSees TIDAK memakai lisensi open-source OSI. Penggunaan
non-komersial oleh institusi pendidikan/penelitian diizinkan; penggunaan
komersial memerlukan izin UC. Lihat catatan lengkap di
``engine/opensees_bridge.py`` dan ``docs/LICENSES.md``. Karena itu modul 3D
ini tetap memakai impor lazy dan tidak menjadi dependensi wajib.

SIGNATURE ELEMEN 3D (HASIL PROBE, BUKAN DUGAAN)
================================================
Probe elemen tunggal pada OpenSeesPy 3.8.0 menunjukkan signature:

``element('elasticBeamColumn', tag, i, j, A, E, G, J, Iy, Iz, transfTag)``

dan argumen ``vecxz`` pada ``geomTransf`` adalah **sumbu lokal z**. Probe
kantilever juga mengonfirmasi tanda: beban +Y memberi rotasi +RZ, beban +Z
memberi rotasi -RY, dan torsi +MX memberi rotasi +RX.

PERLU VERIFIKASI: bila versi OpenSees berbeda, jalankan ulang probe elemen
tunggal sebelum mengubah bridge.
"""

from __future__ import annotations

from typing import Any

from structcollapse.core.geometry3d import local_axes
from structcollapse.model.frame3d import Frame3DModel


def build_elastic_model_3d(ops: Any, model: Frame3DModel) -> None:
    """Bangun model rangka 3D elastis di OpenSees.

    Args:
        ops: Modul ``openseespy.opensees``.
        model: Model 3D tervalidasi.
    """
    ops.wipe()
    ops.model("basic", "-ndm", 3, "-ndf", 6)

    for node in model.nodes:
        ops.node(int(node.tag), float(node.x), float(node.y), float(node.z))

    for tag, restraints in model.supports.items():
        ops.fix(int(tag), *[1 if restrained else 0 for restrained in restraints])

    area = model.section.area
    elastic_modulus = model.material.elastic_modulus
    shear_modulus = elastic_modulus / (2.0 * (1.0 + model.material.poisson_ratio))
    torsion_constant = model.section.torsion_constant
    inertia_y = model.section.inertia_y
    inertia_z = model.section.inertia_z

    for element in model.elements:
        node_i = model.get_node(element.node_i)
        node_j = model.get_node(element.node_j)
        _, _, z_axis = local_axes(node_i, node_j)

        # vecxz OpenSees = sumbu lokal z (terkonfirmasi probe).
        # Tag transformasi memakai tag elemen; namespace transformasi terpisah
        # dari namespace elemen, jadi aman selama tag elemen unik.
        ops.geomTransf("Linear", int(element.tag), *z_axis)
        ops.element(
            "elasticBeamColumn",
            int(element.tag),
            int(element.node_i),
            int(element.node_j),
            float(area),
            float(elastic_modulus),
            float(shear_modulus),
            float(torsion_constant),
            float(inertia_y),
            float(inertia_z),
            int(element.tag),
        )


__all__ = ["build_elastic_model_3d"]
