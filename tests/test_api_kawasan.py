"""Tes API kawasan multi-unit: auth, CRUD, unit, zona, peta, ekspor/impor."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from structcollapse.api.app import create_app
from structcollapse.api.ratelimit import BatasLaju
from structcollapse.assessment.project import validate_project
from structcollapse.storage.db import save_project

ANGGOTA = {"email": "ani@example.com", "nama": "Ani", "password": "Rahasia123!"}
ANGGOTA2 = {"email": "budi@example.com", "nama": "Budi", "password": "Rahasia123!"}
KAWASAN = {
    "nama": "Sekolah Harapan",
    "jenis": "sekolah",
    "alamat": "Jl. Pendidikan 1",
    "provinsi": "Jawa Tengah",
    "kabupaten": "Semarang",
    "luas_tanah_m2": 2500.0,
    "catatan": "lingkungan sekolah",
}
PROYEK = {
    "nama": "Ruang Kelas A",
    "fungsi": "publik",
    "provinsi": "Jawa Tengah",
    "kabupaten": "Semarang",
    "luas_m2": 120.0,
    "jumlah_lantai": 2,
    "tinggi_lantai_m": 3.4,
    "sistem_struktur": "rangka_beton",
    "catatan": "",
}
ZONA_A = {"nama": "Zona Kelas", "jenis": "pendidikan", "posisi_x": 20, "posisi_y": 30}
ZONA_B = {"nama": "Zona Taman", "jenis": "rekreasi", "posisi_x": 60, "posisi_y": 60}


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("DEXTER_RATE_LIMIT", "0")
    app = create_app(
        web_dist=None,
        db_url=f"sqlite:///{tmp_path / 'kawasan.db'}",
        secret_key="rahasia-uji-kawasan",
    )
    with TestClient(app) as test_client:
        yield test_client


def _daftar(client: TestClient, data: dict[str, str] | None = None) -> int:
    r = client.post("/api/auth/daftar", json=data or ANGGOTA)
    assert r.status_code == 201, r.text
    return int(r.json()["id"])


def _keluar(client: TestClient) -> None:
    assert client.post("/api/auth/keluar").status_code == 200


def _masuk(client: TestClient, data: dict[str, str]) -> None:
    r = client.post("/api/auth/masuk", json={"email": data["email"], "password": data["password"]})
    assert r.status_code == 200, r.text


def _buat_kawasan(client: TestClient, **patch: object) -> int:
    r = client.post("/api/kawasan", json={**KAWASAN, **patch})
    assert r.status_code == 201, r.text
    return int(r.json()["id"])


def _buat_unit(client: TestClient, kawasan_id: int, **patch: object) -> dict[str, object]:
    r = client.post(f"/api/kawasan/{kawasan_id}/unit", json={**PROYEK, **patch})
    assert r.status_code == 201, r.text
    return r.json()


def test_auth_kepemilikan_dan_crud_kawasan(client: TestClient) -> None:
    for metode, url, body in [
        ("get", "/api/kawasan", None),
        ("post", "/api/kawasan", KAWASAN),
        ("get", "/api/kawasan/1", None),
        ("put", "/api/kawasan/1", KAWASAN),
        ("delete", "/api/kawasan/1", None),
        ("get", "/api/kawasan/1/ekspor", None),
        ("get", "/api/kawasan/1/ringkasan.md", None),
        ("get", "/api/kawasan/1/peta.svg", None),
        (
            "post",
            "/api/kawasan/impor",
            {"format": "dexter-kawasan", "versi": 1, "kawasan": KAWASAN},
        ),
        ("post", "/api/kawasan/1/unit", PROYEK),
        ("get", "/api/kawasan/1/zona", None),
        ("post", "/api/kawasan/1/zona", ZONA_A),
        ("get", "/api/kawasan/1/koneksi", None),
        (
            "post",
            "/api/kawasan/1/koneksi",
            {"zona_a": 1, "zona_b": 2, "jenis": "jalan_utama"},
        ),
    ]:
        kwargs = {"json": body} if body is not None else {}
        r = client.request(metode.upper(), url, **kwargs)
        assert r.status_code == 401, f"{metode} {url} -> {r.status_code}"

    _daftar(client)
    buat = client.post("/api/kawasan", json=KAWASAN)
    assert buat.status_code == 201, buat.text
    body = buat.json()
    kid = body["id"]
    assert body["nama"] == "Sekolah Harapan"
    assert body["label"] == "perkiraan awal"
    assert "menggantikan" in body["disclaimer"].lower()
    assert "insinyur" in body["disclaimer"].lower()
    assert any("harga contoh" in item.lower() for item in body["peringatan"])
    assert body["data_hilang"]
    assert body["jumlah_unit"] == 0 and body["zona"] == [] and body["unit"] == []
    assert body["koneksi"] == []

    unit = _buat_unit(client, kid)
    assert unit["kawasan_id"] == kid and unit["kawasan_nama"] == "Sekolah Harapan"

    detail = client.get(f"/api/kawasan/{kid}")
    assert detail.status_code == 200
    isi = detail.json()
    assert isi["jumlah_unit"] == 1
    assert isi["luas_lantai_total_m2"] == 240.0
    assert isi["perkiraan_rab_total"] > 0
    assert isi["unit"][0]["id"] == unit["id"]
    assert isi["unit"][0]["luas_lantai_m2"] == 240.0
    assert isi["unit"][0]["perkiraan_rab"] > 0

    daftar = client.get("/api/kawasan")
    assert daftar.status_code == 200
    assert [item["id"] for item in daftar.json()] == [kid]
    assert daftar.json()[0]["jumlah_unit"] == 1

    # Validasi isi kawasan.
    salah = client.post("/api/kawasan", json={**KAWASAN, "nama": "  "})
    assert salah.status_code == 422
    assert "Nama kawasan wajib diisi" in salah.json()["detail"]

    # Ubah lokasi kawasan meneruskan ke seluruh unitnya.
    ubah = client.put(
        f"/api/kawasan/{kid}",
        json={**KAWASAN, "nama": "Sekolah Baru", "kabupaten": "Kendal"},
    )
    assert ubah.status_code == 200
    assert ubah.json()["nama"] == "Sekolah Baru"
    unit_baru = client.get(f"/api/proyek/{unit['id']}").json()
    assert unit_baru["provinsi"] == "Jawa Tengah"
    assert unit_baru["kabupaten"] == "Kendal"
    assert unit_baru["kawasan_id"] == kid

    # Pengguna lain tidak boleh melihat/mengubah/menghapus kawasan.
    _keluar(client)
    _daftar(client, ANGGOTA2)
    assert client.get(f"/api/kawasan/{kid}").status_code == 404
    assert client.put(f"/api/kawasan/{kid}", json=KAWASAN).status_code == 404
    assert client.delete(f"/api/kawasan/{kid}").status_code == 404
    assert client.get(f"/api/kawasan/{kid}/ekspor").status_code == 404
    assert client.get("/api/kawasan").json() == []

    _keluar(client)
    _masuk(client, ANGGOTA)
    hapus = client.delete(f"/api/kawasan/{kid}")
    assert hapus.status_code == 200 and hapus.json() == {"ok": True}
    assert client.get(f"/api/kawasan/{kid}").status_code == 404
    # Unit tidak ikut terhapus dan menjadi proyek mandiri.
    proyek = client.get(f"/api/proyek/{unit['id']}")
    assert proyek.status_code == 200
    assert proyek.json()["kawasan_id"] is None
    assert proyek.json()["zona_id"] is None


def test_buat_tempel_lepas_unit_dan_alur_proyek_tetap_jalan(client: TestClient) -> None:
    uid = _daftar(client)
    kid = _buat_kawasan(client)

    # Unit baru wajib berlokasi sama dengan kawasan.
    salah_lokasi = client.post(f"/api/kawasan/{kid}/unit", json={**PROYEK, "kabupaten": "Sleman"})
    assert salah_lokasi.status_code == 422
    assert "sama dengan lokasi kawasan" in salah_lokasi.json()["detail"]

    # Proyek mandiri yang dibuat lewat rute proyek biasa.
    mandiri = client.post("/api/proyek", json=PROYEK)
    assert mandiri.status_code == 201
    pid = mandiri.json()["id"]
    assert mandiri.json()["kawasan_id"] is None

    tempel = client.post(f"/api/kawasan/{kid}/unit/{pid}")
    assert tempel.status_code == 200, tempel.text
    assert tempel.json()["kawasan_id"] == kid
    assert tempel.json()["kawasan_nama"] == KAWASAN["nama"]

    daftar_proyek = client.get("/api/proyek").json()
    item = next(p for p in daftar_proyek if p["id"] == pid)
    assert item["kawasan_id"] == kid and item["kawasan_nama"] == KAWASAN["nama"]
    detail_proyek = client.get(f"/api/proyek/{pid}").json()
    assert detail_proyek["kawasan_id"] == kid

    # Menempel ulang ke kawasan yang sama ditolak, ke kawasan lain juga.
    assert client.post(f"/api/kawasan/{kid}/unit/{pid}").status_code == 409
    kid2 = _buat_kawasan(client, nama="Kawasan Kedua")
    lain = client.post(f"/api/kawasan/{kid2}/unit/{pid}")
    assert lain.status_code == 409
    assert "kawasan lain" in lain.json()["detail"]

    # Lokasi proyek berbeda ditolak.
    kid_sleman = _buat_kawasan(client, nama="Kawasan Sleman", kabupaten="Sleman")
    pid_sleman = client.post(
        "/api/proyek", json={**PROYEK, "nama": "Rumah Sleman", "kabupaten": "Sleman"}
    ).json()["id"]
    tolak_lokasi = client.post(f"/api/kawasan/{kid}/unit/{pid_sleman}")
    assert tolak_lokasi.status_code == 422
    assert "lokasi proyek" in tolak_lokasi.json()["detail"].lower()
    # Boleh ditempel ke kawasan yang lokasinya cocok.
    assert client.post(f"/api/kawasan/{kid_sleman}/unit/{pid_sleman}").status_code == 200

    # Proyek data contoh ditolak.
    engine = client.app.state.engine  # type: ignore[attr-defined]
    demo_id = save_project(
        engine,
        validate_project({**PROYEK, "nama": "Unit Contoh"}),
        user_id=uid,
        is_demo=True,
    )
    demo = client.post(f"/api/kawasan/{kid}/unit/{demo_id}")
    assert demo.status_code == 400
    assert "data contoh" in demo.json()["detail"].lower()

    # Proyek milik pengguna lain tidak terlihat.
    _keluar(client)
    _daftar(client, ANGGOTA2)
    pid_orang_lain = client.post("/api/proyek", json=PROYEK).json()["id"]
    assert client.post(f"/api/kawasan/{kid}/unit/{pid_orang_lain}").status_code == 404
    _keluar(client)
    _masuk(client, ANGGOTA)
    assert client.post(f"/api/kawasan/{kid}/unit/{pid_orang_lain}").status_code == 404

    # Alur unit tetap jalan seperti proyek biasa: ruang kerja dan ringkasan.
    ws = client.put(
        f"/api/proyek/{pid}/ruang-kerja",
        json={
            "decisions": [
                {
                    "id": "d-1",
                    "judul": "Struktur",
                    "keputusan": "Rangka beton",
                    "alasan": "Uji unit kawasan",
                    "status": "diterapkan",
                }
            ],
            "timeline": [{"kode": "denah", "label": "Denah", "selesai": True, "catatan": ""}],
            "parameters": {"luas_m2": 120},
        },
    )
    assert ws.status_code == 200
    assert (
        client.get(f"/api/proyek/{pid}/ruang-kerja").json()["decisions"][0]["judul"] == "Struktur"
    )
    assert client.get(f"/api/proyek/{pid}/ringkasan.md").status_code == 200

    # Lepas unit: proyek tetap ada sebagai mandiri.
    lepas = client.delete(f"/api/kawasan/{kid}/unit/{pid}")
    assert lepas.status_code == 200
    assert client.get(f"/api/proyek/{pid}").json()["kawasan_id"] is None
    assert client.delete(f"/api/kawasan/{kid}/unit/{pid}").status_code == 404


def test_batas_unit_200(client: TestClient) -> None:
    uid = _daftar(client)
    kid = _buat_kawasan(client)
    engine = client.app.state.engine  # type: ignore[attr-defined]
    proyek = validate_project(PROYEK)
    for _ in range(200):
        save_project(engine, proyek, user_id=uid, kawasan_id=kid)
    r = client.post(f"/api/kawasan/{kid}/unit", json=PROYEK)
    assert r.status_code == 400
    assert "batas 200 unit" in r.json()["detail"]
    lain = client.post("/api/proyek", json=PROYEK).json()["id"]
    assert client.post(f"/api/kawasan/{kid}/unit/{lain}").status_code == 400


def test_zona_koneksi_peta_dan_kepemilikan(client: TestClient) -> None:
    _daftar(client)
    kid = _buat_kawasan(client)
    unit = _buat_unit(client, kid)

    r_zona_a = client.post(f"/api/kawasan/{kid}/zona", json=ZONA_A)
    assert r_zona_a.status_code == 201, r_zona_a.text
    zona_a = r_zona_a.json()
    assert zona_a["nama"] == "Zona Kelas" and zona_a["jumlah_unit"] == 0
    r_zona_b = client.post(f"/api/kawasan/{kid}/zona", json=ZONA_B)
    assert r_zona_b.status_code == 201
    zona_b = r_zona_b.json()

    # Validasi zona.
    assert (
        client.post(f"/api/kawasan/{kid}/zona", json={**ZONA_A, "jenis": "industri"}).status_code
        == 422
    )
    assert (
        client.post(f"/api/kawasan/{kid}/zona", json={**ZONA_A, "posisi_x": 150}).status_code == 422
    )

    # Tempel unit ke zona A.
    tempel = client.post(f"/api/kawasan/{kid}/zona/{zona_a['id']}/unit/{unit['id']}")
    assert tempel.status_code == 200
    daftar_zona = client.get(f"/api/kawasan/{kid}/zona").json()
    z_a = next(z for z in daftar_zona if z["id"] == zona_a["id"])
    assert z_a["jumlah_unit"] == 1 and z_a["luas_lantai_m2"] == 240.0
    assert z_a["perkiraan_rab"] > 0
    detail = client.get(f"/api/kawasan/{kid}").json()
    assert detail["unit"][0]["zona_id"] == zona_a["id"]
    assert detail["unit"][0]["zona_nama"] == "Zona Kelas"

    # Ubah dan ambil satu zona.
    ubah = client.put(
        f"/api/kawasan/{kid}/zona/{zona_a['id']}",
        json={**ZONA_A, "nama": "Zona Kelas Baru", "luas_m2": 500},
    )
    assert ubah.status_code == 200 and ubah.json()["nama"] == "Zona Kelas Baru"
    assert ubah.json()["jumlah_unit"] == 1
    satu = client.get(f"/api/kawasan/{kid}/zona/{zona_a['id']}")
    assert satu.status_code == 200 and satu.json()["nama"] == "Zona Kelas Baru"
    assert client.get(f"/api/kawasan/{kid}/zona/{zona_b['id'] + 99}").status_code == 404

    # Lepas unit dari zona: unit tetap bagian kawasan.
    lepas = client.delete(f"/api/kawasan/{kid}/zona/{zona_a['id']}/unit/{unit['id']}")
    assert lepas.status_code == 200
    assert client.get(f"/api/kawasan/{kid}").json()["unit"][0]["zona_id"] is None
    detail_proyek = client.get(f"/api/proyek/{unit['id']}").json()
    assert detail_proyek["kawasan_id"] == kid and detail_proyek["zona_id"] is None
    assert (
        client.delete(f"/api/kawasan/{kid}/zona/{zona_a['id']}/unit/{unit['id']}").status_code
        == 404
    )
    # Tempel lagi untuk peta.
    assert (
        client.post(f"/api/kawasan/{kid}/zona/{zona_a['id']}/unit/{unit['id']}").status_code == 200
    )

    # Koneksi antarzona: urutan dinormalkan, duplikat ditolak.
    koneksi = client.post(
        f"/api/kawasan/{kid}/koneksi",
        json={
            "zona_a": zona_b["id"],
            "zona_b": zona_a["id"],
            "jenis": "pedestrian",
            "catatan": "trotoar",
        },
    )
    assert koneksi.status_code == 201, koneksi.text
    kon = koneksi.json()
    assert kon["zona_a"] == min(zona_a["id"], zona_b["id"])
    assert kon["zona_b"] == max(zona_a["id"], zona_b["id"])
    duplikat = client.post(
        f"/api/kawasan/{kid}/koneksi",
        json={"zona_a": zona_a["id"], "zona_b": zona_b["id"], "jenis": "jalan_utama"},
    )
    assert duplikat.status_code == 409
    assert (
        client.post(
            f"/api/kawasan/{kid}/koneksi",
            json={"zona_a": zona_a["id"], "zona_b": zona_b["id"], "jenis": "kereta"},
        ).status_code
        == 422
    )
    assert (
        client.post(
            f"/api/kawasan/{kid}/koneksi",
            json={"zona_a": zona_a["id"], "zona_b": 9999, "jenis": "jalan_utama"},
        ).status_code
        == 422
    )
    daftar_kon = client.get(f"/api/kawasan/{kid}/koneksi")
    assert daftar_kon.status_code == 200 and len(daftar_kon.json()) == 1

    # Peta SVG skematis.
    peta = client.get(f"/api/kawasan/{kid}/peta.svg")
    assert peta.status_code == 200
    assert "image/svg+xml" in peta.headers["content-type"]
    assert peta.text.lstrip().startswith("<svg")
    assert "skematis" in peta.text.lower()
    assert "bukan denah to-scale" in peta.text.lower()
    assert "Zona Kelas Baru" in peta.text and "Zona Taman" in peta.text
    assert 'class="koneksi"' in peta.text
    assert 'class="vegetasi"' in peta.text
    assert 'class="unit"' in peta.text

    # Ringkasan Markdown memuat zona + koneksi.
    md = client.get(f"/api/kawasan/{kid}/ringkasan.md")
    assert md.status_code == 200
    assert "text/markdown" in md.headers["content-type"]
    assert "# Ringkasan Kawasan — Sekolah Harapan" in md.text
    assert "Zona Kelas Baru" in md.text
    assert "Koneksi antarzona" in md.text
    assert "perkiraan awal" in md.text.lower()

    # Hapus koneksi.
    hapus_kon = client.delete(f"/api/kawasan/{kid}/koneksi/{kon['id']}")
    assert hapus_kon.status_code == 200
    assert client.delete(f"/api/kawasan/{kid}/koneksi/{kon['id']}").status_code == 404
    assert client.get(f"/api/kawasan/{kid}/koneksi").json() == []

    # Hapus zona B: unit di zona A tetap, koneksi tersisa ikut hilang.
    assert (
        client.post(
            f"/api/kawasan/{kid}/koneksi",
            json={"zona_a": zona_a["id"], "zona_b": zona_b["id"], "jenis": "jalur_hijau"},
        ).status_code
        == 201
    )
    hapus_zona = client.delete(f"/api/kawasan/{kid}/zona/{zona_b['id']}")
    assert hapus_zona.status_code == 200
    assert client.get(f"/api/kawasan/{kid}/koneksi").json() == []
    assert client.get(f"/api/kawasan/{kid}").json()["jumlah_unit"] == 1

    # Pengguna lain: 404 di semua endpoint zona/koneksi/peta.
    _keluar(client)
    _daftar(client, ANGGOTA2)
    assert client.get(f"/api/kawasan/{kid}/zona").status_code == 404
    assert client.post(f"/api/kawasan/{kid}/zona", json=ZONA_A).status_code == 404
    assert client.get(f"/api/kawasan/{kid}/peta.svg").status_code == 404
    assert client.get(f"/api/kawasan/{kid}/koneksi").status_code == 404
    assert client.delete(f"/api/kawasan/{kid}/zona/{zona_a['id']}").status_code == 404


def test_ekspor_impor_kawasan_dengan_ruang_kerja_dan_validasi(client: TestClient) -> None:
    _daftar(client)
    kid = _buat_kawasan(client)
    zona_a = client.post(f"/api/kawasan/{kid}/zona", json=ZONA_A).json()
    zona_b = client.post(f"/api/kawasan/{kid}/zona", json=ZONA_B).json()
    unit_a = _buat_unit(client, kid, nama="Unit A")
    unit_b = _buat_unit(client, kid, nama="Unit B")
    assert (
        client.post(f"/api/kawasan/{kid}/zona/{zona_a['id']}/unit/{unit_a['id']}").status_code
        == 200
    )
    assert (
        client.post(
            f"/api/kawasan/{kid}/koneksi",
            json={"zona_a": zona_a["id"], "zona_b": zona_b["id"], "jenis": "jalan_lingkungan"},
        ).status_code
        == 201
    )
    ws = client.put(
        f"/api/proyek/{unit_a['id']}/ruang-kerja",
        json={
            "decisions": [
                {
                    "id": "d-1",
                    "judul": "Ventilasi",
                    "keputusan": "Jendela silang",
                    "alasan": "Nyaman",
                    "status": "diterapkan",
                }
            ],
            "timeline": [{"kode": "denah", "label": "Denah", "selesai": False, "catatan": ""}],
            "parameters": {"catatan": "unit A"},
        },
    )
    assert ws.status_code == 200

    ekspor = client.get(f"/api/kawasan/{kid}/ekspor")
    assert ekspor.status_code == 200
    assert "attachment" in ekspor.headers["content-disposition"]
    data = ekspor.json()
    assert data["format"] == "dexter-kawasan" and data["versi"] == 1
    assert data["kawasan"]["nama"] == "Sekolah Harapan"
    assert len(data["zona"]) == 2 and len(data["koneksi"]) == 1 and len(data["unit"]) == 2
    unit_ekspor_a = next(u for u in data["unit"] if u["proyek"]["nama"] == "Unit A")
    assert unit_ekspor_a["ruang_kerja"]["decisions"][0]["judul"] == "Ventilasi"
    assert unit_ekspor_a["zona"] == zona_a["id"]
    assert unit_b["id"]

    # Impor ulang sebagai kawasan baru + ruang kerja terbawa.
    data_impor = {**data, "kawasan": {**data["kawasan"], "nama": "Sekolah Impor"}}
    data_impor["unit"] = [
        {**u, "proyek": {**u["proyek"], "nama": f"{u['proyek']['nama']} Impor"}}
        for u in data["unit"]
    ]
    impor = client.post("/api/kawasan/impor", json=data_impor)
    assert impor.status_code == 201, impor.text
    baru = impor.json()
    baru_id = baru["id"]
    assert baru["nama"] == "Sekolah Impor"
    assert baru["jumlah_unit"] == 2 and baru["jumlah_zona"] == 2
    assert len(baru["koneksi"]) == 1
    assert len(baru["unit"]) == 2
    assert len(baru["zona"]) == 2
    assert all(z["id"] != zona_a["id"] for z in baru["zona"])
    unit_baru_a = next(u for u in baru["unit"] if u["nama"] == "Unit A Impor")
    assert unit_baru_a["zona_nama"] == "Zona Kelas"
    ws_baru = client.get(f"/api/proyek/{unit_baru_a['id']}/ruang-kerja").json()
    assert ws_baru["decisions"][0]["judul"] == "Ventilasi"
    assert ws_baru["parameters"]["catatan"] == "unit A"
    assert client.get(f"/api/kawasan/{baru_id}/peta.svg").status_code == 200

    jumlah_awal = len(client.get("/api/kawasan").json())

    # Semua impor tidak valid ditolak sebelum ada baris tersimpan.
    salah_lokasi = {
        **data_impor,
        "unit": [
            {
                **data_impor["unit"][0],
                "proyek": {**data_impor["unit"][0]["proyek"], "kabupaten": "Sleman"},
            },
            data_impor["unit"][1],
        ],
    }
    r1 = client.post("/api/kawasan/impor", json=salah_lokasi)
    assert r1.status_code == 422
    assert "lokasi unit" in r1.json()["detail"].lower()

    salah_zona = {
        **data_impor,
        "koneksi": [{**data_impor["koneksi"][0], "zona_b": 999999}],
    }
    r2 = client.post("/api/kawasan/impor", json=salah_zona)
    assert r2.status_code == 422

    salah_unit_zona = {
        **data_impor,
        "unit": [{**data_impor["unit"][0], "zona": 999999}, data_impor["unit"][1]],
    }
    r3 = client.post("/api/kawasan/impor", json=salah_unit_zona)
    assert r3.status_code == 422

    r4 = client.post("/api/kawasan/impor", json={**data_impor, "format": "dexter-proyek"})
    assert r4.status_code == 422

    assert len(client.get("/api/kawasan").json()) == jumlah_awal

    # Impor tanpa sesi -> 401.
    _keluar(client)
    assert client.post("/api/kawasan/impor", json=data_impor).status_code == 401


def test_rate_limit_aksi_kawasan(client: TestClient) -> None:
    _daftar(client)
    client.app.state.rate_limiter = BatasLaju(  # type: ignore[attr-defined]
        batas_khusus={"kawasan": (2, 60.0)}
    )
    assert client.post("/api/kawasan", json=KAWASAN).status_code == 201
    assert client.post("/api/kawasan", json={**KAWASAN, "nama": "Kedua"}).status_code == 201
    terbatas = client.post("/api/kawasan", json={**KAWASAN, "nama": "Ketiga"})
    assert terbatas.status_code == 429
    assert int(terbatas.headers["retry-after"]) >= 1
