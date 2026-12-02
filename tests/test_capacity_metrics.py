"""Unit test untuk analisis kurva kapasitas (tanpa solver).

Tes di sini memakai kurva sintetis dengan bentuk yang diketahui, sehingga
titik leleh, daktilitas, dan degradasi bisa dihitung tangan.

Kurva bilinear ideal (elastis-perfectly-plastic):
    d < d_y : V = K0 * d
    d >= d_y: V = V_y            (konstan)
Untuk kurva ini, leleh eksak diketahui = (d_y, V_y), dan KEDUA metode
leleh efektif (sekant 75% dan energi sama) seharusnya memberi hasil
yang sama dengan nilai eksak tersebut. Ini uji yang kuat.
"""

from __future__ import annotations

import pytest

from structcollapse.analysis.capacity import (
    YieldMethod,
    capacity_metrics,
    compare_yield_methods,
    find_yield_point_equal_energy,
    find_yield_point_secant_75,
    initial_stiffness,
)
from structcollapse.engine.results import PushoverPoint


def bilinear_curve(
    k0: float, v_y: float, n_yield: int = 5, n_post: int = 10
) -> list[PushoverPoint]:
    """Buat kurva bilinear elastis-perfectly-plastic.

    Args:
        k0: Kekakuan awal (N/m).
        v_y: Gaya leleh (N).
        n_yield: Jumlah titik pada cabang elastis.
        n_post: Jumlah titik pada dataran plastis.

    Returns:
        Daftar PushoverPoint.
    """
    d_y = v_y / k0
    pts: list[PushoverPoint] = [PushoverPoint(0, 0.0, 0.0, 0.0)]
    step = 1
    for k in range(1, n_yield + 1):
        d = d_y * k / n_yield
        pts.append(PushoverPoint(step, d, k0 * d, d / 10.0))
        step += 1
    for k in range(1, n_post + 1):
        d = d_y * (1.0 + k / n_post)
        pts.append(PushoverPoint(step, d, v_y, d / 10.0))
        step += 1
    return pts


class TestInitialStiffness:
    def test_dari_dua_titik_pertama(self) -> None:
        pts = [
            PushoverPoint(0, 0.0, 0.0, 0.0),
            PushoverPoint(1, 0.001, 1000.0, 0.0),
            PushoverPoint(2, 0.002, 1800.0, 0.0),
        ]
        # Dua titik KONVERGEN pertama adalah (0.001, 1000) dan (0.002, 1800):
        # titik (0,0) memiliki base_shear = 0 sehingga dibuang oleh _converged.
        assert initial_stiffness(pts) == pytest.approx((1800.0 - 1000.0) / (0.002 - 0.001))

    def test_kurva_terlalu_pendek(self) -> None:
        assert initial_stiffness([PushoverPoint(0, 0.0, 0.0, 0.0)]) == 0.0


class TestYieldSecant75:
    def test_bilinear_memberi_leleh_eksak(self) -> None:
        """Untuk kurva bilinear, 75% V_max ada tepat di cabang elastis."""
        k0, v_y = 1.0e6, 100.0e3
        pts = bilinear_curve(k0, v_y)
        result = find_yield_point_secant_75(pts)
        assert result is not None
        d_y, v = result
        assert d_y == pytest.approx(v_y / k0, rel=0.10)
        assert v == pytest.approx(v_y)

    def test_kurva_terlalu_pendek(self) -> None:
        assert find_yield_point_secant_75([PushoverPoint(0, 0.0, 0.0, 0.0)]) is None


class TestYieldEqualEnergy:
    def test_bilinear_memberi_leleh_eksak(self) -> None:
        """Metode energi sama harus kembali ke (d_y, V_y) untuk kurva bilinear.

        Aktivitas yang sama: untuk kurva bilinear sempurna, luas di bawah
        kurva = 0.5*d_y*V_y + V_y*(d_u - d_y). Bilinear dengan K0 dan V_y
        yang sama menutup area yang sama persis, jadi solusi akar kuadrat
        harus kembali ke d_y.
        """
        k0, v_y = 1.0e6, 100.0e3
        pts = bilinear_curve(k0, v_y, n_yield=20, n_post=20)
        result = find_yield_point_equal_energy(pts)
        assert result is not None
        d_y, v = result
        assert d_y == pytest.approx(v_y / k0, rel=0.15)
        assert v == pytest.approx(v_y, rel=0.15)


