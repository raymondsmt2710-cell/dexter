"""Tes ketahanan input API dan laporan (angka tidak hingga, teks, ekspor)."""

from __future__ import annotations

import json
from io import BytesIO
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from sqlalchemy.engine import make_url

from structcollapse.api.app import create_app
from structcollapse.assessment.project import ProjectInput, validate_project
from structcollapse.estimate.estimate import estimate_material
from structcollapse.estimate.prices import DEFAULT_PRICES, PriceItem, validate_price
from structcollapse.estimate.rab import susun_rab
from structcollapse.material.calculator import hitung_mortar, hitung_volume_kolom
from structcollapse.report.laporan import buat_laporan_excel, buat_laporan_pdf

PROYEK = {
    "nama": "Rumah Uji",
    "fungsi": "rumah_tinggal",
    "provinsi": "Jawa Tengah",
    "kabupaten": "Semarang",
    "luas_m2": 100.0,
    "jumlah_lantai": 2,
    "tinggi_lantai_m": 3.2,
    "sistem_struktur": "rangka_beton",
    "catatan": "catatan",
}


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    return TestClient(
        create_app(
            web_dist=None,
            db_url=f"sqlite:///{tmp_path / 'robust.db'}",
            secret_key="uji",
        )
    )


def _post_raw(client: TestClient, path: str, payload: str):
    """Kirim JSON mentah agar token NaN/Infinity tidak diubah pustaka klien."""
    return client.post(path, content=payload, headers={"content-type": "application/json"})


@pytest.mark.parametrize("nilai", ["NaN", "Infinity", "-Infinity"])
def test_rab_tolak_luas_tidak_hingga(client: TestClient, nilai: str) -> None:
    r = _post_raw(client, "/api/rab", f'{{"luas_m2": {nilai}, "jumlah_lantai": 1}}')
    assert r.status_code == 422


@pytest.mark.parametrize("nilai", ["NaN", "Infinity", "1e308"])
def test_rab_tolak_harga_tidak_hingga_atau_overflow(client: TestClient, nilai: str) -> None:
    prices = [
        {
            "material": m,
            "satuan": s,
            "wilayah": "Kota Uji",
            "harga": h,
            "sumber": "Survei uji",
            "tanggal": "2026-12-20",
        }
        for m, s, h in [
            ("beton", "m³", 1_100_000.0),
            ("besi", "kg", 16_000.0),
            ("bata", "m²", 95_000.0),
            ("semen", "kg", 1_600.0),
            ("pasir", "m³", 320_000.0),
        ]
    ]
    prices[0]["harga"] = float("nan")  # diganti literal di bawah
    raw_prices = json.dumps(prices).replace("NaN", nilai)
    r = _post_raw(
        client,
        "/api/rab",
        f'{{"luas_m2": 100.0, "jumlah_lantai": 2, "prices": {raw_prices}}}',
    )
    assert r.status_code == 422


def test_rab_tolak_overflow_volume(client: TestClient) -> None:
    r = _post_raw(client, "/api/rab", '{"luas_m2": 1e308, "jumlah_lantai": 2}')
    assert r.status_code == 422
    assert "terlalu besar" in r.json()["detail"].lower() or "tidak valid" in r.json()["detail"]


def test_estimasi_dan_kalkulator_tolak_overflow(client: TestClient) -> None:
    r = _post_raw(client, "/api/estimasi", '{"luas_m2": 1e308, "jumlah_lantai": 2}')
    assert r.status_code == 422
    r = client.post(
        "/api/kalkulator",
        json={"kolom": {"b_m": 1e200, "h_m": 1e200, "tinggi_m": 1e200, "jumlah": 1}},
    )
    assert r.status_code == 422
    with pytest.raises(ValueError, match="terlalu besar"):
        hitung_volume_kolom(1e200, 1e200, 1e200, 1)
    with pytest.raises(ValueError, match="terlalu besar"):
        hitung_mortar(1e308, 1.0, 4.0)


def test_proyek_tolak_angka_tidak_hingga(client: TestClient) -> None:
    for nilai in ("NaN", "Infinity"):
        payload = dict(PROYEK)
        raw = json.dumps(
            {**payload, "luas_m2": 1.0},
        ).replace('"luas_m2": 1.0', f'"luas_m2": {nilai}')
        r = _post_raw(client, "/api/proyek", raw)
        assert r.status_code == 422, (nilai, r.status_code, r.text)


def test_proyek_tolak_teks_panjang_dan_karakter_kontrol(client: TestClient) -> None:
    for field, value in [
        ("nama", "A" * 201),
        ("catatan", "B" * 2001),
        ("catatan", "baris\x0baneh"),
        ("nama", "nama\x01"),
    ]:
        r = client.post("/api/proyek", json={**PROYEK, field: value})
        assert r.status_code == 422, (field, r.status_code)
    valid = client.post("/api/proyek", json=PROYEK)
    assert valid.status_code == 201


def test_harga_tanggal_dan_satuan_divalidasi(client: TestClient) -> None:
    base = {
        "material": "beton",
        "satuan": "m³",
        "wilayah": "Kota Uji",
        "harga": 1_000_000.0,
        "sumber": "Survei uji",
        "tanggal": "2026-12-20",
    }
    for tanggal in ("kemarin", "2026-13-99", "2026-02-31", "20-12-2026"):
        with pytest.raises(ValueError, match="tanggal"):
            validate_price({**base, "tanggal": tanggal})
    with pytest.raises(ValueError, match="satuan"):
        validate_price({**base, "satuan": "kg"})
    with pytest.raises(ValueError, match="material"):
        validate_price({**base, "material": "karbon"})


