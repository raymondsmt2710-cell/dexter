"""Tes perluasan geologi/tanah: sumber resmi, kartu bahaya, dan skrining pondasi."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from structcollapse.api.app import create_app
from structcollapse.geotech.official_sources import OFFICIAL_SOURCES, list_sources

_BAHAYA = {"geologi", "gempa", "banjir", "longsor", "likuefaksi"}


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    return TestClient(
        create_app(
            web_dist=None,
            db_url=f"sqlite:///{tmp_path / 'geotech.db'}",
            secret_key="uji",
        )
    )


def test_registry_sumber_resmi_lengkap_dan_https() -> None:
    assert len(OFFICIAL_SOURCES) >= 7
    nama = " ".join(s.nama.lower() for s in OFFICIAL_SOURCES)
    for kata in (
        "inarisk",
        "badan geologi",
        "mbg",
        "magma",
        "bmkg",
        "patgtl",
        "artesis",
    ):
        assert kata in nama, kata
    for s in OFFICIAL_SOURCES:
        assert s.url.startswith("https://")
        assert s.izin_penggunaan == "belum terverifikasi"
        assert s.kegunaan.strip()


def test_setiap_jenis_bahaya_punya_sumber_resmi() -> None:
    for jenis in _BAHAYA:
        sumber = list_sources(jenis)
        assert sumber, jenis
        assert all(jenis in s.jenis for s in sumber)


def test_endpoint_sumber_geologi(client: TestClient) -> None:
    r = client.get("/api/geologi/sumber")
    assert r.status_code == 200
    body = r.json()
    assert len(body) == len(OFFICIAL_SOURCES)
    assert all(item["izin_penggunaan"] == "belum terverifikasi" for item in body)
    assert all(item["url"].startswith("https://") for item in body)
