"""Tes konten panduan 6 komponen struktur."""

from structcollapse.guide.content import GUIDE_ARTICLES, get_article, list_articles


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
