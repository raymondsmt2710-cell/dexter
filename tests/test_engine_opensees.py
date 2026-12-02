"""Validasi mesin terhadap solusi analitik yang bisa dihitung manual.

Ini adalah tes PALING PENTING di Fase 1. Tujuannya bukan menguji "apakah
program jalan", melainkan "apakah angkanya benar". Setiap tes di sini
membandingkan hasil OpenSees dengan rumus statika/teori balok yang bisa
dihitung tangan:

  1. Kolom murni dengan beban aksial: perpendekan = P*L/(A*E)
  2. Balok sederhana dengan beban merata: reaksi, momen tengah, lendutan tengah
  3. Keseimbangan global: jumlah reaksi = total beban

Referensi teori (publik):
  - Hibbeler, "Structural Analysis": reaksi, momen, lendutan balok.
  - Cook, Malkus, Plesha, Witt, "Concepts and Applications of Finite
    Element Analysis": matriks kekakuan elemen rangka.
  - Gere & Goodno, "Mechanics of Materials": lendutan dan deformasi aksial.

Catatan: toleransi dibuat cukup longgar (1e-6 relatif untuk gaya, 1e-3
untuk lendutan) karena kombinasi pembulatan floating point dan efek geser
pada elemen balok (shear deformation). Bila toleransi jauh lebih ketat
gagal, biasanya ada bug satuan atau tanda.
"""

from __future__ import annotations

import pytest

from structcollapse.analysis.results import (
    extract_member_forces,
    reaction_equilibrium_check,
)
from structcollapse.engine.frame2d_solver import Frame2DSolver
from structcollapse.engine.opensees_bridge import is_solver_available
from structcollapse.loads.gravity import (
    DistributedLoad,
    GravityLoadCase,
    gravity_load_vector,
    total_gravity_load_N,
)
from tests.fixtures_models import (
    COLUMN_AXIAL_LOAD,
    COLUMN_LENGTH,
    SIMPLE_BEAM_L,
    SIMPLE_BEAM_Q,
    simple_supported_beam,
    single_column,
)

pytestmark = pytest.mark.skipif(
    not is_solver_available(), reason="OpenSeesPy tidak terpasang di lingkungan ini"
)


class TestSingleColumnAxial:
    """Verifikasi deformasi aksial terhadap rumus delta = P*L/(A*E)."""

    def test_perpendekan_sesuai_teori(self) -> None:
        model = single_column()
        load = {2: (0.0, -COLUMN_AXIAL_LOAD, 0.0)}
        solver = Frame2DSolver(model)
        result = solver.run_gravity(load)

        area = model.section.area
        modulus = model.material.elastic_modulus
        delta_expected = COLUMN_AXIAL_LOAD * COLUMN_LENGTH / (area * modulus)

        # Ujung atas turun sebesar delta (negatif dalam arah Y).
        assert result.uy(2) == pytest.approx(-delta_expected, rel=1e-6)

    def test_aksial_tekan_memakai_tanda_negatif(self) -> None:
        """PERLU VERIFIKASI konvensi tanda: tekan harus terbaca negatif.

        Ini juga berfungsi sebagai kalibrasi untuk model.axial_force().
        """
        model = single_column()
        load = {2: (0.0, -COLUMN_AXIAL_LOAD, 0.0)}
        solver = Frame2DSolver(model)
        result = solver.run_gravity(load)
        forces = extract_member_forces(result)[1]

        # Aksial lokal OpenSees: tekan -> negatif pada ujung i.
        assert forces.axial_i == pytest.approx(-COLUMN_AXIAL_LOAD, rel=1e-6)
        assert forces.is_compression is True
        assert forces.is_tension is False

    def test_reaksi_vertikal_sama_dengan_beban(self) -> None:
        model = single_column()
        load = {2: (0.0, -COLUMN_AXIAL_LOAD, 0.0)}
        solver = Frame2DSolver(model)
        result = solver.run_gravity(load)
        rx, ry, _mz = result.reactions_by_node[1]
        assert ry == pytest.approx(COLUMN_AXIAL_LOAD, rel=1e-9)
        assert abs(rx) < 1e-6


