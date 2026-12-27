"""Tes API /api/studikasus (Tahap A Studi Kasus Rumah Saya)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from structcollapse.api.app import create_app
from structcollapse.studikasus.model import KETENTUAN_LOKAL

BUDI = {
    "nama": "Rumah Budi",
    "alamat": "Jl. Melati No. 10, Medan",
    "latitude": 3.5952,
    "longitude": 98.6722,
    "sumber_koordinat": "peta",
    "panjang_m": 15.0,
    "lebar_m": 10.0,
    "arah_hadap": "utara",
    "kemiringan": "datar",
    "riwayat_banjir": "tidak_pernah",
    "catatan": "Lahan kosong.",
}
ANI = {"email": "ani@example.com", "nama": "Ani", "password": "rahasia123"}
BUDI_AKUN = {"email": "budi@example.com", "nama": "Budi", "password": "rahasia456"}


@pytest.fixture()
def app(tmp_path: Path):
    return create_app(
        web_dist=None,
        db_url=f"sqlite:///{tmp_path / 'studi.db'}",
        secret_key="rahasia-uji",
    )


def _login(client: TestClient, akun: dict) -> None:
    r = client.post("/api/auth/daftar", json=akun)
    assert r.status_code == 201


def test_tanpa_sesi_401(app) -> None:
    anonim = TestClient(app)
    assert anonim.get("/api/studikasus").status_code == 401
    r = anonim.post("/api/studikasus", json=BUDI)
    assert r.status_code == 401
    assert "masuk" in r.json()["detail"].lower()
    assert anonim.get("/api/studikasus/1").status_code == 401
    assert anonim.patch("/api/studikasus/1", json={"nama": "X"}).status_code == 401
    assert anonim.delete("/api/studikasus/1").status_code == 401


def test_buat_dan_lihat_detail(app) -> None:
    client = TestClient(app)
    _login(client, ANI)

    r = client.post("/api/studikasus", json=BUDI)
    assert r.status_code == 201
    body = r.json()
    assert body["nama"] == "Rumah Budi"
    assert body["alamat"] == "Jl. Melati No. 10, Medan"
    assert body["panjang_m"] == 15.0 and body["lebar_m"] == 10.0
    assert body["latitude"] == 3.5952 and body["longitude"] == 98.6722
    assert body["sumber_koordinat"] == "peta"
    assert body["ketentuan_lokal"] == KETENTUAN_LOKAL
    sid = body["id"]

    detail = client.get(f"/api/studikasus/{sid}")
    assert detail.status_code == 200
    assert detail.json()["ketentuan_lokal"] == KETENTUAN_LOKAL
    assert detail.json()["nama"] == "Rumah Budi"


def test_default_riwayat_banjir_dan_koordinat_kosong(app) -> None:
    client = TestClient(app)
    _login(client, ANI)
    payload = dict(BUDI)
    payload.pop("riwayat_banjir")
    payload.pop("latitude")
    payload.pop("longitude")
    payload.pop("sumber_koordinat")
    r = client.post("/api/studikasus", json=payload)
    assert r.status_code == 201
    body = r.json()
    assert body["riwayat_banjir"] == "tidak_tahu"
    assert body["latitude"] is None and body["sumber_koordinat"] is None


def test_daftar_hanya_milik_sendiri_dan_terbaru_dulu(app) -> None:
    a = TestClient(app)
    b = TestClient(app)
    _login(a, ANI)
    _login(b, BUDI_AKUN)

    first = a.post("/api/studikasus", json=BUDI).json()["id"]
    second = a.post("/api/studikasus", json={**BUDI, "nama": "Rumah Kedua"}).json()["id"]

    daftar = a.get("/api/studikasus")
    assert daftar.status_code == 200
    isi = daftar.json()
    assert [item["id"] for item in isi] == [second, first]
    assert set(isi[0]) == {"id", "nama", "alamat", "panjang_m", "lebar_m", "diperbarui_pada"}
    datetime.fromisoformat(isi[0]["diperbarui_pada"])

    assert b.get("/api/studikasus").json() == []
    assert b.get(f"/api/studikasus/{first}").status_code == 404
    assert b.patch(f"/api/studikasus/{first}", json={"nama": "Bajak"}).status_code == 404
    assert b.delete(f"/api/studikasus/{first}").status_code == 404
    assert a.get(f"/api/studikasus/{first}").status_code == 200


def test_patch_subset_dan_kosongkan_koordinat(app) -> None:
    client = TestClient(app)
    _login(client, ANI)
    sid = client.post("/api/studikasus", json=BUDI).json()["id"]

    r = client.patch(f"/api/studikasus/{sid}", json={"nama": "Rumah Budi Baru", "panjang_m": 12.5})
    assert r.status_code == 200
    body = r.json()
    assert body["nama"] == "Rumah Budi Baru"
    assert body["panjang_m"] == 12.5
    assert body["lebar_m"] == 10.0 and body["latitude"] == 3.5952

    r2 = client.patch(f"/api/studikasus/{sid}", json={"latitude": None, "longitude": None})
    assert r2.status_code == 200
    assert r2.json()["latitude"] is None and r2.json()["longitude"] is None
    assert r2.json()["sumber_koordinat"] is None

    r3 = client.patch(f"/api/studikasus/{sid}", json={"latitude": 3.6, "longitude": 98.7})
    assert r3.status_code == 200
    assert r3.json()["sumber_koordinat"] == "koreksi"


@pytest.mark.parametrize(
    "payload",
    [
        {"latitude": None},
        {"longitude": None},
        {"latitude": 3.5, "longitude": None},
        {"sumber_koordinat": "gps"},
        {"warna": "merah"},
        {},
        {"panjang_m": 0},
        {"nama": ""},
    ],
)
def test_patch_tidak_valid_422(app, payload: dict) -> None:
    client = TestClient(app)
    _login(client, ANI)
    sid = client.post("/api/studikasus", json=BUDI).json()["id"]
    r = client.patch(f"/api/studikasus/{sid}", json=payload)
    assert r.status_code == 422


@pytest.mark.parametrize(
    "payload",
    [
        {**BUDI, "panjang_m": 0},
        {**BUDI, "panjang_m": "abc"},
        {**BUDI, "arah_hadap": "x"},
        {**BUDI, "nama": ""},
        {**BUDI, "nama": "a" * 121},
        {**BUDI, "catatan": "a\x00b"},
        {**BUDI, "latitude": 91},
        {**BUDI, "warna": "merah"},
        {**BUDI, "lebar_m": 1001},
    ],
)
def test_post_tidak_valid_422(app, payload: dict) -> None:
    client = TestClient(app)
    _login(client, ANI)
    r = client.post("/api/studikasus", json=payload)
    assert r.status_code == 422


def test_hapus_permanen(app) -> None:
    client = TestClient(app)
    _login(client, ANI)
    sid = client.post("/api/studikasus", json=BUDI).json()["id"]

    r = client.delete(f"/api/studikasus/{sid}")
    assert r.status_code == 204
    assert client.get(f"/api/studikasus/{sid}").status_code == 404
    assert client.get("/api/studikasus").json() == []
    assert client.delete(f"/api/studikasus/{sid}").status_code == 404


def test_studi_budi_medan(app) -> None:
    client = TestClient(app)
    _login(client, ANI)
    r = client.post("/api/studikasus", json=BUDI)
    assert r.status_code == 201
    body = r.json()
    assert body["nama"] == "Rumah Budi"
    assert "Medan" in body["alamat"]
    assert body["panjang_m"] == 15.0 and body["lebar_m"] == 10.0
    assert body["ketentuan_lokal"]["status"] == "perlu_dicek_ke_dinas_terkait"
