import numpy as np
import pytest

from structcollapse.core.geometry3d import (
    Node3D,
    element_length_3d,
    local_axes,
    transformation_matrix_3d,
)


def test_panjang_elemen_3d() -> None:
    a = Node3D(1, 0.0, 0.0, 0.0)
    b = Node3D(2, 3.0, 4.0, 12.0)
    assert element_length_3d(a, b) == pytest.approx(13.0)


def test_sumbu_lokal_balok_x() -> None:
    x, y, z = local_axes(Node3D(1, 0, 0, 0), Node3D(2, 3, 0, 0))
    assert x == pytest.approx((1.0, 0.0, 0.0))
    assert y == pytest.approx((0.0, 1.0, 0.0))
    assert z == pytest.approx((0.0, 0.0, 1.0))


def test_sumbu_lokal_balok_z() -> None:
    x, y, z = local_axes(Node3D(1, 0, 0, 0), Node3D(2, 0, 0, 3))
    assert x == pytest.approx((0.0, 0.0, 1.0))
    assert y == pytest.approx((0.0, 1.0, 0.0))
    assert z == pytest.approx((-1.0, 0.0, 0.0))


def test_sumbu_lokal_kolom_y() -> None:
    x, y, z = local_axes(Node3D(1, 0, 0, 0), Node3D(2, 0, 3, 0))
    assert x == pytest.approx((0.0, 1.0, 0.0))
    assert y == pytest.approx((-1.0, 0.0, 0.0))
    assert z == pytest.approx((0.0, 0.0, 1.0))


def test_matriks_transformasi_ortogonal() -> None:
    a = Node3D(1, 0, 0, 0)
    b = Node3D(2, 2, 3, 6)
    t = np.array(transformation_matrix_3d(a, b))
    assert t.shape == (12, 12)
    assert np.allclose(t @ t.T, np.eye(12), atol=1e-12)


def test_vektor_referensi_sejajar_tidak_menghasilkan_nan() -> None:
    a = Node3D(1, 0, 0, 0)
    b = Node3D(2, 3, 0, 0)
    x, y, z = local_axes(a, b, reference_vector=(1.0, 0.0, 0.0))
    assert np.isfinite([*x, *y, *z]).all()
    assert np.dot(x, y) == pytest.approx(0.0, abs=1e-12)
    assert np.dot(x, z) == pytest.approx(0.0, abs=1e-12)
    assert np.dot(y, z) == pytest.approx(0.0, abs=1e-12)


def test_vektor_referensi_nol_ditolak() -> None:
    with pytest.raises(ValueError, match="referensi"):
        local_axes(Node3D(1, 0, 0, 0), Node3D(2, 3, 0, 0), (0.0, 0.0, 0.0))