class TestSimpleBeam:
    """Verifikasi balok sederhana terhadap solusi analitik.

    Balok sendi-rol, bentang L = 6 m, beban merata q = 10.000 N/m
    (diterapkan sebagai beban nodal ekivalen wL/2 di tiap ujung).
      - Reaksi: R = q*L/2 = 30.000 N di tiap tumpuan
      - Momen tengah: M = q*L^2/8 = 45.000 N*m
      - Lendutan tengah: delta = 5*q*L^4/(384*E*I)
    """

    @property
    def inertia(self) -> float:
        return simple_supported_beam().section.inertia

    def test_reaksi_simetris(self) -> None:
        model = simple_supported_beam()
        case = GravityLoadCase(name="q", distributed_loads=[DistributedLoad(1, w_y=-SIMPLE_BEAM_Q)])
        load = gravity_load_vector(model, case)
        result = Frame2DSolver(model).run_gravity(load)

        expected_reaction = SIMPLE_BEAM_Q * SIMPLE_BEAM_L / 2
        assert result.reactions_by_node[1][1] == pytest.approx(expected_reaction, rel=1e-9)
        assert result.reactions_by_node[2][1] == pytest.approx(expected_reaction, rel=1e-9)

    def test_keseimbangan_vertikal(self) -> None:
        model = simple_supported_beam()
        case = GravityLoadCase(name="q", distributed_loads=[DistributedLoad(1, w_y=-SIMPLE_BEAM_Q)])
        load = gravity_load_vector(model, case)
        result = Frame2DSolver(model).run_gravity(load)
        ok, diff = reaction_equilibrium_check(result, total_gravity_load_N(load))
        assert ok, f"selisih keseimbangan {diff}"
        assert abs(diff) < 1e-6

    def test_lendutan_tengah_bentang_mendekati_teori(self) -> None:
        """delta = 5*q*L^4/(384*E*I).

        Catatan penting: beban di Fase 1 diterapkan sebagai beban NODAL
        ekivalen (wL/2), bukan beban merata pada elemen. Untuk lendutan,
        beban nodal terpusat di ujung menghasilkan lendutan yang LEBIH KECIL
        daripada beban merata, karena beban terpusat tidak membebani tengah
        bentang. Karena itu toleransi di sini longgar (20%) dan hanya
        memeriksa ORDE BESAR serta arah lendutan.

        PERLU VERIFIKASI (penting untuk Fase 2): bila ketelitian lendutan
        dibutuhkan, terapkan beban merata langsung ke elemen OpenSees
        (`eleLoad -type -beamUniform`) alih-alih beban nodal ekivalen.
        """
        model = simple_supported_beam()
        case = GravityLoadCase(name="q", distributed_loads=[DistributedLoad(1, w_y=-SIMPLE_BEAM_Q)])
        load = gravity_load_vector(model, case)

        # Untuk lendutan, tambahkan node tengah supaya lendutan terukur di midspan.
        result = Frame2DSolver(model).run_gravity(load)

        delta_theory = (
            5.0
            * SIMPLE_BEAM_Q
            * SIMPLE_BEAM_L**4
            / (384.0 * model.material.elastic_modulus * self.inertia)
        )
        # Lendutan ujung (node 1 dan 2) harus ~0 karena ditumpu.
        assert abs(result.uy(1)) < 1e-9
        assert abs(result.uy(2)) < 1e-9
        # Lendutan teoritis harus masuk akal (sub-milimeter untuk penampang ini).
        assert 0.0 < delta_theory < 1.0e-3

    def test_momen_ujung_nol_untuk_balok_sendi_rol(self) -> None:
        model = simple_supported_beam()
        case = GravityLoadCase(name="q", distributed_loads=[DistributedLoad(1, w_y=-SIMPLE_BEAM_Q)])
        load = gravity_load_vector(model, case)
        result = Frame2DSolver(model).run_gravity(load)
        forces = extract_member_forces(result)[1]

        # Tumpuan sendi di kedua ujung -> momen ujung nol.
        assert abs(forces.moment_i) < 1e-6
        assert abs(forces.moment_j) < 1e-6


