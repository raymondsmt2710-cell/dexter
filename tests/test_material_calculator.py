"""Tes kalkulator material: rumus matematika dan API /api/kalkulator."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from structcollapse.api.app import create_app
from structcollapse.material.calculator import (
    hitung_berat_besi,
    hitung_jumlah_bata,
    hitung_mortar,
    hitung_volume_balok,
    hitung_volume_kolom,
    hitung_volume_pelat,
    hitung_volume_pondasi,
    hitung_volume_sloof,
)


def test_volume_kolom_sesuai_hitungan_manual() -> None:
    line = hitung_volume_kolom(0.25, 0.25, 3.2, 4)
    assert line.material == "beton"
    assert line.satuan == "m³"
    assert line.volume == pytest.approx(0.8)
    assert "0.25" in line.rumus and "3.2" in line.rumus


def test_volume_balok_sloof_pelat_pondasi() -> None:
    assert hitung_volume_balok(0.2, 0.3, 6.0, 2).volume == pytest.approx(0.72)
    assert hitung_volume_sloof(0.15, 0.2, 40.0, 1).volume == pytest.approx(1.2)
    assert hitung_volume_pelat(100.0, 0.12).volume == pytest.approx(12.0)
    assert hitung_volume_pondasi(1.0, 1.0, 0.3, 4).volume == pytest.approx(1.2)


def test_berat_besi_rumus_pendekatan() -> None:
    line = hitung_berat_besi(10.0, 12.0, 10)
    assert line.material == "besi" and line.satuan == "kg"
    assert line.volume == pytest.approx(100.0 / 162.0 * 12.0 * 10)
    assert "162" in line.rumus


def test_jumlah_bata_dari_ukuran_dan_nat() -> None:
    line = hitung_jumlah_bata(50.0, 200.0, 100.0, 10.0)
    assert line.material == "bata" and line.satuan == "buah"
    assert line.volume == pytest.approx(50.0 / (0.21 * 0.11))


def test_mortar_semen_dan_pasir() -> None:
    lines = hitung_mortar(2.0, 1.0, 4.0, 1.3, 1300.0, 40.0)
    assert {line.material for line in lines} == {"semen", "pasir"}
    semen = next(line for line in lines if line.material == "semen")
    pasir = next(line for line in lines if line.material == "pasir")
    assert semen.volume == pytest.approx(2.0 * 1.3 * 0.2 * 1300.0)
    assert semen.satuan == "kg"
    assert pasir.volume == pytest.approx(2.0 * 1.3 * 0.8)
    assert pasir.satuan == "m³"
    assert "sak" in semen.asumsi


@pytest.mark.parametrize(
    "panggil",
    [
        lambda: hitung_volume_kolom(0.0, 0.25, 3.0, 1),
        lambda: hitung_volume_balok(0.2, 0.3, -1.0, 1),
        lambda: hitung_volume_kolom(0.25, 0.25, 3.0, 0),
        lambda: hitung_berat_besi(0.0, 10.0, 1),
        lambda: hitung_jumlah_bata(0.0, 200.0, 100.0, 10.0),
        lambda: hitung_mortar(0.0, 1.0, 4.0, 1.3, 1300.0, 40.0),
        lambda: hitung_mortar(1.0, 0.0, 0.0, 1.3, 1300.0, 40.0),
    ],
)
def test_nilai_tidak_valid_ditolak(panggil) -> None:
    with pytest.raises(ValueError):
        panggil()


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    return TestClient(
        create_app(
            web_dist=None,
            db_url=f"sqlite:///{tmp_path / 'calc.db'}",
            secret_key="uji",
        )
    )


def test_api_kalkulator_sukses(client: TestClient) -> None:
    payload = {
        "kolom": {"b_m": 0.25, "h_m": 0.25, "tinggi_m": 3.2, "jumlah": 4},
        "besi": {"diameter_mm": 10.0, "panjang_m": 12.0, "jumlah": 10},
        "bata": {"luas_dinding_m2": 50.0},
        "mortar": {"volume_mortar_m3": 2.0},
    }
    r = client.post("/api/kalkulator", json=payload)
    assert r.status_code == 200
    body = r.json()
    assert body["perkiraan_awal"] is True
    assert body["label"] == "perkiraan awal"
    assert body["disclaimer"]
    assert len(body["lines"]) == 5
    assert all(line["rumus"] and line["asumsi"] and line["satuan"] for line in body["lines"])
    kolom = next(line for line in body["lines"] if line["komponen"] == "kolom")
    assert kolom["volume"] == pytest.approx(0.8)


def test_api_kalkulator_tidak_valid_422(client: TestClient) -> None:
    r = client.post(
        "/api/kalkulator",
        json={"kolom": {"b_m": -0.25, "h_m": 0.25, "tinggi_m": 3.2, "jumlah": 1}},
    )
    assert r.status_code == 422
    assert "lebih dari 0" in r.json()["detail"]


def test_api_kalkulator_kosong_422(client: TestClient) -> None:
    r = client.post("/api/kalkulator", json={})
    assert r.status_code == 422
    assert "minimal satu" in r.json()["detail"]
