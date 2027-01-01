"""Pembatas laju in-memory dan header keamanan untuk API Dexter.

Batasan ini nyata per proses (bukan sekadar UI): permintaan yang melebihi
batas mendapat HTTP 429 dengan ``Retry-After``. Untuk deployment multi-worker
diperlukan penyimpanan bersama (Redis/database) yang belum disertakan.
"""

from __future__ import annotations

import os
import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request

_DEFAULT_JENDELA = 60.0


class BatasLaju:
    """Sliding-window rate limiter sederhana yang aman antar-thread.

    Args:
        aktif: ``False`` untuk menonaktifkan semua pembatasan (mis. pengujian).
        batas_khusus: Override per aksi ``{"masuk": (3, 60.0)}``.
    """

    def __init__(
        self,
        *,
        aktif: bool = True,
        batas_khusus: dict[str, tuple[int, float]] | None = None,
    ) -> None:
        self.aktif = aktif
        self.batas_khusus = dict(batas_khusus or {})
        self._catatan: dict[tuple[str, str], deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def periksa(
        self,
        aksi: str,
        kunci: str,
        batas: int,
        jendela: float = _DEFAULT_JENDELA,
    ) -> float:
        """Catat satu permintaan.

        Returns:
            ``0.0`` bila diizinkan; selain itu sisa detik tunggu (``> 0``).
        """
        if not self.aktif:
            return 0.0
        if aksi in self.batas_khusus:
            batas, jendela = self.batas_khusus[aksi]
        if batas <= 0:
            return 0.0
        sekarang = time.monotonic()
        batas_waktu = sekarang - jendela
        kunci_penuh = (aksi, kunci)
        with self._lock:
            antrean = self._catatan[kunci_penuh]
            while antrean and antrean[0] <= batas_waktu:
                antrean.popleft()
            if len(antrean) >= batas:
                sisa = antrean[0] + jendela - sekarang
                return max(sisa, 0.001)
            antrean.append(sekarang)
            return 0.0

    def bersihkan(self, sebelum: float | None = None) -> None:
        """Buang catatan kosong/kedaluwarsa agar memori tidak tumbuh terus."""
        batas = (time.monotonic() - _DEFAULT_JENDELA) if sebelum is None else sebelum
        with self._lock:
            kosong = [
                key for key, antrean in self._catatan.items() if not antrean or antrean[-1] <= batas
            ]
            for key in kosong:
                del self._catatan[key]


def buat_batas_laju() -> BatasLaju:
    """Buat pembatas laju berdasarkan env ``DEXTER_RATE_LIMIT``.

    Nilai ``0``/``off``/``false`` menonaktifkan pembatasan. Nilai lain dianggap
    faktor pengali batas (mis. ``2`` menggandakan batas bawaan).
    """
    nilai = os.environ.get("DEXTER_RATE_LIMIT", "1").strip().lower()
    if nilai in {"0", "off", "false", "tidak"}:
        return BatasLaju(aktif=False)
    faktor = 1.0
    try:
        faktor = float(nilai)
    except ValueError:
        faktor = 1.0
    if faktor <= 0:
        return BatasLaju(aktif=False)
    batas = {
        "daftar": (20, 300.0),
        "masuk": (30, 300.0),
        "impor": (30, 60.0),
        "kawasan": (30, 60.0),
        "analisis": (60, 60.0),
        "bagikan": (120, 60.0),
        "asisten": (60, 60.0),
    }
    batas_khusus = {
        aksi: (max(1, int(nilai_batas * faktor)), jendela)
        for aksi, (nilai_batas, jendela) in batas.items()
    }
    return BatasLaju(aktif=True, batas_khusus=batas_khusus)


def kunci_klien(request: Request) -> str:
    """Kunci pembatas: IP klien (tanpa mempercayai header proxy sembarangan)."""
    if request.client is not None and request.client.host:
        return request.client.host
    return "tidak-diketahui"


def periksa_batas(
    request: Request,
    aksi: str,
    batas: int,
    jendela: float = _DEFAULT_JENDELA,
    *,
    kunci_tambahan: str = "",
) -> None:
    """Terapkan pembatas laju; lempar HTTP 429 bila melewati batas."""
    limiter = getattr(request.app.state, "rate_limiter", None)
    if not isinstance(limiter, BatasLaju):
        return
    kunci = f"{kunci_klien(request)}|{kunci_tambahan}" if kunci_tambahan else kunci_klien(request)
    sisa = limiter.periksa(aksi, kunci, batas, jendela)
    if sisa > 0:
        detik = max(1, int(sisa + 0.999))
        raise HTTPException(
            status_code=429,
            detail="Terlalu banyak percobaan. Tunggu sebentar lalu coba lagi.",
            headers={"Retry-After": str(detik)},
        )


__all__ = ["BatasLaju", "buat_batas_laju", "kunci_klien", "periksa_batas"]
