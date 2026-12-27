"""Tes komposer rekomendasi 2-3 opsi Dexter."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from structcollapse.api.app import create_app
from structcollapse.estimate.prices import DEFAULT_PRICES, PriceItem
from structcollapse.geotech.soil import validate_soil_data
from structcollapse.recommendation.composer import (
    RecommendationRequest,
    susun_rekomendasi,
)


def _req(**over: object) -> RecommendationRequest:
    data: dict[str, object] = {
        "luas_m2": 100.0,
        "jumlah_lantai": 1,
        "tinggi_lantai_m": 3.2,
        "provinsi": "Jawa Tengah",
        "kabupaten": "Semarang",
    }
    data.update(over)
    return RecommendationRequest(**data)  # type: ignore[arg-type]


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    return TestClient(
        create_app(
            web_dist=None,
            db_url=f"sqlite:///{tmp_path / 'rekomendasi.db'}",
            secret_key="uji",
        )
    )


def test_default_tiga_opsi_lengkap_dan_biaya_berjejak() -> None:
    hasil = susun_rekomendasi(_req())
    assert hasil.lokasi == "Semarang, Jawa Tengah"
    assert hasil.label == "perkiraan awal"
    assert hasil.perkiraan_awal is True
    assert "perkiraan awal" in hasil.disclaimer.lower()
    assert len(hasil.opsi) == 3
    assert [o.kode for o in hasil.opsi] == [
        "beton_bata",
        "beton_bata_ringan",
        "baja_bata_ringan",
    ]
    assert [o.faktor_biaya for o in hasil.opsi] == [1.0, 1.05, 1.2]
    assert hasil.rab_dasar
    assert hasil.total_rab_dasar > 0
    for line in hasil.rab_dasar:
        assert line.sumber
        assert line.wilayah
        assert line.tanggal
        assert line.rumus
        assert line.asumsi
    for opsi, faktor in zip(hasil.opsi, (1.0, 1.05, 1.2), strict=True):
        assert opsi.judul.strip()
        assert opsi.struktur.strip()
        assert opsi.material.strip()
        assert opsi.gaya in {"tropis", "minimalis", "industrial"}
        assert opsi.gaya_nama.strip()
        assert opsi.pondasi_indikasi
        assert opsi.estimasi_biaya == pytest.approx(hasil.total_rab_dasar * faktor)
        assert opsi.kelebihan
        assert opsi.risiko
        assert opsi.alasan
        assert opsi.data_hilang
        assert opsi.tingkat_keyakinan in {"rendah", "sedang"}
        assert opsi.alasan_keyakinan
        assert any("faktor" in a.lower() for a in opsi.alasan)


def test_tanpa_data_tanah_keyakinan_rendah_dan_pondasi_belum_ditentukan() -> None:
    hasil = susun_rekomendasi(_req())
    assert hasil.skrining_pondasi.status == "data_tanah_kurang"
    for opsi in hasil.opsi:
        assert opsi.tingkat_keyakinan == "rendah"
        assert "belum dapat ditentukan" in opsi.pondasi_indikasi.lower()
        assert "belum" in opsi.alasan_keyakinan.lower()
        assert any("sondir" in d.lower() for d in opsi.data_hilang)
        assert any("validasi" in d.lower() or "ahli" in d.lower() for d in opsi.data_hilang)
    assert any("harga contoh" in d.lower() or "survei" in d.lower() for d in hasil.data_hilang_umum)


def test_dengan_data_tanah_keyakinan_sedang_bukan_tinggi() -> None:
    soil = validate_soil_data(
        {"qc_kg_cm2": 5.0, "kedalaman_m": 6.0},
        {"spt_n": 8, "kedalaman_m": 12.0},
        2.0,
    )
    hasil = susun_rekomendasi(_req(soil=soil))
    assert hasil.skrining_pondasi.status == "indikasi_awal"
    assert hasil.skrining_pondasi.dimensi_indikasi is None
    for opsi in hasil.opsi:
        assert opsi.tingkat_keyakinan == "sedang"
        assert "belum" in opsi.alasan_keyakinan.lower() or "bukan" in opsi.alasan_keyakinan.lower()
        assert "dalam" in opsi.pondasi_indikasi.lower()


def test_data_tanah_berbeda_kategori_digabung_konservatif() -> None:
    campur = validate_soil_data(
        {"qc_kg_cm2": 35.0, "kedalaman_m": 6.0},
        {"spt_n": 5, "kedalaman_m": 12.0},
        2.0,
    )
    hasil = susun_rekomendasi(_req(soil=campur))
    assert "dalam" in hasil.opsi[0].pondasi_indikasi.lower()
    assert any("paling konservatif" in item.lower() for item in hasil.skrining_pondasi.alasan)

    antara = validate_soil_data(
        {"qc_kg_cm2": 35.0, "kedalaman_m": 6.0},
        {"spt_n": 20, "kedalaman_m": 12.0},
        2.0,
    )
    hasil_antara = susun_rekomendasi(_req(soil=antara))
    assert "verifikasi lanjutan" in hasil_antara.opsi[0].pondasi_indikasi.lower()


def test_preferensi_gaya_dan_material_tidak_dikenal_ditolak() -> None:
    hasil = susun_rekomendasi(_req(preferensi_gaya=("joglo",)))
    assert all(o.gaya == "joglo" and o.gaya_nama == "Joglo" for o in hasil.opsi)
    with pytest.raises(ValueError):
        susun_rekomendasi(_req(preferensi_gaya=("gotik",)))
    with pytest.raises(ValueError):
        susun_rekomendasi(_req(preferensi_material=("kaca",)))


def test_preferensi_kayu_atau_bambu_hanya_untuk_dua_lantai_atau_kurang() -> None:
    kayu = susun_rekomendasi(_req(jumlah_lantai=1, preferensi_material=("kayu",)))
    assert len(kayu.opsi) == 3
    assert kayu.opsi[2].kode == "kayu_bata_ringan"
    assert kayu.opsi[2].faktor_biaya == 0.95
    assert "kayu" in kayu.opsi[2].material.lower()
    assert "kayu" in " ".join(kayu.opsi[2].alasan).lower()

    bambu = susun_rekomendasi(_req(jumlah_lantai=2, preferensi_material=("bambu",)))
    assert bambu.opsi[2].kode == "bambu_bata_ringan"
    assert "bambu" in bambu.opsi[2].material.lower()

    tinggi = susun_rekomendasi(_req(jumlah_lantai=3, preferensi_material=("kayu",)))
    assert len(tinggi.opsi) == 3
    assert all("kayu" not in o.kode.lower() for o in tinggi.opsi)
    assert all("bambu" not in o.kode.lower() for o in tinggi.opsi)
    assert any("lantai" in d.lower() for d in tinggi.data_hilang_umum)
    assert all(
        any("kayu" in a.lower() and "lantai 3" in a.lower() for a in o.alasan) for o in tinggi.opsi
    )


def test_preferensi_material_dijelaskan_terwakili_atau_tidak_dapat_dipakai() -> None:
    beton = susun_rekomendasi(_req(preferensi_material=("beton",)))
    assert all(
        any("beton" in a.lower() and "terwakili" in a.lower() for a in o.alasan) for o in beton.opsi
    )

    baja_ringan = susun_rekomendasi(_req(preferensi_material=("baja_ringan",)))
    assert all(
        any(
            "baja ringan" in a.lower() and "belum dapat dijadikan opsi" in a.lower()
            for a in o.alasan
        )
        for o in baja_ringan.opsi
    )

    dua_kayu = susun_rekomendasi(_req(jumlah_lantai=1, preferensi_material=("kayu", "bambu")))
    assert dua_kayu.opsi[2].kode == "kayu_bata_ringan"
    assert all(
        any("bambu" in a.lower() and "satu opsi kayu/bambu" in a.lower() for a in o.alasan)
        for o in dua_kayu.opsi
    )
    assert all("indeks opsi" not in " ".join(o.alasan).lower() for o in dua_kayu.opsi)


def test_harga_kustom_mengubah_biaya_dan_harga_tidak_valid_ditolak() -> None:
    default = susun_rekomendasi(_req())
    mahal = [
        PriceItem(
            material=p.material,
            satuan=p.satuan,
            wilayah="Semarang",
            harga=p.harga * 2,
            sumber="Survei uji",
            tanggal="2026-12-20",
        )
        for p in DEFAULT_PRICES
    ]
    hasil = susun_rekomendasi(_req(prices=mahal))
    assert hasil.total_rab_dasar == pytest.approx(default.total_rab_dasar * 2)
    assert all(line.wilayah == "Semarang" for line in hasil.rab_dasar)
    assert hasil.opsi[0].estimasi_biaya == pytest.approx(hasil.total_rab_dasar)

    with pytest.raises(ValueError):
        susun_rekomendasi(_req(prices=mahal[:-1]))


@pytest.mark.parametrize(
    "over",
    [
        {"luas_m2": 0.0},
        {"luas_m2": float("nan")},
        {"luas_m2": float("inf")},
        {"jumlah_lantai": 0},
        {"jumlah_lantai": 2.5},
        {"tinggi_lantai_m": 0.0},
        {"tinggi_lantai_m": float("inf")},
        {"provinsi": ""},
        {"kabupaten": "baris\x0bdua"},
        {"fungsi": ""},
        {"status_bahaya": {"gempa": "ekstrem"}},
    ],
)
def test_validasi_request_tidak_valid(over: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        susun_rekomendasi(_req(**over))


def _payload(**over: object) -> dict[str, object]:
    data: dict[str, object] = {
        "luas_m2": 100.0,
        "jumlah_lantai": 1,
        "tinggi_lantai_m": 3.2,
        "provinsi": "Jawa Tengah",
        "kabupaten": "Semarang",
        "fungsi": "rumah_tinggal",
        "status_bahaya": {"gempa": "sedang"},
    }
    data.update(over)
    return data


def test_api_rekomendasi_default(client: TestClient) -> None:
    r = client.post("/api/rekomendasi", json=_payload())
    assert r.status_code == 200
    body = r.json()
    assert body["lokasi"] == "Semarang, Jawa Tengah"
    assert body["label"] == "perkiraan awal"
    assert body["perkiraan_awal"] is True
    assert len(body["opsi"]) == 3
    assert body["skrining_pondasi"]["status"] == "data_tanah_kurang"
    assert len(body["rab_dasar"]) == 5
    assert body["total_rab_dasar"] > 0
    for opsi in body["opsi"]:
        assert opsi["tingkat_keyakinan"] == "rendah"
        assert opsi["kelebihan"]
        assert opsi["risiko"]
        assert opsi["alasan"]
        assert opsi["data_hilang"]
        assert "belum dapat ditentukan" in opsi["pondasi_indikasi"].lower()


def test_api_rekomendasi_dengan_tanah_dan_preferensi(client: TestClient) -> None:
    r = client.post(
        "/api/rekomendasi",
        json=_payload(
            sondir={"qc_kg_cm2": 35.0, "kedalaman_m": 6.0},
            boring={"spt_n": 20, "kedalaman_m": 12.0},
            muka_air_tanah_m=2.0,
            preferensi_gaya=["joglo"],
            preferensi_material=["kayu"],
        ),
    )
    assert r.status_code == 200
    body = r.json()
    assert body["skrining_pondasi"]["status"] == "indikasi_awal"
    assert body["opsi"][2]["kode"] == "kayu_bata_ringan"
    assert all(o["gaya"] == "joglo" for o in body["opsi"])
    assert all(o["tingkat_keyakinan"] == "sedang" for o in body["opsi"])


def test_api_rekomendasi_menolak_input_tidak_valid(client: TestClient) -> None:
    assert client.post("/api/rekomendasi", json=_payload(luas_m2=0)).status_code == 422
    assert (
        client.post("/api/rekomendasi", json=_payload(preferensi_gaya=["gotik"])).status_code == 422
    )
    assert (
        client.post("/api/rekomendasi", json=_payload(preferensi_material=["kaca"])).status_code
        == 422
    )
    assert client.post("/api/rekomendasi", json=_payload(provinsi="")).status_code == 422
    assert (
        client.post(
            "/api/rekomendasi",
            content='{"luas_m2":NaN,"jumlah_lantai":1,"provinsi":"A","kabupaten":"B"}',
            headers={"content-type": "application/json"},
        ).status_code
        == 422
    )
