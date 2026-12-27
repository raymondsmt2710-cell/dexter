"""Tes konten panduan 6 komponen struktur."""

from pathlib import Path

from fastapi.testclient import TestClient

from structcollapse.api.app import create_app
from structcollapse.guide.content import GUIDE_ARTICLES, get_article, list_articles

ROOT = Path(__file__).resolve().parents[1]
WEB_PUBLIC = ROOT / "web" / "public" / "panduan"


def test_enam_komponen_ada() -> None:
    slugs = [a.slug for a in GUIDE_ARTICLES]
    assert slugs == ["pondasi", "sloof", "kolom", "balok", "pelat", "atap"]


def test_setiap_artikel_punya_rumus_asumsi_satuan() -> None:
    for a in GUIDE_ARTICLES:
        assert a.judul
        assert a.ringkasan
        assert a.fungsi
        assert a.rumus, f"{a.slug} tanpa rumus"
        assert a.asumsi
        assert a.satuan
        for f in a.rumus:
            assert f.ekspresi and f.satuan


def test_get_article_tidak_dikenal_none() -> None:
    assert get_article("tidak-ada") is None
    assert get_article("kolom") is not None


def test_list_articles_urutan_stabil() -> None:
    assert [a.slug for a in list_articles()] == [a.slug for a in GUIDE_ARTICLES]


def test_setiap_artikel_punya_gambar_svg() -> None:
    for a in GUIDE_ARTICLES:
        assert a.gambar_url == f"/panduan/{a.slug}.svg"
        path = WEB_PUBLIC / f"{a.slug}.svg"
        assert path.is_file(), f"SVG panduan hilang: {path}"
        isi = path.read_text(encoding="utf-8")
        assert "<svg" in isi and "</svg>" in isi


def test_api_panduan_detail_memuat_gambar_url(tmp_path: Path) -> None:
    client = TestClient(
        create_app(
            web_dist=None,
            db_url=f"sqlite:///{tmp_path / 'guide.db'}",
            secret_key="uji",
        )
    )
    r = client.get("/api/panduan/kolom")
    assert r.status_code == 200
    assert r.json()["gambar_url"] == "/panduan/kolom.svg"