def test_rab_tolak_satuan_salah_dan_duplikat(client: TestClient) -> None:
    prices = [
        {
            "material": m,
            "satuan": s,
            "wilayah": "Kota Uji",
            "harga": h,
            "sumber": "Survei uji",
            "tanggal": "2026-12-20",
        }
        for m, s, h in [
            ("beton", "m³", 1_100_000.0),
            ("besi", "kg", 16_000.0),
            ("bata", "m²", 95_000.0),
            ("semen", "kg", 1_600.0),
            ("pasir", "m³", 320_000.0),
        ]
    ]
    salah = [dict(p) for p in prices]
    salah[0]["satuan"] = "kg"
    r = client.post("/api/rab", json={"luas_m2": 20.0, "jumlah_lantai": 1, "prices": salah})
    assert r.status_code == 422 and "satuan" in r.json()["detail"]

    ganda = [*prices, dict(prices[0])]
    r = client.post("/api/rab", json={"luas_m2": 20.0, "jumlah_lantai": 1, "prices": ganda})
    assert r.status_code == 422 and "lebih dari sekali" in r.json()["detail"]


def test_susun_rab_tolak_satuan_tidak_cocok() -> None:
    lines = estimate_material(50.0, 1)
    prices = [
        PriceItem("beton", "kg", "Kota Uji", 1000.0, "Survei", "2026-12-20"),
        *[p for p in DEFAULT_PRICES if p.material != "beton"],
    ]
    with pytest.raises(ValueError, match="satuan"):
        susun_rab(lines, prices)


def _contoh_laporan():
    project = validate_project(PROYEK)
    lines = estimate_material(project.luas_m2, project.jumlah_lantai)
    rab, total = susun_rab(lines, list(DEFAULT_PRICES))
    return project, lines, rab, total


def test_excel_formula_injection_dinetralkan() -> None:
    project = ProjectInput(
        nama="=1+1",
        fungsi="rumah_tinggal",
        provinsi="Jawa Tengah",
        kabupaten="Semarang",
        luas_m2=100.0,
        jumlah_lantai=2,
        tinggi_lantai_m=3.2,
        sistem_struktur="rangka_beton",
        catatan='=HYPERLINK("http://contoh.invalid","klik")',
    )
    lines = estimate_material(project.luas_m2, project.jumlah_lantai)
    rab, total = susun_rab(lines, list(DEFAULT_PRICES))
    data = buat_laporan_excel(project, lines, rab, total)
    wb = load_workbook(BytesIO(data))
    ws = wb.active
    cells = [c for row in ws.iter_rows() for c in row if c.value is not None]
    assert all(c.data_type != "f" for c in cells)
    teks = " | ".join(str(c.value) for c in cells)
    assert "=1+1" in teks
    assert "HYPERLINK" in teks


def test_laporan_tahan_teks_panjang_dan_karakter_kontrol() -> None:
    project = ProjectInput(
        nama="Nama" + "X" * 5000,
        fungsi="rumah_tinggal",
        provinsi="Jawa Tengah",
        kabupaten="Semarang",
        luas_m2=100.0,
        jumlah_lantai=2,
        tinggi_lantai_m=3.2,
        sistem_struktur="rangka_beton",
        catatan=("panjang\x0b\x0c" + "Y" * 50000),
    )
    lines = estimate_material(project.luas_m2, project.jumlah_lantai)
    rab, total = susun_rab(lines, list(DEFAULT_PRICES))
    pdf = buat_laporan_pdf(project, lines, rab, total)
    assert pdf.startswith(b"%PDF-")
    xlsx = buat_laporan_excel(project, lines, rab, total)
    wb = load_workbook(BytesIO(xlsx))
    assert wb.active.max_row > 0


def test_create_app_memakai_env_database_url(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    url = f"sqlite:///{tmp_path / 'env.db'}"
    monkeypatch.setenv("DEXTER_DATABASE_URL", url)
    app = create_app(web_dist=None, secret_key="uji")
    assert app.state.engine.url.database == make_url(url).database
    assert (tmp_path / "env.db").exists()
    app.state.engine.dispose()


def test_cookie_secure_dari_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DEXTER_COOKIE_SECURE", "1")
    app = create_app(
        web_dist=None,
        db_url=f"sqlite:///{tmp_path / 'cookie.db'}",
        secret_key="uji",
    )
    client = TestClient(app, base_url="https://testserver")
    r = client.post(
        "/api/auth/daftar",
        json={"email": "cookie@example.com", "nama": "Cookie", "password": "rahasia123"},
    )
    assert r.status_code == 201
    set_cookie = r.headers.get("set-cookie", "").lower()
    assert "secure" in set_cookie


def test_daftar_balapan_email_duplikat_409(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    from structcollapse.api import auth as auth_api
    from structcollapse.storage.db import create_user

    app = create_app(
        web_dist=None,
        db_url=f"sqlite:///{tmp_path / 'race.db'}",
        secret_key="uji",
    )
    create_user(
        app.state.engine,
        email="race@example.com",
        nama="Race",
        password_hash="x",
    )
    monkeypatch.setattr(auth_api, "get_user_by_email", lambda *_args, **_kwargs: None)
    client = TestClient(app)
    r = client.post(
        "/api/auth/daftar",
        json={"email": "race@example.com", "nama": "Race", "password": "rahasia123"},
    )
    assert r.status_code == 409
    assert "sudah terdaftar" in r.json()["detail"]
