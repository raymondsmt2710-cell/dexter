"""Tes API backlog: RAB lanjutan, impor, asisten, ruang kerja, dan antrean."""

from __future__ import annotations

import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from structcollapse.api.app import create_app
from structcollapse.api.jobs import JobQueue
from structcollapse.api.ratelimit import BatasLaju
from structcollapse.api.schemas import AnalysisOut, demo_request
from structcollapse.assessment.project import validate_project
from structcollapse.estimate.coefficients import KOEFISIEN
from structcollapse.storage.db import save_project

PROYEK = {
    "nama": "Rumah Backlog",
    "fungsi": "rumah_tinggal",
    "provinsi": "Jawa Tengah",
    "kabupaten": "Semarang",
    "luas_m2": 100.0,
    "jumlah_lantai": 2,
    "tinggi_lantai_m": 3.2,
    "sistem_struktur": "rangka_beton",
    "catatan": "uji backlog",
}
SATUAN = {material: koef.satuan for material, koef in KOEFISIEN.items()}
DAFTAR = {"email": "ani@example.com", "nama": "Ani", "password": "Rahasia123!"}
DAFTAR2 = {"email": "budi@example.com", "nama": "Budi", "password": "Rahasia123!"}


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("DEXTER_RATE_LIMIT", "0")
    app = create_app(
        web_dist=None,
        db_url=f"sqlite:///{tmp_path / 'backlog.db'}",
        secret_key="rahasia-uji-backlog",
    )
    with TestClient(app) as test_client:
        yield test_client


def _daftar(client: TestClient, data: dict[str, str] | None = None) -> int:
    r = client.post("/api/auth/daftar", json=data or DAFTAR)
    assert r.status_code == 201, r.text
    return int(r.json()["id"])


def _buat_proyek(client: TestClient) -> int:
    r = client.post("/api/proyek", json=PROYEK)
    assert r.status_code == 201, r.text
    return int(r.json()["id"])


def _csv_harga() -> str:
    return (
        "material,satuan,wilayah,harga,sumber,tanggal\n"
        f"beton,{SATUAN['beton']},Semarang,1200000,Survei toko,2026-12-20\n"
    )


def test_security_headers_dan_precheck(client: TestClient) -> None:
    health = client.get("/api/health")
    assert health.headers["x-content-type-options"] == "nosniff"
    assert health.headers["x-frame-options"] == "DENY"
    assert health.headers["referrer-policy"] == "no-referrer"

    payload = {
        "n_bays_x": 2,
        "n_bays_z": 1,
        "n_stories": 2,
        "bay_width_x": 4.0,
        "bay_width_z": 4.0,
        "story_height": 3.2,
        "gravity_per_floor_node": 10_000.0,
        "lateral_top": 5_000.0,
        "lateral_direction": "X",
        "support_type": "fixed",
    }
    r = client.post("/api/analisis/precheck", json=payload)
    assert r.status_code == 200
    body = r.json()
    assert body["perkiraan_awal"] is True
    assert body["items"]
    assert all(item["status_rujukan"] == "perlu_konfirmasi" for item in body["items"])
    assert "bukan pernyataan kepatuhan" in body["catatan"].lower()
    assert client.post("/api/analisis/precheck", json={**payload, "n_bays_x": 0}).status_code == 422


def test_rab_rentang_eskalasi_dan_kompatibilitas(client: TestClient) -> None:
    r = client.post("/api/rab", json={"luas_m2": 100.0, "jumlah_lantai": 2})
    assert r.status_code == 200
    body = r.json()
    assert body["perkiraan_awal"] is True
    assert len(body["lines"]) == 5
    assert body["rentang"]["variasi_persen"] == 10.0
    assert body["rentang"]["total_min"] < body["total"] < body["rentang"]["total_maks"]
    assert body["eskalasi"]["diterapkan"] is False
    assert any("Harga contoh" in item for item in body["peringatan"])

    harga = [
        {
            "material": material,
            "satuan": SATUAN[material],
            "wilayah": "Semarang",
            "harga": 100_000.0,
            "sumber": "Survei uji",
            "tanggal": "2026-01-01",
        }
        for material in ("beton", "besi", "bata", "semen", "pasir")
    ]
    r2 = client.post(
        "/api/rab",
        json={
            "luas_m2": 100.0,
            "jumlah_lantai": 2,
            "prices": harga,
            "variasi_persen": 15.0,
            "tanggal_rencana": "2027-01-01",
            "eskalasi_tahunan_persen": 10.0,
        },
    )
    assert r2.status_code == 200
    body2 = r2.json()
    assert body2["eskalasi"]["diterapkan"] is True
    assert body2["rentang"]["variasi_persen"] == 15.0
    assert body2["lines"][0]["faktor_eskalasi"] > 1.0
    assert body2["lines"][0]["durasi_eskalasi_hari"] == 365
    assert body2["lines"][0]["harga_dasar"] == 100_000.0

    assert (
        client.post(
            "/api/rab",
            json={"luas_m2": 100.0, "jumlah_lantai": 2, "variasi_persen": 60.0},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/rab",
            json={
                "luas_m2": 100.0,
                "jumlah_lantai": 2,
                "tanggal_rencana": "besok",
            },
        ).status_code
        == 422
    )


