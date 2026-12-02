"""Tes karakteristik model: batas ketelitian yang DIKETAHUI dan didokumentasikan.

Berbeda dari `test_engine_opensees.py` yang memverifikasi hasil terhadap
teori, file ini memverifikasi BAHWA BATASAN MODEL TERDETEKSI. Tujuannya agar
batasan tidak hilang diam-diam saat kode berevolusi.

Batasan utama Fase 1: beban merata dikonversi menjadi beban NODAL ekivalen
(w*L/2 di tiap ujung) alih-alih beban merata pada elemen. Akibatnya:
  - Reaksi dan gaya aksial TEPAT.
  - Momen ujung TEPAT untuk balok sederhana.
  - Lendutan dan momen tengah bentang KURANG TELITI (beban terpusat di nodal
    tidak membebani bentang di antara node).

Fase 2 harus mengganti konversi ini dengan `eleLoad` beban merata pada elemen.
"""

from __future__ import annotations

import pytest

from structcollapse.analysis.results import extract_member_forces
from structcollapse.engine.frame2d_solver import Frame2DSolver
from structcollapse.engine.opensees_bridge import is_solver_available
from structcollapse.loads.gravity import (
    DistributedLoad,
    GravityLoadCase,
    gravity_load_vector,
)
from tests.fixtures_models import SIMPLE_BEAM_L, SIMPLE_BEAM_Q, simple_supported_beam

pytestmark = pytest.mark.skipif(
    not is_solver_available(), reason="OpenSeesPy tidak terpasang di lingkungan ini"
)


def test_reaksi_tepat_walau_beban_dinodalekan() -> None:
    """Reaksi tetap tepat: konversi beban nodal bersifat konservatif gaya."""
    model = simple_supported_beam()
    case = GravityLoadCase(name="q", distributed_loads=[DistributedLoad(1, w_y=-SIMPLE_BEAM_Q)])
    load = gravity_load_vector(model, case)
    result = Frame2DSolver(model).run_gravity(load)
    expected = SIMPLE_BEAM_Q * SIMPLE_BEAM_L / 2
    assert result.reactions_by_node[1][1] == pytest.approx(expected, rel=1e-9)
    assert result.reactions_by_node[2][1] == pytest.approx(expected, rel=1e-9)


def test_batas_ketelitian_lendutan_terdokumentasi() -> None:
    """DOKUMENTASI BATASAN: lendutan node ujung nol, lendutan tengah tidak terukur.

    Pada model balok 2 node, tidak ada node di tengah bentang, sehingga
    lendutan maksimum tidak bisa dibaca langsung. Ini keterbatasan yang
    disengaja pada Fase 1 dan dicatat di docs/PHASE1_LIMITATIONS.md.
    """
    model = simple_supported_beam()
    case = GravityLoadCase(name="q", distributed_loads=[DistributedLoad(1, w_y=-SIMPLE_BEAM_Q)])
    load = gravity_load_vector(model, case)
    result = Frame2DSolver(model).run_gravity(load)

    # Kedua node ujung tertumpu -> lendutan vertikal nol.
    assert abs(result.uy(1)) < 1e-12
    assert abs(result.uy(2)) < 1e-12
    # Momen ujung nol untuk balok sendi-rol.
    forces = extract_member_forces(result)[1]
    assert abs(forces.moment_i) < 1e-6
    assert abs(forces.moment_j) < 1e-6


def test_aksial_balok_nol_untuk_beban_vertikal_murni() -> None:
    """Balok sederhana dengan beban vertikal tidak mengalami gaya aksial."""
    model = simple_supported_beam()
    case = GravityLoadCase(name="q", distributed_loads=[DistributedLoad(1, w_y=-SIMPLE_BEAM_Q)])
    load = gravity_load_vector(model, case)
    result = Frame2DSolver(model).run_gravity(load)
    forces = extract_member_forces(result)[1]
    assert abs(forces.axial_i) < 1e-6
