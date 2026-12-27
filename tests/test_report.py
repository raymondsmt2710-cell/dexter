"""Tes laporan PDF dan Excel serta endpoint unduhannya."""

from io import BytesIO
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from structcollapse.api.app import create_app
from structcollapse.assessment.project import validate_project
from structcollapse.estimate.estimate import estimate_material
from structcollapse.estimate.prices import DEFAULT_PRICES
from structcollapse.estimate.rab import susun_rab
from structcollapse.report.laporan import buat_laporan_excel, buat_laporan_pdf

PROYEK = {
    "nama": "Rumah Laporan",
    "fungsi": "rumah_tinggal",
    "provinsi": "Jawa Tengah",
    "kabupaten": "Semarang",
    "luas_m2": 100.0,
    "jumlah_lantai": 2,
    "tinggi_lantai_m": 3.2,
    "sistem_struktur": "rangka_beton",
    "catatan": "uji laporan",
}


def _data_laporan():
    project = validate_project(PROYEK)
    lines = estimate_material(project.luas_m2, project.jumlah_lantai)
    rab, total = susun_rab(lines, list(DEFAULT_PRICES))
    return project, lines, rab, total


def test_pdf_header_dan_ukuran() -> None:
    project, lines, rab, total = _data_laporan()
    data = buat_laporan_pdf(project, lines, rab, total)
    assert isinstance(data, bytes)
    assert data.startswith(b"%PDF-")
    assert len(data) > 1000


def test_excel_berisi_data_dan_jejak_harga() -> None:
    project, lines, rab, total = _data_laporan()
    data = buat_laporan_excel(project, lines, rab, total)
    wb = load_workbook(BytesIO(data))
    ws = wb.active
    teks = " | ".join(
        str(cell.value) for row in ws.iter_rows() for cell in row if cell.value is not None
    )
    assert "Rumah Laporan" in teks
    assert "perkiraan awal" in teks.lower()
    assert "Contoh" in teks
    assert "2026-12-03" in teks
    assert "Wilayah" in teks and "Sumber" in teks and "Tanggal" in teks
    assert "Rumus" in teks
    nilai = [cell.value for row in ws.iter_rows() for cell in row]
    assert any(isinstance(v, (int, float)) and abs(v - total) < 1e-6 for v in nilai)


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    return TestClient(
        create_app(
            web_dist=None,
            db_url=f"sqlite:///{tmp_path / 'lap.db'}",
            secret_key="uji",
        )
    )


def _buat_proyek(client: TestClient) -> int:
    r = client.post("/api/proyek", json=PROYEK)
    assert r.status_code == 201
    return int(r.json()["id"])


def test_endpoint_pdf_dan_excel(client: TestClient) -> None:
    pid = _buat_proyek(client)
    pdf = client.get(f"/api/proyek/{pid}/laporan.pdf")
    assert pdf.status_code == 200
    assert pdf.headers["content-type"].startswith("application/pdf")
    assert "attachment" in pdf.headers["content-disposition"]
    assert pdf.content.startswith(b"%PDF-")

    xlsx = client.get(f"/api/proyek/{pid}/laporan.xlsx")
    assert xlsx.status_code == 200
    assert "spreadsheetml" in xlsx.headers["content-type"]
    assert "attachment" in xlsx.headers["content-disposition"]
    wb = load_workbook(BytesIO(xlsx.content))
    teks = " | ".join(
        str(cell.value) for row in wb.active.iter_rows() for cell in row if cell.value is not None
    )
    assert "Rumah Laporan" in teks


def test_endpoint_laporan_404(client: TestClient) -> None:
    assert client.get("/api/proyek/999/laporan.pdf").status_code == 404
    assert client.get("/api/proyek/999/laporan.xlsx").status_code == 404


def test_laporan_mengikuti_kepemilikan(client: TestClient) -> None:
    pemilik = TestClient(client.app)
    lain = TestClient(client.app)
    anonim = TestClient(client.app)
    pemilik.post(
        "/api/auth/daftar",
        json={"email": "pemilik@example.com", "nama": "Pemilik", "password": "rahasia123"},
    )
    lain.post(
        "/api/auth/daftar",
        json={"email": "lain@example.com", "nama": "Lain", "password": "rahasia456"},
    )
    pid = _buat_proyek(pemilik)
    assert pemilik.get(f"/api/proyek/{pid}/laporan.pdf").status_code == 200
    assert lain.get(f"/api/proyek/{pid}/laporan.pdf").status_code == 404
    assert anonim.get(f"/api/proyek/{pid}/laporan.xlsx").status_code == 401