def test_rab_skenario_dan_sensitivitas(client: TestClient) -> None:
    payload = {
        "luas_m2": 100.0,
        "jumlah_lantai": 2,
        "tanggal_rencana": "2027-01-01",
        "skenario": [
            {"nama": "Optimis", "variasi_persen": 5.0, "eskalasi_tahunan_persen": 3.0},
            {"nama": "Pesimis", "variasi_persen": 20.0, "eskalasi_tahunan_persen": 10.0},
        ],
    }
    r = client.post("/api/rab/skenario", json=payload)
    assert r.status_code == 200
    body = r.json()
    assert [item["nama"] for item in body["skenario"]] == ["Optimis", "Pesimis"]
    assert body["skenario"][0]["total"] < body["skenario"][1]["total"]
    assert body["dasar"]["nama"] == "Dasar (input)"
    assert "bukan ramalan" in body["catatan"].lower()

    duplikat = {**payload, "skenario": [{"nama": "A"}, {"nama": "A"}]}
    assert client.post("/api/rab/skenario", json=duplikat).status_code == 422
    kosong = {**payload, "skenario": [{"nama": "   "}]}
    assert client.post("/api/rab/skenario", json=kosong).status_code == 422

    sens = client.post(
        "/api/rab/sensitivitas",
        json={
            "luas_m2": 100.0,
            "jumlah_lantai": 2,
            "tanggal_rencana": "2027-01-01",
            "variasi_persen_list": [0, 10],
            "eskalasi_tahunan_persen_list": [0, 5, 10],
        },
    )
    assert sens.status_code == 200
    data = sens.json()
    assert len(data["sel"]) == 2
    assert len(data["sel"][0]) == 3
    assert data["eskalasi_berlaku"] is True
    assert data["sel"][0][0]["total"] < data["sel"][0][1]["total"]
    assert data["sel"][1][0]["total_maks"] > data["sel"][1][0]["total_min"]
    assert (
        client.post(
            "/api/rab/sensitivitas",
            json={"luas_m2": 100.0, "jumlah_lantai": 2, "variasi_persen_list": []},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/rab/sensitivitas",
            json={"luas_m2": 100.0, "jumlah_lantai": 2, "variasi_persen_list": [-5]},
        ).status_code
        == 422
    )


def test_impor_harga_anonim_dan_riwayat_pengguna(client: TestClient) -> None:
    anon = client.post("/api/harga/impor", json={"format": "csv", "teks": _csv_harga()})
    assert anon.status_code == 200
    body = anon.json()
    assert body["semua_valid"] is True and body["tersimpan"] is False
    assert body["batch_id"] is None
    assert client.get("/api/harga/riwayat").status_code == 401

    _daftar(client)
    r = client.post(
        "/api/harga/impor",
        json={"format": "csv", "teks": _csv_harga(), "nama_berkas": "semarang.csv"},
    )
    assert r.status_code == 200
    assert r.json()["tersimpan"] is True
    batch_id = r.json()["batch_id"]
    assert isinstance(batch_id, int)
    riwayat = client.get("/api/harga/riwayat")
    assert riwayat.status_code == 200
    assert len(riwayat.json()) == 1
    assert riwayat.json()[0]["nama_berkas"] == "semarang.csv"
    detail = client.get(f"/api/harga/riwayat/{batch_id}")
    assert detail.status_code == 200
    assert detail.json()["harga"][0]["material"] == "beton"
    assert detail.json()["harga"][0]["wilayah"] == "Semarang"

    # Pengguna lain tidak dapat melihat riwayat milik pengguna pertama.
    client.post("/api/auth/keluar")
    _daftar(client, DAFTAR2)
    assert client.get("/api/harga/riwayat").json() == []
    assert client.get(f"/api/harga/riwayat/{batch_id}").status_code == 404

    invalid = client.post(
        "/api/harga/impor",
        json={
            "format": "csv",
            "teks": "material,satuan,wilayah,harga,sumber,tanggal\nbeton,m2,S,1,,2026-01-01\n",
        },
    )
    assert invalid.status_code == 422
    assert (
        client.post(
            "/api/harga/impor",
            json={"format": "xlsx", "xlsx_base64": "tidak-valid!"},
        ).status_code
        == 422
    )