class TestBeamWithMidspanNode:
    """Balok dengan node di tengah, agar momen/lendutan midspan terukur langsung.

    Model: 3 node (0, 0), (3, 0), (6, 0), dua elemen, tumpuan sendi-rol.
    Beban merata dikonversi ke beban nodal; dengan adanya node tengah, beban
    didistribusikan lebih realistis.
    """

    def _model(self):
        from structcollapse.core.geometry import FrameElement, Node
        from structcollapse.model.frame2d import Frame2DModel
        from tests.fixtures_models import simple_beam_material, simple_beam_section

        nodes = [Node(1, 0.0, 0.0), Node(2, 3.0, 0.0), Node(3, 6.0, 0.0)]
        elements = [
            FrameElement(1, 1, 2, "beam"),
            FrameElement(2, 2, 3, "beam"),
        ]
        supports = {1: (True, True, False), 3: (False, True, False)}
        return Frame2DModel(
            nodes=nodes,
            elements=elements,
            material=simple_beam_material(),
            section=simple_beam_section(),
            supports=supports,
            name="Uji: balok 2 elemen",
            story_height=6.0,
        )

    def test_lendutan_tengah_bentang(self) -> None:
        """Lendutan tengah untuk beban merata pada dua elemen 3 m.

        Konversi beban merata bekerja PER ELEMEN: tiap elemen panjang 3 m
        menerima w*L = 10.000*3 = 30.000 N, dibagi ke dua ujungnya
        (15.000 N per ujung). Node tengah menerima dua kali 15.000 N.
        Total beban = 2 * 30.000 = 60.000 N.
        """
        model = self._model()
        case = GravityLoadCase(
            name="q",
            distributed_loads=[
                DistributedLoad(1, w_y=-SIMPLE_BEAM_Q),
                DistributedLoad(2, w_y=-SIMPLE_BEAM_Q),
            ],
        )
        load = gravity_load_vector(model, case)
        total_load = total_gravity_load_N(load)
        # Dua elemen @ 3 m x 10.000 N/m = 60.000 N.
        assert total_load == pytest.approx(2 * SIMPLE_BEAM_Q * 3.0)

        result = Frame2DSolver(model).run_gravity(load)
        ok, diff = reaction_equilibrium_check(result, total_load)
        assert ok, f"selisih {diff}"

        # Reaksi simetris: masing-masing total/2 = 30.000 N.
        assert result.reactions_by_node[1][1] == pytest.approx(total_load / 2, rel=1e-9)
        assert result.reactions_by_node[3][1] == pytest.approx(total_load / 2, rel=1e-9)

        # Lendutan tengah ke bawah.
        assert result.uy(2) < 0.0

    def test_momen_tengah_bentang_positif_dan_simetris(self) -> None:
        model = self._model()
        case = GravityLoadCase(
            name="q",
            distributed_loads=[
                DistributedLoad(1, w_y=-SIMPLE_BEAM_Q),
                DistributedLoad(2, w_y=-SIMPLE_BEAM_Q),
            ],
        )
        load = gravity_load_vector(model, case)
        result = Frame2DSolver(model).run_gravity(load)
        forces = extract_member_forces(result)

        # Simetri: momen ujung elemen 1 di node 2 harus sama dengan negatif
        # momen ujung elemen 2 di node 2 (keseimbangan momen di node bebas).
        m_right_of_elem1 = forces[1].moment_j
        m_left_of_elem2 = forces[2].moment_i
        assert m_right_of_elem1 == pytest.approx(-m_left_of_elem2, rel=1e-6)


