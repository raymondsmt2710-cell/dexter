from __future__ import annotations

import math

import pytest

from structcollapse.studikasus.model import (
    ARAH_HADAP,
    KEMIRINGAN,
    KETENTUAN_LOKAL,
    KETENTUAN_LOKAL_CATATAN,
    KETENTUAN_LOKAL_STATUS,
    RIWAYAT_BANJIR,
    SUMBER_KOORDINAT,
    StudiKasusData,
    validate_patch_studi_kasus,
    validate_studi_kasus,
)

VALID = {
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
    "catatan": "Lahan kosong, bekas sawah.",
}


def test_konstanta_dan_ketentuan_lokal():
    assert ARAH_HADAP == (
        "utara",
        "timur_laut",
        "timur",
        "tenggara",
        "selatan",
        "barat_daya",
        "barat",
        "barat_laut",
        "lainnya",
    )
    assert KEMIRINGAN == ("datar", "landai", "sedang", "curam", "sangat_curam")
    assert RIWAYAT_BANJIR == ("tidak_pernah", "pernah", "sering", "tidak_tahu")
    assert SUMBER_KOORDINAT == ("ketik", "peta", "gps", "koreksi")
    assert KETENTUAN_LOKAL == {
        "status": KETENTUAN_LOKAL_STATUS,
        "catatan": KETENTUAN_LOKAL_CATATAN,
    }
    assert KETENTUAN_LOKAL_STATUS == "perlu_dicek_ke_dinas_terkait"
    assert "PBG" in KETENTUAN_LOKAL_CATATAN
    assert "dinas terkait" in KETENTUAN_LOKAL_CATATAN


def test_validasi_lengkap_mengembalikan_dataclass():
    data = validate_studi_kasus(VALID)
    assert isinstance(data, StudiKasusData)
    assert data.nama == "Rumah Budi"
    assert data.panjang_m == 15.0 and data.lebar_m == 10.0
    assert data.latitude == 3.5952 and data.longitude == 98.6722
    assert data.sumber_koordinat == "peta"
    assert data.riwayat_banjir == "tidak_pernah"


def test_default_riwayat_banjir_dan_koordinat_kosong():
    payload = dict(VALID)
    payload.pop("riwayat_banjir")
    payload.pop("latitude")
    payload.pop("longitude")
    payload.pop("sumber_koordinat")
    payload["alamat"] = ""
    data = validate_studi_kasus(payload)
    assert data.riwayat_banjir == "tidak_tahu"
    assert data.latitude is None and data.longitude is None
    assert data.sumber_koordinat is None
    assert data.alamat == ""


def test_sumber_koordinat_default_ketik_bila_koordinat_ada():
    payload = dict(VALID)
    payload.pop("sumber_koordinat")
    data = validate_studi_kasus(payload)
    assert data.sumber_koordinat == "ketik"


@pytest.mark.parametrize(
    ("patch", "pesan"),
    [
        ({"nama": ""}, "Nama"),
        ({"nama": "   "}, "Nama"),
        ({"nama": "x" * 121}, "Nama"),
        ({"nama": 123}, "Nama"),
        ({"panjang_m": 0}, "Panjang"),
        ({"panjang_m": -1}, "Panjang"),
        ({"panjang_m": 1000.1}, "Panjang"),
        ({"panjang_m": "15"}, "Panjang"),
        ({"panjang_m": float("nan")}, "Panjang"),
        ({"panjang_m": True}, "Panjang"),
        ({"lebar_m": 0.5}, "Lebar"),
        ({"lebar_m": 1001}, "Lebar"),
        ({"lebar_m": float("inf")}, "Lebar"),
        ({"arah_hadap": "tenggara_laut"}, "Arah hadap"),
        ({"kemiringan": "terjal"}, "Kemiringan"),
        ({"riwayat_banjir": "kadang"}, "Riwayat banjir"),
        ({"sumber_koordinat": "satelit"}, "Sumber koordinat"),
        ({"latitude": 91}, "Latitude"),
        ({"longitude": -181}, "Longitude"),
        ({"latitude": 3.5, "longitude": None}, "berpasangan"),
        ({"latitude": None, "longitude": 98.6}, "berpasangan"),
        ({"latitude": None, "longitude": None}, "Sumber koordinat"),
        ({"latitude": None, "longitude": None, "sumber_koordinat": "gps"}, "Sumber koordinat"),
        ({"alamat": "a" * 301}, "Alamat"),
        ({"catatan": "a" * 2001}, "Catatan"),
    ],
)
def test_nilai_tidak_valid_menolak(patch: dict, pesan: str):
    payload = dict(VALID)
    payload.update(patch)
    with pytest.raises(ValueError) as exc:
        validate_studi_kasus(payload)
    assert pesan in str(exc.value)


@pytest.mark.parametrize("field", ["nama", "alamat", "catatan"])
def test_karakter_kontrol_ditolak(field: str):
    payload = dict(VALID)
    payload[field] = "a\u0000b"
    with pytest.raises(ValueError):
        validate_studi_kasus(payload)


def test_field_asing_ditolak():
    payload = dict(VALID)
    payload["warna"] = "merah"
    with pytest.raises(ValueError) as exc:
        validate_studi_kasus(payload)
    assert "tidak dikenal" in str(exc.value)


def test_patch_subset_dan_kosongkan_koordinat():
    assert validate_patch_studi_kasus({"nama": "Rumah B"}) == {"nama": "Rumah B"}
    assert validate_patch_studi_kasus({"latitude": None, "longitude": None}) == {
        "latitude": None,
        "longitude": None,
    }
    assert validate_patch_studi_kasus({"latitude": 3.5, "longitude": 98.6}) == {
        "latitude": 3.5,
        "longitude": 98.6,
    }
    with pytest.raises(ValueError):
        validate_patch_studi_kasus({"latitude": None})
    with pytest.raises(ValueError):
        validate_patch_studi_kasus({"sumber_koordinat": "gps"})
    with pytest.raises(ValueError):
        validate_patch_studi_kasus({})
    with pytest.raises(ValueError):
        validate_patch_studi_kasus({"warna": "merah"})
    assert math.isfinite(validate_studi_kasus(VALID).panjang_m)
