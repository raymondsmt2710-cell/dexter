"""Tes perluasan geologi/tanah: sumber resmi, kartu bahaya, dan skrining pondasi."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from structcollapse.api.app import create_app
from structcollapse.geotech.hazard import buat_kartu_bahaya, validate_status_bahaya
from structcollapse.geotech.official_sources import OFFICIAL_SOURCES, list_sources
from structcollapse.geotech.soil import (
    skrining_pondasi,
    validate_soil_data,
)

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


def test_tanpa_data_tanah_tidak_menentukan_pondasi() -> None:
    soil = validate_soil_data(None, None, None)
    hasil = skrining_pondasi(soil)
    assert hasil.status == "data_tanah_kurang"
    assert hasil.jenis_indikasi is None
    assert hasil.dimensi_indikasi is None
    assert hasil.keyakinan == "rendah"
    assert any("sondir" in item.lower() for item in hasil.data_hilang)
    assert any("sni 8460" in item.lower() for item in hasil.rujukan)
    assert any("perlu dikonfirmasi" in item.lower() for item in hasil.rujukan)


def test_skrining_qc_rendah_vs_tinggi() -> None:
    rendah = skrining_pondasi(validate_soil_data({"qc_kg_cm2": 5.0, "kedalaman_m": 5.0}, None, 2.0))
    tinggi = skrining_pondasi(
        validate_soil_data({"qc_kg_cm2": 40.0, "kedalaman_m": 6.0}, None, 2.0)
    )
    assert rendah.status == "indikasi_awal"
    assert tinggi.status == "indikasi_awal"
    assert rendah.jenis_indikasi and "dalam" in rendah.jenis_indikasi.lower()
    assert tinggi.jenis_indikasi and "dangkal" in tinggi.jenis_indikasi.lower()
    assert rendah.dimensi_indikasi is None
    assert tinggi.dimensi_indikasi is None
    assert rendah.keyakinan == "sedang"
    assert any("qc" in item.lower() for item in rendah.alasan)
    assert any("bukan ketentuan sni" in item.lower() for item in rendah.asumsi)


def test_skrining_data_parsial_mencatat_yang_hilang() -> None:
    soil = validate_soil_data(None, {"spt_n": 15, "kedalaman_m": 10.0}, None)
    hasil = skrining_pondasi(soil)
    assert hasil.status == "indikasi_awal"
    assert any("sondir" in item.lower() for item in hasil.data_hilang)
    assert any("muka air tanah" in item.lower() for item in hasil.data_hilang)
    assert any("spt" in item.lower() for item in hasil.alasan)


def test_skrining_catatan_air_tanah_dangkal_dan_likuefaksi() -> None:
    soil = validate_soil_data(
        {"qc_kg_cm2": 8.0, "kedalaman_m": 4.0},
        {"spt_n": 8, "kedalaman_m": 8.0},
        0.8,
    )
    hasil = skrining_pondasi(soil, jumlah_lantai=3, status_likuefaksi="tinggi")
    assert any("muka air tanah dangkal" in item.lower() for item in hasil.alasan)
    assert any("likuefaksi" in item.lower() for item in hasil.alasan)
    assert "dalam" in (hasil.jenis_indikasi or "").lower()


@pytest.mark.parametrize(
    "kwargs",
    [
        {"sondir": {"qc_kg_cm2": float("nan"), "kedalaman_m": 5.0}},
        {"sondir": {"qc_kg_cm2": -1.0, "kedalaman_m": 5.0}},
        {"sondir": {"qc_kg_cm2": 10.0, "kedalaman_m": 0.0}},
        {"boring": {"spt_n": -1, "kedalaman_m": 5.0}},
        {"boring": {"spt_n": 1.5, "kedalaman_m": 5.0}},
        {"boring": {"spt_n": 10, "kedalaman_m": -2.0}},
        {"muka_air_tanah_m": float("inf")},
        {"muka_air_tanah_m": -0.1},
    ],
)
def test_validasi_data_tanah_menolak_input_tidak_wajar(kwargs: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        validate_soil_data(
            kwargs.get("sondir"),  # type: ignore[arg-type]
            kwargs.get("boring"),  # type: ignore[arg-type]
            kwargs.get("muka_air_tanah_m"),  # type: ignore[arg-type]
        )


def test_kartu_bahaya_lima_jenis_dan_sumber_resmi() -> None:
    kartu = buat_kartu_bahaya({"gempa": "sedang"}, {"gempa": "cek InaRISK 2026"})
    assert len(kartu) == 5
    assert {k.jenis for k in kartu} == _BAHAYA
    for k in kartu:
        assert k.sumber_resmi
        assert all(s.izin_penggunaan == "belum terverifikasi" for s in k.sumber_resmi)
        assert "penyaringan awal" in k.peringatan.lower()
    gempa = next(k for k in kartu if k.jenis == "gempa")
    assert gempa.status_pengguna == "sedang"
    assert gempa.catatan_pengguna == "cek InaRISK 2026"


@pytest.mark.parametrize(
    "status",
    [
        {"gempa": "ekstrem"},
        {"tsunami": "rendah"},
        {"gempa": ""},
    ],
)
def test_validasi_status_bahaya_menolak_nilai_tidak_dikenal(status: dict[str, str]) -> None:
    with pytest.raises(ValueError):
        validate_status_bahaya(status, None)


def test_validasi_catatan_bahaya_menolak_kontrol_dan_panjang() -> None:
    with pytest.raises(ValueError, match="kontrol"):
        validate_status_bahaya({"gempa": "rendah"}, {"gempa": "baris\x0bdua"})
    with pytest.raises(ValueError, match="maksimal"):
        validate_status_bahaya({"gempa": "rendah"}, {"gempa": "x" * 301})


def _payload_lokasi(**over: object) -> dict[str, object]:
    data: dict[str, object] = {
        "provinsi": "Jawa Tengah",
        "kabupaten": "Semarang",
        "latitude": -7.0,
        "longitude": 110.4,
        "status_bahaya": {"gempa": "sedang"},
        "catatan_bahaya": {"gempa": "catatan pengguna"},
    }
    data.update(over)
    return data


def test_api_skrining_tanpa_data_tanah(client: TestClient) -> None:
    r = client.post("/api/geologi/skrining", json=_payload_lokasi())
    assert r.status_code == 200
    body = r.json()
    assert body["lokasi"] == "Semarang, Jawa Tengah"
    assert body["koordinat"] == {"latitude": -7.0, "longitude": 110.4}
    assert len(body["kartu_bahaya"]) == 5
    assert body["skrining_pondasi"]["status"] == "data_tanah_kurang"
    assert body["skrining_pondasi"]["jenis_indikasi"] is None
    assert body["skrining_pondasi"]["dimensi_indikasi"] is None
    assert body["label"] == "perkiraan awal"
    assert body["disclaimer"]


def test_api_skrining_dengan_data_tanah(client: TestClient) -> None:
    r = client.post(
        "/api/geologi/skrining",
        json=_payload_lokasi(
            sondir={"qc_kg_cm2": 35.0, "kedalaman_m": 6.0},
            boring={"spt_n": 20, "kedalaman_m": 12.0},
            muka_air_tanah_m=2.0,
        ),
    )
    assert r.status_code == 200
    body = r.json()
    assert body["skrining_pondasi"]["status"] == "indikasi_awal"
    assert body["skrining_pondasi"]["jenis_indikasi"]
    assert body["skrining_pondasi"]["dimensi_indikasi"] is None


def test_api_skrining_menerapkan_jumlah_lantai_pada_indikasi_pondasi(client: TestClient) -> None:
    data_tanah = {"sondir": {"qc_kg_cm2": 40.0, "kedalaman_m": 6.0}}
    satu = client.post("/api/geologi/skrining", json=_payload_lokasi(**data_tanah, jumlah_lantai=1))
    assert satu.status_code == 200
    assert (
        "dangkal dapat dipertimbangkan"
        in (satu.json()["skrining_pondasi"]["jenis_indikasi"] or "").lower()
    )

    tiga = client.post("/api/geologi/skrining", json=_payload_lokasi(**data_tanah, jumlah_lantai=3))
    assert tiga.status_code == 200
    assert (
        "belum dapat ditentukan"
        in (tiga.json()["skrining_pondasi"]["jenis_indikasi"] or "").lower()
    )
    assert any(
        "jumlah lantai 3" in item.lower() for item in tiga.json()["skrining_pondasi"]["alasan"]
    )

    nol = client.post("/api/geologi/skrining", json=_payload_lokasi(jumlah_lantai=0))
    assert nol.status_code == 422


def test_api_skrining_menolak_input_tidak_valid(client: TestClient) -> None:
    r = client.post("/api/geologi/skrining", json=_payload_lokasi(provinsi=""))
    assert r.status_code == 422
    r = client.post(
        "/api/geologi/skrining",
        json=_payload_lokasi(status_bahaya={"gempa": "ekstrem"}),
    )
    assert r.status_code == 422
    r = client.post(
        "/api/geologi/skrining",
        json=_payload_lokasi(latitude=200.0),
    )
    assert r.status_code == 422
    r = client.post(
        "/api/geologi/skrining",
        content='{"provinsi":"A","kabupaten":"B","sondir":{"qc_kg_cm2":NaN,"kedalaman_m":5}}',
        headers={"content-type": "application/json"},
    )
    assert r.status_code == 422