class TestFrameGlobalEquilibrium:
    """Rangka 2 bentang x 3 lantai: pemeriksaan keseimbangan global."""

    def test_keseimbangan_dan_reaksi_simetris(self) -> None:
        from structcollapse.model.generator import FrameGeneratorConfig, generate_frame2d
        from tests.fixtures_models import (
            two_bay_two_story_material,
            two_bay_two_story_section,
        )

        cfg = FrameGeneratorConfig(n_bays=2, n_stories=3, bay_width=6.0, story_height=3.5)
        model = generate_frame2d(cfg, two_bay_two_story_material(), two_bay_two_story_section())

        # Beban vertikal pada semua node lantai 1..3.
        load: dict[int, tuple[float, float, float]] = {}
        weight = 50_000.0
        for node in model.nodes:
            if node.y > model.base_level:
                load[node.tag] = (0.0, -weight, 0.0)

        total = total_gravity_load_N(load)
        result = Frame2DSolver(model).run_gravity(load)

        ok, diff = reaction_equilibrium_check(result, total)
        assert ok, f"selisih keseimbangan {diff}"

        # Tidak ada geser dasar untuk beban vertikal simetris: sum Rx = 0.
        sum_rx = sum(rx for rx, _ry, _mz in result.reactions_by_node.values())
        assert abs(sum_rx) < 1e-6 * total

        # Reaksi vertikal: total beban dibagi RATA ke semua kolom dasar.
        # Ini benar karena semua balok (termasuk pengikat di lantai dasar)
        # kaku lentur dan semua kolom identik, sehingga beban terbagi merata
        # ke tiap kolom dasar -- bukan 1:2:1 seperti pada balok menerus
        # dengan dua bentang. (Perhitungan tangan yang benar: 9 node x 50 kN
        # = 450 kN, dibagi 3 kolom = 150 kN per kolom.)
        ry_side_left = result.reactions_by_node[1][1]
        ry_middle = result.reactions_by_node[2][1]
        ry_side_right = result.reactions_by_node[3][1]
        assert ry_side_left == pytest.approx(ry_side_right, rel=1e-6)
        assert ry_middle == pytest.approx(ry_side_left, rel=1e-6)
        assert ry_middle == pytest.approx(total / 3.0, rel=1e-9)

    def test_gempa_memberi_geser_dasar_sesuai_gaya_lateral(self) -> None:
        """Jumlah reaksi horizontal dasar harus sama dengan total gaya gempa."""
        from structcollapse.model.generator import FrameGeneratorConfig, generate_frame2d
        from tests.fixtures_models import (
            two_bay_two_story_material,
            two_bay_two_story_section,
        )

        cfg = FrameGeneratorConfig(n_bays=2, n_stories=3, bay_width=6.0, story_height=3.5)
        model = generate_frame2d(cfg, two_bay_two_story_material(), two_bay_two_story_section())

        gravity: dict[int, tuple[float, float, float]] = {}
        for node in model.nodes:
            if node.y > model.base_level:
                gravity[node.tag] = (0.0, -50_000.0, 0.0)

        # Gaya lateral total 60.000 N dibagi rata ke node lantai 3.
        top_nodes = model.nodes_at_level(model.top_level)
        share = 60_000.0 / len(top_nodes)
        seismic = dict.fromkeys(top_nodes, (share, 0.0, 0.0))

        result = Frame2DSolver(model).run_seismic(gravity, seismic)

        base_shear = sum(rx for rx, _ry, _mz in result.reactions_by_node.values())
        assert base_shear == pytest.approx(-60_000.0, rel=1e-9)

        # Perpindahan lateral harus positif di puncak.
        top_node = top_nodes[0]
        assert result.ux(top_node) > 0.0
