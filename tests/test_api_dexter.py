"""Tes rute API Dexter: standar, panduan, proyek, estimasi."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from structcollapse.api.app import create_app


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    """Klien uji dengan database SQLite sementara."""
    return TestClient(create_app(web_dist=None, db_url=f"sqlite:///{tmp_path / 't.db'}"))


def test_standar(client: TestClient) -> None:
    r = client.get("/api/standar")
    assert r.status_code == 200
    kode = {s["kode"] for s in r.json()}
    assert kode == {"SNI 1727", "SNI 1726", "SNI 2847", "SNI 1729", "SNI 8460"}
    assert all(s["status_verifikasi"] == "perlu_konfirmasi" for s in r.json())


def test_panduan_list_dan_detail(client: TestClient) -> None:
    r = client.get("/api/panduan")
    assert r.status_code == 200
    assert len(r.json()) == 6
    assert client.get("/api/panduan/kolom").status_code == 200
    assert client.get("/api/panduan/tidak-ada").status_code == 404


def test_buat_proyek_dan_ambil(client: TestClient) -> None:
    payload = {
        "nama": "Rumah Uji",
        "fungsi": "rumah_tinggal",
        "provinsi": "Jawa Tengah",
        "kabupaten": "Semarang",
        "luas_m2": 100.0,
        "jumlah_lantai": 2,
        "tinggi_lantai_m": 3.2,
        "sistem_struktur": "rangka_beton",
        "catatan": "",
    }
    r = client.post("/api/proyek", json=payload)
    assert r.status_code == 201
    pid = r.json()["id"]
    got = client.get(f"/api/proyek/{pid}")
    assert got.status_code == 200 and got.json()["nama"] == "Rumah Uji"


def test_proyek_tidak_valid_422(client: TestClient) -> None:
    payload = {
        "nama": "",
        "fungsi": "rumah_tinggal",
        "provinsi": "x",
        "kabupaten": "y",
        "luas_m2": 0,
        "jumlah_lantai": 0,
        "tinggi_lantai_m": 0,
        "sistem_struktur": "z",
        "catatan": "",
    }
    assert client.post("/api/proyek", json=payload).status_code == 422


def test_estimasi_ada_disclaimer(client: TestClient) -> None:
    r = client.post("/api/estimasi", json={"luas_m2": 100.0, "jumlah_lantai": 2})
    assert r.status_code == 200
    body = r.json()
    assert body["perkiraan_awal"] is True
    assert body["disclaimer"]
    assert body["lines"]
