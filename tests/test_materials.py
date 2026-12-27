"""Tes katalog material Dexter: 7 material, 9 atribut, sumber tiap atribut."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from structcollapse.api.app import create_app
from structcollapse.materials.catalog import (
    ATRIBUT_WAJIB,
    MATERIALS,
    get_material,
    list_materials,
)

_SLUG = {
    "beton",
    "baja",
    "baja_ringan",
    "kayu",
    "bambu",
    "bata",
    "bata_ringan",
}


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    return TestClient(
        create_app(
            web_dist=None,
            db_url=f"sqlite:///{tmp_path / 'material.db'}",
            secret_key="uji",
        )
    )


def test_tujuh_material_tersedia() -> None:
    assert {m.slug for m in MATERIALS} == _SLUG
    assert len(MATERIALS) == 7
    for m in MATERIALS:
        assert m.nama.strip()
        assert m.kategori.strip()
        assert m.deskripsi.strip()


def test_setiap_material_punya_sembilan_atribut_bersumber() -> None:
    assert len(ATRIBUT_WAJIB) == 9
    for m in MATERIALS:
        kunci = [a.kunci for a in m.atribut]
        assert len(kunci) == len(set(kunci)), m.slug
        assert set(kunci) == set(ATRIBUT_WAJIB), m.slug
        for a in m.atribut:
            assert a.label.strip(), (m.slug, a.kunci)
            assert a.nilai.strip(), (m.slug, a.kunci)
            assert a.keterangan.strip(), (m.slug, a.kunci)
            assert a.sumber.strip(), (m.slug, a.kunci)
            assert " " in a.sumber.strip(), (m.slug, a.kunci)
            if a.sumber_url is not None:
                assert a.sumber_url.startswith("https://"), (m.slug, a.kunci)


def test_harga_lokal_menyatakan_belum_ada_survei_dan_wajib_survei() -> None:
    for m in MATERIALS:
        attr = next(a for a in m.atribut if a.kunci == "harga_lokal")
        teks = (attr.nilai + " " + attr.keterangan).lower()
        assert "belum ada survei" in teks, m.slug
        assert "wajib survei" in teks, m.slug


def test_list_dan_get_material() -> None:
    daftar = list_materials()
    assert len(daftar) == 7
    assert get_material("beton") is not None
    assert get_material("beton").slug == "beton"  # type: ignore[union-attr]
    assert get_material("tidak_ada") is None
    daftar.pop()
    assert len(list_materials()) == 7


def test_endpoint_katalog_material(client: TestClient) -> None:
    r = client.get("/api/material/katalog")
    assert r.status_code == 200
    body = r.json()
    assert len(body) == 7
    assert {m["slug"] for m in body} == _SLUG
    for material in body:
        assert len(material["atribut"]) == 9
        for attr in material["atribut"]:
            assert attr["kunci"]
            assert attr["label"]
            assert attr["nilai"]
            assert attr["keterangan"]
            assert attr["sumber"].strip()
