"""Tes autentikasi akun dan kepemilikan proyek Dexter."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from structcollapse.api.app import create_app
from structcollapse.auth.security import hash_password, verify_password

DAFTAR = {"email": "ani@example.com", "nama": "Ani", "password": "rahasia123"}
MASUK = {"email": "ani@example.com", "password": "rahasia123"}
PROYEK = {
    "nama": "Rumah Ani",
    "fungsi": "rumah_tinggal",
    "provinsi": "Jawa Tengah",
    "kabupaten": "Semarang",
    "luas_m2": 100.0,
    "jumlah_lantai": 2,
    "tinggi_lantai_m": 3.2,
    "sistem_struktur": "rangka_beton",
    "catatan": "",
}


@pytest.fixture()
def app(tmp_path: Path):
    """Aplikasi uji dengan DB sementara dan secret tetap."""
    return create_app(
        web_dist=None,
        db_url=f"sqlite:///{tmp_path / 'auth.db'}",
        secret_key="rahasia-uji",
    )


@pytest.fixture()
def client(app):
    return TestClient(app)


def test_hash_kata_sandi_bukan_teks_biasa() -> None:
    hashed = hash_password("rahasia123")
    assert hashed != "rahasia123"
    assert hashed.startswith("$2")
    assert verify_password("rahasia123", hashed) is True
    assert verify_password("salah", hashed) is False


def test_daftar_set_sesi_dan_saya(client: TestClient) -> None:
    r = client.post("/api/auth/daftar", json=DAFTAR)
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "ani@example.com"
    assert body["nama"] == "Ani"
    assert "password" not in body and "password_hash" not in body

    saya = client.get("/api/auth/saya")
    assert saya.status_code == 200
    assert saya.json()["user"]["email"] == "ani@example.com"


def test_daftar_email_duplikat_409(client: TestClient) -> None:
    assert client.post("/api/auth/daftar", json=DAFTAR).status_code == 201
    r = client.post(
        "/api/auth/daftar",
        json={"email": "ANI@Example.com", "nama": "Ani 2", "password": "rahasia123"},
    )
    assert r.status_code == 409
    assert "sudah terdaftar" in r.json()["detail"]


@pytest.mark.parametrize(
    ("payload", "pesan"),
    [
        ({"email": "bukan-email", "nama": "Ani", "password": "rahasia123"}, "email"),
        ({"email": "a@b.com", "nama": "", "password": "rahasia123"}, "nama"),
        ({"email": "a@b.com", "nama": "Ani", "password": "pendek"}, "minimal 8"),
    ],
)
def test_daftar_tidak_valid_422(client: TestClient, payload: dict, pesan: str) -> None:
    r = client.post("/api/auth/daftar", json=payload)
    assert r.status_code == 422
    assert pesan in r.json()["detail"]


def test_masuk_salah_401(client: TestClient) -> None:
    client.post("/api/auth/daftar", json=DAFTAR)
    client.post("/api/auth/keluar")
    r = client.post("/api/auth/masuk", json={"email": "ani@example.com", "password": "salah999"})
    assert r.status_code == 401
    assert "salah" in r.json()["detail"]


def test_masuk_benar_dan_keluar(client: TestClient) -> None:
    client.post("/api/auth/daftar", json=DAFTAR)
    assert client.post("/api/auth/keluar").json() == {"ok": True}
    assert client.get("/api/auth/saya").json() == {"user": None}
    r = client.post("/api/auth/masuk", json=MASUK)
    assert r.status_code == 200 and r.json()["nama"] == "Ani"
    assert client.get("/api/auth/saya").json()["user"]["email"] == "ani@example.com"


def test_proyek_milik_pengguna_terisolasi(app) -> None:
    a = TestClient(app)
    b = TestClient(app)
    anonim = TestClient(app)
    a.post("/api/auth/daftar", json=DAFTAR)
    b.post(
        "/api/auth/daftar",
        json={"email": "budi@example.com", "nama": "Budi", "password": "rahasia456"},
    )

    buat = a.post("/api/proyek", json=PROYEK)
    assert buat.status_code == 201
    pid = buat.json()["id"]

    assert a.get(f"/api/proyek/{pid}").status_code == 200
    daftar_a = a.get("/api/proyek")
    assert daftar_a.status_code == 200
    assert [p["id"] for p in daftar_a.json()] == [pid]
    assert daftar_a.json()[0]["nama"] == "Rumah Ani"

    assert b.get("/api/proyek").json() == []
    assert b.get(f"/api/proyek/{pid}").status_code == 404
    assert anonim.get(f"/api/proyek/{pid}").status_code == 401
    assert anonim.get("/api/proyek").status_code == 401


def test_proyek_anonim_lama_tetap_jalan(app) -> None:
    anonim = TestClient(app)
    buat = anonim.post("/api/proyek", json=PROYEK)
    assert buat.status_code == 201
    assert anonim.get(f"/api/proyek/{buat.json()['id']}").status_code == 200
    assert anonim.get("/api/proyek").status_code == 401
