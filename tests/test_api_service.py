"""Tes service analisis 3D untuk API."""

import pytest

from structcollapse import DISCLAIMER_ID
from structcollapse.api.schemas import demo_request
from structcollapse.api.service import analyze_request


def test_analisis_demo_seimbang() -> None:
    out = analyze_request(demo_request())
    assert len(out.model.nodes) == 18
    assert len(out.model.elements) == 33
    assert out.summary.total_fx == pytest.approx(-15_000.0, rel=1e-6)
    assert out.summary.total_fy == pytest.approx(240_000.0, rel=1e-6)
    assert out.summary.max_displacement > 0
    assert out.disclaimer == DISCLAIMER_ID
    assert out.solver == "OpenSeesPy"


def test_lateral_arah_z() -> None:
    req = demo_request()
    req.loads.lateral_direction = "Z"
    out = analyze_request(req)
    assert out.summary.total_fz == pytest.approx(-15_000.0, rel=1e-6)


def test_disclaimer_memuat_kalimat_wajib() -> None:
    assert DISCLAIMER_ID.startswith(
        "Alat bantu analisis awal. Tidak menggantikan perhitungan dan "
        "pengesahan insinyur sipil bersertifikat."
    )


def test_tumpuan_pinned_dan_ringkasan_geometri() -> None:
    req = demo_request()
    req.config.support_type = "pinned"
    out = analyze_request(req)
    assert out.summary.story_count == 2
    assert out.summary.height == pytest.approx(7.0)
    assert len(out.reactions) == 6
    assert out.summary.total_fy == pytest.approx(240_000.0, rel=1e-6)
