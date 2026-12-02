"""Tes solver referensi independen (Fase 3).

Solver referensi adalah implementasi metode kekakuan langsung (direct
stiffness method) murni NumPy. Ia TIDAK memakai OpenSees, sehingga bisa
dipakai sebagai pembanding independen untuk kasus elastis.

Yang diuji di sini adalah kebenaran solver referensi terhadap rumus
analitik, BUKAN terhadap OpenSees. Bila solver referensi sendiri salah,
perbandingan di tes integrasi tidak berarti.

Referensi teori:
  - Gere & Goodno, *Mechanics of Materials*, bab defleksi balok.
  - McGuire, Gallagher & Ziemian, *Matrix Structural Analysis*, bab 4.
"""

from __future__ import annotations

import math

import pytest

from structcollapse.core.geometry import FrameElement, Node
from structcollapse.core.material import ElasticMaterial, RectangularSection
from structcollapse.model.frame2d import Frame2DModel
from structcollapse.validation.reference import solve_linear_frame

E = 200.0e9
NU = 0.30
RHO = 7850.0
B = 0.30
H = 0.50
INERTIA = B * H**3 / 12.0
A = B * H


def _cantilever(length: float = 3.0) -> Frame2DModel:
    return Frame2DModel(
        nodes=[Node(1, 0.0, 0.0), Node(2, 0.0, length)],
        elements=[FrameElement(1, 1, 2, "column")],
        material=ElasticMaterial("uji", E, NU, RHO),
        section=RectangularSection(B, H),
        supports={1: (True, True, True)},
        name="Kantilever referensi",
        story_height=length,
    )


def _simply_supported(length: float = 6.0) -> Frame2DModel:
    half = length / 2.0
    return Frame2DModel(
        nodes=[
            Node(1, 0.0, 0.0),
            Node(2, half, 0.0),
            Node(3, length, 0.0),
        ],
        elements=[
            FrameElement(1, 1, 2, "beam"),
            FrameElement(2, 2, 3, "beam"),
        ],
        material=ElasticMaterial("uji", E, NU, RHO),
        section=RectangularSection(B, H),
        supports={
            1: (True, True, False),
            3: (False, True, False),
        },
        name="Balok sederhana referensi",
        story_height=3.0,
    )


class TestKantileverLateral:
    """Kantilever vertikal dengan beban lateral di ujung."""

    def test_perpindahan_ujung(self) -> None:
        model = _cantilever()
        load = 10.0e3
        solution = solve_linear_frame(model, {2: (load, 0.0, 0.0)})
        expected = load * 3.0**3 / (3.0 * E * INERTIA)
        assert solution.displacements[2][0] == pytest.approx(expected, rel=1e-9)

    def test_rotasi_ujung(self) -> None:
        model = _cantilever()
        load = 10.0e3
        solution = solve_linear_frame(model, {2: (load, 0.0, 0.0)})
        expected = -load * 3.0**2 / (2.0 * E * INERTIA)
        assert solution.displacements[2][2] == pytest.approx(expected, rel=1e-9)

    def test_momen_dasar(self) -> None:
        model = _cantilever()
        load = 10.0e3
        solution = solve_linear_frame(model, {2: (load, 0.0, 0.0)})
        assert solution.element_forces[1][2] == pytest.approx(load * 3.0, rel=1e-9)

    def test_reaksi_dasar(self) -> None:
        model = _cantilever()
        load = 10.0e3
        solution = solve_linear_frame(model, {2: (load, 0.0, 0.0)})
        rx, ry, mz = solution.reactions[1]
        assert rx == pytest.approx(-load, rel=1e-9)
        assert ry == pytest.approx(0.0, abs=1e-6)
        assert mz == pytest.approx(load * 3.0, rel=1e-9)


class TestKantileverAxial:
    """Kantilever vertikal dengan beban aksial tekan di ujung."""

    def test_perpindahan_aksial(self) -> None:
        model = _cantilever()
        load = 1000.0e3
        solution = solve_linear_frame(model, {2: (0.0, -load, 0.0)})
        expected = -load * 3.0 / (E * A)
        assert solution.displacements[2][1] == pytest.approx(expected, rel=1e-9)

    def test_gaya_aksial_tekan(self) -> None:
        model = _cantilever()
        load = 1000.0e3
        solution = solve_linear_frame(model, {2: (0.0, -load, 0.0)})
        # Konvensi laporan: positif = tarik.
        assert solution.element_forces[1][0] == pytest.approx(-load, rel=1e-9)

    def test_reaksi_vertikal(self) -> None:
        model = _cantilever()
        load = 1000.0e3
        solution = solve_linear_frame(model, {2: (0.0, -load, 0.0)})
        assert solution.reactions[1][1] == pytest.approx(load, rel=1e-9)


