"""Tes RAB per daerah: subtotal, total, validasi jejak harga, dan API."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from structcollapse.api.app import create_app
from structcollapse.estimate.estimate import estimate_material
from structcollapse.estimate.prices import PriceItem
from structcollapse.estimate.rab import susun_rab

_SATUAN = {"beton": "m³", "besi": "kg", "bata": "m²", "semen": "kg", "pasir": "m³"}


def _harga(material: str, harga: float) -> PriceItem:
    return PriceItem(
        material=material,
        satuan=_SATUAN[material],
        wilayah="Semarang",
        harga=harga,
        sumber="Survei toko uji",
        tanggal="2026-12-20",
    )


def test_susun_rab_subtotal_dan_total() -> None:
    lines = estimate_material(100.0, 2)
    prices = [
        _harga("beton", 1_000_000.0),
        _harga("besi", 15_000.0),
        _harga("bata", 90_000.0),
        _harga("semen", 1_500.0),
        _harga("pasir", 300_000.0),
    ]
    rab, total = susun_rab(lines, prices)
    assert len(rab) == 5
    assert total == pytest.approx(132_000_000.0)
    baris_beton = next(r for r in rab if r.material == "beton")
    assert baris_beton.volume == pytest.approx(60.0)
    assert baris_beton.harga == 1_000_000.0
    assert baris_beton.subtotal == pytest.approx(60_000_000.0)
    assert baris_beton.wilayah == "Semarang"
    assert baris_beton.sumber == "Survei toko uji"
    assert baris_beton.tanggal == "2026-12-20"
    assert "subtotal" in baris_beton.rumus
    assert baris_beton.asumsi


def test_susun_rab_material_tanpa_harga_ditolak() -> None:
    lines = estimate_material(100.0, 1)
    with pytest.raises(ValueError, match="belum ada"):
        susun_rab(lines, [_harga("beton", 1000.0)])


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    return TestClient(
        create_app(
            web_dist=None,
            db_url=f"sqlite:///{tmp_path / 'rab.db'}",
            secret_key="uji",
        )
    )


def test_api_rab_default_prices_punya_jejak(client: TestClient) -> None:
    r = client.post("/api/rab", json={"luas_m2": 100.0, "jumlah_lantai": 2})
    assert r.status_code == 200
    body = r.json()
    assert body["perkiraan_awal"] is True
    assert body["label"] == "perkiraan awal"
    assert body["disclaimer"]
    assert len(body["lines"]) == 5
    assert body["total"] > 0
    assert all(
        line["wilayah"] and line["sumber"] and line["tanggal"] and line["rumus"]
        for line in body["lines"]
    )
    assert all(line["wilayah"] == "Contoh" for line in body["lines"])
    assert sum(line["subtotal"] for line in body["lines"]) == pytest.approx(body["total"])


def test_api_rab_harga_kustom(client: TestClient) -> None:
    prices = [
        {
            "material": mater,
            "satuan": satuan,
            "wilayah": "Kota Semarang",
            "harga": harga,
            "sumber": "Survei toko A",
            "tanggal": "2026-12-20",
        }
        for mater, satuan, harga in [
            ("beton", "m³", 1_100_000.0),
            ("besi", "kg", 16_000.0),
            ("bata", "m²", 95_000.0),
            ("semen", "kg", 1_600.0),
            ("pasir", "m³", 320_000.0),
        ]
    ]
    r = client.post(
        "/api/rab",
        json={"luas_m2": 50.0, "jumlah_lantai": 1, "prices": prices},
    )
    assert r.status_code == 200
    body = r.json()
    for line in body["lines"]:
        assert line["wilayah"] == "Kota Semarang"
        assert line["sumber"] == "Survei toko A"
        assert line["tanggal"] == "2026-12-20"
        assert line["subtotal"] == pytest.approx(line["volume"] * line["harga"])
    assert body["total"] == pytest.approx(sum(line["subtotal"] for line in body["lines"]))


def test_api_rab_harga_tanpa_wilayah_422(client: TestClient) -> None:
    r = client.post(
        "/api/rab",
        json={
            "luas_m2": 50.0,
            "jumlah_lantai": 1,
            "prices": [
                {
                    "material": "beton",
                    "satuan": "m³",
                    "wilayah": "",
                    "harga": 1000.0,
                    "sumber": "survei",
                    "tanggal": "2026-12-20",
                }
            ],
        },
    )
    assert r.status_code == 422
    assert "wilayah" in r.json()["detail"]


def test_api_rab_harga_nol_422(client: TestClient) -> None:
    r = client.post(
        "/api/rab",
        json={
            "luas_m2": 50.0,
            "jumlah_lantai": 1,
            "prices": [
                {
                    "material": "beton",
                    "satuan": "m³",
                    "wilayah": "Semarang",
                    "harga": 0.0,
                    "sumber": "survei",
                    "tanggal": "2026-12-20",
                }
            ],
        },
    )
    assert r.status_code == 422
    assert "harga" in r.json()["detail"]


def test_api_rab_material_tanpa_harga_422(client: TestClient) -> None:
    r = client.post(
        "/api/rab",
        json={
            "luas_m2": 50.0,
            "jumlah_lantai": 1,
            "prices": [
                {
                    "material": "beton",
                    "satuan": "m³",
                    "wilayah": "Semarang",
                    "harga": 1_000_000.0,
                    "sumber": "survei",
                    "tanggal": "2026-12-20",
                }
            ],
        },
    )
    assert r.status_code == 422
    assert "belum ada" in r.json()["detail"]