class TestCapacityMetrics:
    def test_bilinear(self) -> None:
        k0, v_y = 1.0e6, 100.0e3
        pts = bilinear_curve(k0, v_y, n_yield=20, n_post=20)
        metrics = capacity_metrics(pts)
        assert metrics is not None
        assert metrics.initial_stiffness == pytest.approx(k0, rel=0.01)
        assert metrics.max_base_shear == pytest.approx(v_y)
        assert metrics.yield_method is YieldMethod.SECANT_75
        # Kurva perfectly plastic: d_u = 2*d_y -> mu sekitar 2.
        assert metrics.ductility == pytest.approx(2.0, rel=0.15)

    def test_kurva_menurun_menandakan_degradasi(self) -> None:
        """Kurva yang turun 30% setelah puncak harus terdeteksi degradasi."""
        k0, v_y = 1.0e6, 100.0e3
        pts = bilinear_curve(k0, v_y)
        pts.append(PushoverPoint(len(pts), pts[-1].control_displacement * 1.2, v_y * 0.7, 0.01))
        metrics = capacity_metrics(pts)
        assert metrics is not None
        assert metrics.post_peak_drop_ratio == pytest.approx(0.30, abs=0.01)
        assert metrics.has_strength_degradation is True

    def test_daktilitas_rendah_ditandai_getas(self) -> None:
        """Kurva yang gagal tepat setelah leleh -> daktilitas < 2 -> getas."""
        k0, v_y = 1.0e6, 100.0e3
        d_y = v_y / k0
        pts = [
            PushoverPoint(0, 0.0, 0.0, 0.0),
            PushoverPoint(1, d_y * 0.5, v_y * 0.5, 0.0),
            PushoverPoint(2, d_y * 0.9, v_y * 0.9, 0.0),
            PushoverPoint(3, d_y * 1.05, v_y, 0.0),
            PushoverPoint(4, d_y * 1.1, v_y * 0.5, 0.0),
        ]
        metrics = capacity_metrics(pts)
        assert metrics is not None
        assert metrics.is_brittle is True

    def test_kurva_tidak_valid(self) -> None:
        assert capacity_metrics([PushoverPoint(0, 0.0, 0.0, 0.0)]) is None

    def test_metode_energi_sama(self) -> None:
        pts = bilinear_curve(1.0e6, 100.0e3, n_yield=20, n_post=20)
        metrics = capacity_metrics(pts, method=YieldMethod.EQUAL_ENERGY)
        assert metrics is not None
        assert metrics.yield_method is YieldMethod.EQUAL_ENERGY


class TestCompareYieldMethods:
    def test_dua_metode_dilaporkan(self) -> None:
        pts = bilinear_curve(1.0e6, 100.0e3, n_yield=20, n_post=20)
        methods = compare_yield_methods(pts)
        assert "secant_75" in methods
        assert "equal_energy" in methods
        # Untuk kurva bilinear, kedua metode harus berdekatan.
        dy_a, _ = methods["secant_75"]
        dy_b, _ = methods["equal_energy"]
        assert dy_a == pytest.approx(dy_b, rel=0.20)

    def test_onset_sendi_plastis_terdeteksi(self) -> None:
        pts = bilinear_curve(1.0e6, 100.0e3)
        # Rasio 0.5 berarti rotasi plastis = 0.5 * theta_y -> SUDAH leleh,
        # sehingga onset terdeteksi di langkah 3, bukan 4.
        # Yang diuji adalah "langkah pertama saat sendi meleleh".
        pts[3] = PushoverPoint(
            3,
            pts[3].control_displacement,
            pts[3].base_shear,
            pts[3].drift_ratio,
            max_hinge_rotation_ratio=0.5,
        )
        pts[4] = PushoverPoint(
            4,
            pts[4].control_displacement,
            pts[4].base_shear,
            pts[4].drift_ratio,
            max_hinge_rotation_ratio=1.5,
        )
        metrics = capacity_metrics(pts)
        assert metrics is not None
        assert metrics.plastic_hinge_onset_step == 3

    def test_tidak_ada_sendi_leleh(self) -> None:
        pts = bilinear_curve(1.0e6, 100.0e3)
        metrics = capacity_metrics(pts)
        assert metrics is not None
        assert metrics.plastic_hinge_onset_step is None