class TestSimplySupported:
    """Balok sederhana dua elemen dengan beban titik di tengah."""

    def test_perpindahan_tengah(self) -> None:
        model = _simply_supported()
        load = 10.0e3
        solution = solve_linear_frame(model, {2: (0.0, -load, 0.0)})
        expected = -load * 6.0**3 / (48.0 * E * INERTIA)
        assert solution.displacements[2][1] == pytest.approx(expected, rel=1e-9)

    def test_reaksi_simetris(self) -> None:
        model = _simply_supported()
        load = 10.0e3
        solution = solve_linear_frame(model, {2: (0.0, -load, 0.0)})
        assert solution.reactions[1][1] == pytest.approx(load / 2.0, rel=1e-9)
        assert solution.reactions[3][1] == pytest.approx(load / 2.0, rel=1e-9)

    def test_momen_tengah(self) -> None:
        model = _simply_supported()
        load = 10.0e3
        solution = solve_linear_frame(model, {2: (0.0, -load, 0.0)})
        # Momen lentur di tengah = P*L/4 (sagging).
        assert abs(solution.element_forces[1][3]) == pytest.approx(load * 6.0 / 4.0, rel=1e-9)


class TestKeseimbanganGlobal:
    """Keseimbangan gaya dan momen untuk rangka portal."""

    def test_jumlah_reaksi_sama_dengan_beban(self) -> None:
        model = Frame2DModel(
            nodes=[
                Node(1, 0.0, 0.0),
                Node(2, 6.0, 0.0),
                Node(3, 0.0, 3.5),
                Node(4, 6.0, 3.5),
            ],
            elements=[
                FrameElement(1, 1, 3, "column"),
                FrameElement(2, 2, 4, "column"),
                FrameElement(3, 3, 4, "beam"),
            ],
            material=ElasticMaterial("uji", E, NU, RHO),
            section=RectangularSection(B, H),
            supports={
                1: (True, True, True),
                2: (True, True, True),
            },
            name="Portal referensi",
            story_height=3.5,
        )
        loads = {3: (20.0e3, -10.0e3, 0.0), 4: (0.0, -5.0e3, 0.0)}
        solution = solve_linear_frame(model, loads)

        total_fx = sum(fx for fx, _fy, _mz in loads.values())
        total_fy = sum(fy for _fx, fy, _mz in loads.values())
        total_rx = sum(rx for rx, _ry, _mz in solution.reactions.values())
        total_ry = sum(ry for _rx, ry, _mz in solution.reactions.values())

        assert total_rx == pytest.approx(-total_fx, rel=1e-9, abs=1e-6)
        assert total_ry == pytest.approx(-total_fy, rel=1e-9, abs=1e-6)

    def test_momen_global_seimbang(self) -> None:
        model = Frame2DModel(
            nodes=[
                Node(1, 0.0, 0.0),
                Node(2, 6.0, 0.0),
                Node(3, 0.0, 3.5),
                Node(4, 6.0, 3.5),
            ],
            elements=[
                FrameElement(1, 1, 3, "column"),
                FrameElement(2, 2, 4, "column"),
                FrameElement(3, 3, 4, "beam"),
            ],
            material=ElasticMaterial("uji", E, NU, RHO),
            section=RectangularSection(B, H),
            supports={
                1: (True, True, True),
                2: (True, True, True),
            },
            name="Portal referensi",
            story_height=3.5,
        )
        loads = {3: (20.0e3, -10.0e3, 0.0), 4: (0.0, -5.0e3, 0.0)}
        solution = solve_linear_frame(model, loads)

        # Momen reaksi + momen dari beban terhadap titik asal harus nol.
        moment = 0.0
        for tag, (fx, fy, mz) in loads.items():
            node = model.get_node(tag)
            moment += mz + node.x * fy - node.y * fx
        for tag, (rx, ry, mz) in solution.reactions.items():
            node = model.get_node(tag)
            moment += mz + node.x * ry - node.y * rx

        assert moment == pytest.approx(0.0, abs=1e-3)

    def test_beban_kosong_ditolak(self) -> None:
        model = _cantilever()
        with pytest.raises(ValueError, match="kosong"):
            solve_linear_frame(model, {})

    def test_node_tidak_dikenal_ditolak(self) -> None:
        model = _cantilever()
        with pytest.raises(ValueError, match="tidak ada"):
            solve_linear_frame(model, {99: (1.0, 0.0, 0.0)})

    def test_nilai_bukan_bilangan_ditolak(self) -> None:
        model = _cantilever()
        with pytest.raises(ValueError):
            solve_linear_frame(model, {2: (math.nan, 0.0, 0.0)})
