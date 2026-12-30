"""Tes pembatas laju in-memory."""

from __future__ import annotations

from structcollapse.api.ratelimit import BatasLaju, buat_batas_laju


def test_sliding_window_menolak_setelah_batas() -> None:
    limiter = BatasLaju()
    assert limiter.periksa("uji", "ip-1", 3, 60.0) == 0.0
    assert limiter.periksa("uji", "ip-1", 3, 60.0) == 0.0
    assert limiter.periksa("uji", "ip-1", 3, 60.0) == 0.0
    sisa = limiter.periksa("uji", "ip-1", 3, 60.0)
    assert sisa > 0.0
    # Kunci dan aksi berbeda tidak saling memengaruhi.
    assert limiter.periksa("uji", "ip-2", 3, 60.0) == 0.0
    assert limiter.periksa("lain", "ip-1", 3, 60.0) == 0.0


def test_nonaktif_dan_override_aksi() -> None:
    mati = BatasLaju(aktif=False)
    for _ in range(10):
        assert mati.periksa("uji", "ip", 1, 1.0) == 0.0
    khusus = BatasLaju(batas_khusus={"uji": (2, 60.0)})
    assert khusus.periksa("uji", "ip", 100, 60.0) == 0.0
    assert khusus.periksa("uji", "ip", 100, 60.0) == 0.0
    assert khusus.periksa("uji", "ip", 100, 60.0) > 0.0


def test_batas_nol_dan_bersihkan() -> None:
    limiter = BatasLaju()
    assert limiter.periksa("uji", "ip", 0, 60.0) == 0.0
    limiter.periksa("uji", "ip", 5, 60.0)
    limiter.bersihkan()
    assert limiter.periksa("uji", "ip", 5, 60.0) == 0.0


def test_buat_batas_laju_env(monkeypatch) -> None:
    monkeypatch.setenv("DEXTER_RATE_LIMIT", "0")
    assert buat_batas_laju().aktif is False
    monkeypatch.setenv("DEXTER_RATE_LIMIT", "2")
    aktif = buat_batas_laju()
    assert aktif.aktif is True
    assert aktif.batas_khusus["masuk"] == (60, 300.0)
    assert aktif.batas_khusus["impor"] == (60, 60.0)
    monkeypatch.setenv("DEXTER_RATE_LIMIT", "bukan-angka")
    assert buat_batas_laju().aktif is True
