"""Tes galeri gaya arsitektur Dexter dan ilustrasi SVG CC0."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from structcollapse.api.app import create_app
from structcollapse.architecture.styles import (
    ARCHITECTURE_STYLES,
    get_style,
    list_styles,
)

_SLUG = {
    "tropis",
    "minimalis",
    "industrial",
    "klasik",
    "kontemporer",
    "batak",
    "melayu",
    "minangkabau",
    "joglo",
}
_SVG_DIR = Path(__file__).resolve().parents[1] / "web" / "public" / "gaya"


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    return TestClient(
        create_app(
            web_dist=None,
            db_url=f"sqlite:///{tmp_path / 'arsitektur.db'}",
            secret_key="uji",
        )
    )


def test_sembilan_gaya_dan_kategori() -> None:
    assert {s.slug for s in ARCHITECTURE_STYLES} == _SLUG
    assert len(ARCHITECTURE_STYLES) == 9
    for s in ARCHITECTURE_STYLES:
        assert s.nama.strip()
        assert s.kategori in {"tropis", "modern", "nusantara"}, s.slug
        assert s.ringkasan.strip()
        assert s.sejarah.strip()
        assert s.ciri_khas
        assert all(item.strip() for item in s.ciri_khas)
        assert s.material_umum
        assert all(item.strip() for item in s.material_umum)
        assert s.respons_iklim.strip()
        assert s.elemen_dekoratif
        assert all(item.strip() for item in s.elemen_dekoratif)
        assert s.elemen_struktural
        assert all(item.strip() for item in s.elemen_struktural)
        assert s.sumber_catatan.strip()
        assert "CC0" in s.lisensi_gambar
        assert s.gambar_url == f"/gaya/{s.slug}.svg"


def test_elemen_dekoratif_dan_struktural_terpisah() -> None:
    for s in ARCHITECTURE_STYLES:
        assert set(s.elemen_dekoratif).isdisjoint(set(s.elemen_struktural)), s.slug


def test_semua_svg_ada_valid_dan_cc0() -> None:
    for s in ARCHITECTURE_STYLES:
        path = _SVG_DIR / f"{s.slug}.svg"
        assert path.is_file(), s.slug
        teks = path.read_text(encoding="utf-8")
        assert "CC0" in teks, s.slug
        assert "<svg" in teks, s.slug
        root = ET.fromstring(teks)
        assert root.tag.endswith("svg"), s.slug
        assert root.attrib.get("viewBox"), s.slug


def test_list_dan_get_style() -> None:
    daftar = list_styles()
    assert len(daftar) == 9
    assert get_style("joglo") is not None
    assert get_style("joglo").nama  # type: ignore[union-attr]
    assert get_style("tidak_ada") is None
    daftar.pop()
    assert len(list_styles()) == 9


def test_api_gaya_list_detail_dan_404(client: TestClient) -> None:
    r = client.get("/api/arsitektur/gaya")
    assert r.status_code == 200
    body = r.json()
    assert len(body) == 9
    assert {s["slug"] for s in body} == _SLUG
    for s in body:
        assert s["gambar_url"] == f"/gaya/{s['slug']}.svg"
        assert "CC0" in s["lisensi_gambar"]
        assert s["sejarah"]
        assert s["elemen_dekoratif"]
        assert s["elemen_struktural"]
    detail = client.get("/api/arsitektur/gaya/minangkabau")
    assert detail.status_code == 200
    assert detail.json()["slug"] == "minangkabau"
    assert detail.json()["kategori"] == "nusantara"
    assert client.get("/api/arsitektur/gaya/tidak-ada").status_code == 404
