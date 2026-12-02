"""Unit test untuk geometri dan matriks transformasi (tanpa solver)."""

from __future__ import annotations

import math

import pytest

from structcollapse.core.geometry import (
    FrameElement,
    Node,
    direction_cosines,
    element_angle_deg,
    element_length,
    transformation_matrix,
)


class TestNode:
    def test_tag_harus_positif(self) -> None:
        with pytest.raises(ValueError):
            Node(tag=0, x=0.0, y=0.0)

    def test_as_tuple(self) -> None:
        assert Node(1, 2.5, -3.0).as_tuple() == (2.5, -3.0)


class TestFrameElement:
    def test_node_sama_ditolak(self) -> None:
        with pytest.raises(ValueError):
            FrameElement(tag=1, node_i=1, node_j=1)

    def test_tipe_elemen_tidak_dikenal_ditolak(self) -> None:
        with pytest.raises(ValueError):
            FrameElement(tag=1, node_i=1, node_j=2, element_type="pelat")


class TestLength:
    def test_panjang_horizontal(self) -> None:
        a, b = Node(1, 0.0, 0.0), Node(2, 6.0, 0.0)
        assert element_length(a, b) == pytest.approx(6.0)

    def test_panjang_vertikal(self) -> None:
        a, b = Node(1, 0.0, 0.0), Node(2, 0.0, 3.5)
        assert element_length(a, b) == pytest.approx(3.5)

    def test_panjang_diagonal_3_4_5(self) -> None:
        a, b = Node(1, 0.0, 0.0), Node(2, 3.0, 4.0)
        assert element_length(a, b) == pytest.approx(5.0)

    def test_panjang_nol_ditolak(self) -> None:
        a = Node(1, 1.0, 1.0)
        b = Node(2, 1.0, 1.0)
        with pytest.raises(ValueError):
            element_length(a, b)


class TestAngle:
    def test_balok_horizontal_sudut_nol(self) -> None:
        assert element_angle_deg(Node(1, 0.0, 0.0), Node(2, 5.0, 0.0)) == pytest.approx(0.0)

    def test_kolom_vertikal_sudut_90(self) -> None:
        assert element_angle_deg(Node(1, 0.0, 0.0), Node(2, 0.0, 3.0)) == pytest.approx(90.0)

    def test_elemen_arah_negatif_x_sudut_180(self) -> None:
        assert abs(element_angle_deg(Node(1, 0.0, 0.0), Node(2, -5.0, 0.0))) == pytest.approx(180.0)


class TestDirectionCosines:
    def test_balok_horizontal(self) -> None:
        c, s = direction_cosines(Node(1, 0.0, 0.0), Node(2, 6.0, 0.0))
        assert c == pytest.approx(1.0)
        assert s == pytest.approx(0.0)

    def test_kolom_vertikal(self) -> None:
        c, s = direction_cosines(Node(1, 0.0, 0.0), Node(2, 0.0, 4.0))
        assert c == pytest.approx(0.0, abs=1e-12)
        assert s == pytest.approx(1.0)

    def test_diagonal_3_4_5(self) -> None:
        c, s = direction_cosines(Node(1, 0.0, 0.0), Node(2, 3.0, 4.0))
        assert c == pytest.approx(0.6)
        assert s == pytest.approx(0.8)


class TestTransformationMatrix:
    """Matriks T harus ortogonal (T * T^T = I) untuk semua orientasi.

    Sifat ini adalah verifikasi matematis yang kuat: matriks transformasi
    koordinat elemen rangka 2D adalah matriks rotasi blok-diagonal.
    """

    def _check_orthogonal(self, t: tuple[tuple[float, ...], ...]) -> None:
        n = len(t)
        for i in range(n):
            for j in range(n):
                dot = sum(t[k][i] * t[k][j] for k in range(n))
                expected = 1.0 if i == j else 0.0
                assert dot == pytest.approx(expected, abs=1e-12)

    def test_horizontal_ortogonal(self) -> None:
        self._check_orthogonal(transformation_matrix(Node(1, 0.0, 0.0), Node(2, 5.0, 0.0)))

    def test_vertikal_ortogonal(self) -> None:
        self._check_orthogonal(transformation_matrix(Node(1, 0.0, 0.0), Node(2, 0.0, 5.0)))

    def test_diagonal_ortogonal(self) -> None:
        self._check_orthogonal(transformation_matrix(Node(1, 1.0, 2.0), Node(2, 4.0, 6.0)))

    def test_balok_horizontal_memetakan_uy_ke_lokal(self) -> None:
        """Untuk elemen horizontal, perpindahan global uy = perpindahan lokal v."""
        t = transformation_matrix(Node(1, 0.0, 0.0), Node(2, 5.0, 0.0))
        # Baris kedua (transversal lokal) dari blok node i.
        v_local = t[1][0] * 0.0 + t[1][1] * 0.7 + t[1][2] * 0.0
        assert v_local == pytest.approx(0.7)

    def test_elemen_45_derajat(self) -> None:
        c, s = direction_cosines(Node(1, 0.0, 0.0), Node(2, 1.0, 1.0))
        assert c == pytest.approx(math.cos(math.pi / 4))
        assert s == pytest.approx(math.sin(math.pi / 4))
