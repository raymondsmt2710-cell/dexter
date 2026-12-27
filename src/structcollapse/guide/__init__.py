"""Konten panduan struktur untuk Dexter.

Modul ini memuat penjelasan **kualitatif** dan rumus **geometri/volume** untuk
enam komponen struktur. Tidak ada angka SNI di sini: edisi standar belum
terverifikasi, dan desain (dimensi serta tulangan) wajib dihitung insinyur
sipil berwenang.

Setiap rumus wajib menyertakan ``satuan`` agar pengguna tidak salah membaca
hasil.
"""

from structcollapse.guide.content import (
    GUIDE_ARTICLES,
    ComponentSlug,
    Formula,
    GuideArticle,
    get_article,
    list_articles,
)

__all__ = [
    "GUIDE_ARTICLES",
    "ComponentSlug",
    "Formula",
    "GuideArticle",
    "get_article",
    "list_articles",
]
