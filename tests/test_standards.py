"""Tes referensi standar SNI untuk Dexter."""

from structcollapse.standards.references import STANDARD_REFS, default_standards


def test_lima_sni_ada() -> None:
    kode = {s.kode for s in STANDARD_REFS}
    assert kode == {"SNI 1727", "SNI 1726", "SNI 2847", "SNI 1729", "SNI 8460"}


def test_edisi_belum_terverifikasi_ditandai() -> None:
    for s in STANDARD_REFS:
        assert s.status_verifikasi == "perlu_konfirmasi"
        assert s.edisi == "perlu dikonfirmasi"


def test_tidak_ada_angka_pasal_dikarang() -> None:
    for s in STANDARD_REFS:
        assert "Tabel" not in s.judul
        assert s.judul  # tetap ada judul umum


def test_default_standards_kembalikan_salinan() -> None:
    a = default_standards()
    assert len(a) == 5
    a.pop()
    assert len(default_standards()) == 5