def test_impor_tanah_dan_catatan_jujur(client: TestClient) -> None:
    r = client.post(
        "/api/tanah/impor",
        json={
            "format": "csv",
            "teks": "titik,jenis,kedalaman_m,nilai\nBH-1,sondir,1,10\nBH-1,spt,2,8\n",
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["jumlah_bacaan"] == 2
    assert body["semua_valid"] is True
    assert {item["jenis"] for item in body["seri"]} == {"sondir", "boring"}
    assert "tidak menyimpulkan" in body["catatan"].lower()
    assert (
        client.post(
            "/api/tanah/impor",
            json={"format": "csv", "teks": "titik,jenis,kedalaman_m\nA,sondir,1\n"},
        ).status_code
        == 422
    )


def test_asisten_dan_guardrail_endpoint(client: TestClient) -> None:
    r = client.post("/api/asisten/tanya", json={"pertanyaan": "Pondasi apa yang dipakai?"})
    assert r.status_code == 200
    body = r.json()
    assert body["topik"] == "pondasi"
    assert body["sitasi"]
    assert body["perkiraan_awal"] is True
    assert client.post("/api/asisten/tanya", json={"pertanyaan": "   "}).status_code == 422

    aman = client.post(
        "/api/asisten/guardrail",
        json={
            "teks": "Beban 10000 N. Ini perkiraan awal dan perlu insinyur.",
            "konteks": {"beban": 10000},
        },
    )
    assert aman.status_code == 200
    assert aman.json()["aman"] is True
    tolak = client.post(
        "/api/asisten/guardrail",
        json={"teks": "Gunakan pondasi tiang pancang."},
    )
    assert tolak.status_code == 200
    assert tolak.json()["aman"] is False
    assert any(
        item["kode"] == "pondasi-tanah-tidak-ada" or item["kode"] == "pondasi-tanpa-tanah"
        for item in tolak.json()["temuan"]
    )


def test_rate_limit_429_dan_header_retry_after(client: TestClient) -> None:
    client.app.state.rate_limiter = BatasLaju(batas_khusus={"asisten": (2, 60.0)})  # type: ignore[attr-defined]
    pertanyaan = {"pertanyaan": "Apa itu SNI?"}
    assert client.post("/api/asisten/tanya", json=pertanyaan).status_code == 200
    assert client.post("/api/asisten/tanya", json=pertanyaan).status_code == 200
    terbatas = client.post("/api/asisten/tanya", json=pertanyaan)
    assert terbatas.status_code == 429
    assert int(terbatas.headers["retry-after"]) >= 1


def test_ruang_kerja_lengkap_dan_isolasi_pemilik(client: TestClient) -> None:
    pid_anon = _buat_proyek(client)
    # Proyek anonim Fase 1 dapat dibaca, tetapi ruang kerjanya butuh akun.
    assert client.get(f"/api/proyek/{pid_anon}/ringkasan").status_code == 200
    assert client.get(f"/api/proyek/{pid_anon}/ruang-kerja").status_code == 401

    _daftar(client)
    pid = _buat_proyek(client)
    kosong = client.get(f"/api/proyek/{pid}/ruang-kerja")
    assert kosong.status_code == 200
    assert kosong.json()["tersimpan"] is False
    assert kosong.json()["nomor_revisi"] == 0

    payload = {
        "decisions": [
            {
                "id": "d-1",
                "judul": "Struktur utama",
                "keputusan": "Rangka beton",
                "alasan": "Kesepakatan keluarga",
                "status": "diterapkan",
            }
        ],
        "timeline": [
            {"kode": "denah", "label": "Denah dan lahan", "selesai": True, "catatan": ""},
            {"kode": "tanah", "label": "Penyelidikan tanah", "selesai": False, "catatan": ""},
        ],
        "parameters": {"luas_m2": 100, "catatan": "uji"},
        "catatan": "revisi awal",
    }
    r = client.put(f"/api/proyek/{pid}/ruang-kerja", json=payload)
    assert r.status_code == 200
    body = r.json()
    assert body["tersimpan"] is True
    assert body["nomor_revisi"] == 1
    assert body["decisions"][0]["judul"] == "Struktur utama"

    payload2 = {**payload, "parameters": {"luas_m2": 110}, "catatan": "ubah luas"}
    assert client.put(f"/api/proyek/{pid}/ruang-kerja", json=payload2).json()["nomor_revisi"] == 2
    revisi = client.get(f"/api/proyek/{pid}/ruang-kerja/revisi")
    assert revisi.status_code == 200
    assert [item["nomor"] for item in revisi.json()] == [2, 1]
    pulih = client.post(f"/api/proyek/{pid}/ruang-kerja/revisi/1/pulihkan")
    assert pulih.status_code == 200
    assert pulih.json()["parameters"]["luas_m2"] == 100
    assert pulih.json()["nomor_revisi"] == 3
    assert client.post(f"/api/proyek/{pid}/ruang-kerja/revisi/99/pulihkan").status_code == 404

    # Validasi payload: field asing, parameter terlalu besar, status salah.
    assert (
        client.put(
            f"/api/proyek/{pid}/ruang-kerja",
            json={**payload, "field_asing": 1},
        ).status_code
        == 422
    )
    besar = client.put(
        f"/api/proyek/{pid}/ruang-kerja",
        json={**payload, "parameters": {"besar": "x" * 60_000}},
    )
    assert besar.status_code == 422
    assert (
        client.put(
            f"/api/proyek/{pid}/ruang-kerja",
            json={
                **payload,
                "decisions": [{"id": "x", "judul": "x", "keputusan": "x", "status": "aneh"}],
            },
        ).status_code
        == 422
    )

    # Tautan berbagi baca-saja dan pencabutan.
    share = client.post(f"/api/proyek/{pid}/bagikan")
    assert share.status_code == 201
    token = share.json()["token"]
    daftar = client.get(f"/api/proyek/{pid}/bagikan")
    assert len(daftar.json()) == 1
    publik = client.get(f"/api/bagikan/{token}")
    assert publik.status_code == 200
    isi = publik.json()
    assert isi["proyek"]["nama"] == PROYEK["nama"]
    assert "Ringkasan Keputusan Proyek" in isi["ringkasan_markdown"]
    assert "Lembar Diskusi Insinyur" in isi["diskusi_markdown"]
    assert "ani@example.com" not in publik.text
    assert client.delete(f"/api/proyek/{pid}/bagikan/{share.json()['id']}").status_code == 204
    assert client.get(f"/api/bagikan/{token}").status_code == 404

    # Ringkasan JSON, Markdown, dan lembar diskusi.
    ringkasan = client.get(f"/api/proyek/{pid}/ringkasan")
    assert ringkasan.status_code == 200
    assert ringkasan.json()["jumlah_revisi"] == 3
    assert ringkasan.json()["data_hilang"]
    md = client.get(f"/api/proyek/{pid}/ringkasan.md")
    assert md.status_code == 200
    assert "text/markdown" in md.headers["content-type"]
    assert "Ringkasan Keputusan Proyek" in md.text
    diskusi = client.get(f"/api/proyek/{pid}/diskusi.md")
    assert diskusi.status_code == 200
    assert "Lembar Diskusi Insinyur" in diskusi.text

    # Ekspor lalu impor sebagai proyek baru.
    ekspor = client.get(f"/api/proyek/{pid}/ekspor")
    assert ekspor.status_code == 200
    data = ekspor.json()
    assert data["format"] == "dexter-proyek" and data["versi"] == 1
    data["proyek"]["nama"] = "Rumah Impor"
    impor = client.post("/api/proyek/impor", json=data)
    assert impor.status_code == 201
    baru = impor.json()["id"]
    assert impor.json()["nama"] == "Rumah Impor"
    ws_baru = client.get(f"/api/proyek/{baru}/ruang-kerja").json()
    assert ws_baru["decisions"][0]["judul"] == "Struktur utama"

    # Proyek milik pengguna lain -> 404; tanpa sesi -> 401.
    client.post("/api/auth/keluar")
    assert client.get(f"/api/proyek/{pid}/ruang-kerja").status_code == 401
    assert client.post("/api/proyek/impor", json=data).status_code == 401
    _daftar(client, DAFTAR2)
    assert client.get(f"/api/proyek/{pid}/ruang-kerja").status_code == 404
    assert client.get(f"/api/proyek/{pid}/ekspor").status_code == 404
    assert client.get(f"/api/proyek/{pid}/ringkasan").status_code == 404
    assert client.post(f"/api/proyek/{pid}/bagikan").status_code == 404
    assert client.get(f"/api/proyek/{pid}/bagikan").status_code == 404


def test_proyek_demo_tidak_dapat_diekspor(client: TestClient) -> None:
    uid = _daftar(client)
    engine = client.app.state.engine  # type: ignore[attr-defined]
    demo_id = save_project(
        engine,
        validate_project({**PROYEK, "nama": "Rumah Contoh"}),
        user_id=uid,
        is_demo=True,
    )
    r = client.get(f"/api/proyek/{demo_id}/ekspor")
    assert r.status_code == 400
    assert "data contoh" in r.json()["detail"].lower()
    daftar = client.get("/api/proyek")
    assert daftar.status_code == 200
    assert all(item["nama"] != "Rumah Contoh" for item in daftar.json())


def test_pekerjaan_antrean_nyata_selesai_dan_gagal(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("structcollapse.api.jobs.is_solver_available", lambda: True)
    contoh = demo_request().model_dump()
    hasil_uji = AnalysisOut(
        model={"nodes": [], "elements": []},
        displacements=[],
        reactions=[],
        summary={
            "max_displacement": 0.0,
            "max_displacement_node": 1,
            "top_node_tag": 1,
            "top_ux": 0.0,
            "top_uy": 0.0,
            "top_uz": 0.0,
            "total_fx": 0.0,
            "total_fy": 0.0,
            "total_fz": 0.0,
            "total_mx": 0.0,
            "total_my": 0.0,
            "total_mz": 0.0,
            "node_count": 0,
            "element_count": 0,
            "story_count": 1,
            "height": 3.0,
        },
        notes=[],
        elapsed_ms=0.1,
        solver="uji",
        disclaimer="perkiraan awal",
    )
    client.app.state.job_queue = JobQueue(runner=lambda _req: hasil_uji)  # type: ignore[attr-defined]
    r = client.post("/api/pekerjaan/analisis", json=contoh)
    assert r.status_code == 202
    awal = r.json()
    assert awal["status"] == "queued"
    assert awal["fase"]
    job_id = awal["id"]
    hasil = None
    for _ in range(100):
        poll = client.get(f"/api/pekerjaan/{job_id}")
        assert poll.status_code == 200
        hasil = poll.json()
        if hasil["status"] in {"done", "error"}:
            break
        time.sleep(0.02)
    assert hasil is not None and hasil["status"] == "done"
    assert hasil["hasil"]["solver"] == "uji"
    assert hasil["selesai_pada"] is not None
    assert "memori" in hasil["catatan"].lower()
    assert client.get("/api/pekerjaan/tidak-ada").status_code == 404

    def gagal(_req: object) -> AnalysisOut:
        raise RuntimeError("solver meledak")

    client.app.state.job_queue = JobQueue(runner=gagal)  # type: ignore[attr-defined]
    r2 = client.post("/api/pekerjaan/analisis", json=contoh)
    assert r2.status_code == 202
    job2 = r2.json()["id"]
    hasil2 = None
    for _ in range(100):
        hasil2 = client.get(f"/api/pekerjaan/{job2}").json()
        if hasil2["status"] in {"done", "error"}:
            break
        time.sleep(0.02)
    assert hasil2 is not None and hasil2["status"] == "error"
    assert "meledak" in hasil2["error"]
