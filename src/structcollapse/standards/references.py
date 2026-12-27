"""Daftar referensi standar SNI beserta status verifikasinya.

Aturan anti-halusinasi
======================
Setiap entri hanya memuat **judul umum** dan status verifikasi. Tidak ada
nomor pasal, nomor tabel, atau koefisien yang ditulis di sini. Edisi standar
masih ``perlu dikonfirmasi`` karena belum diverifikasi dari sumber resmi.

Bila nanti edisi terverifikasi, ubah ``edisi`` dan ``status_verifikasi``
entri yang bersangkutan, isi ``sumber_url``, dan tambahkan catatan sumbernya.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

StatusVerifikasi = Literal["terverifikasi", "perlu_konfirmasi"]

_EDISI_BELUM = "perlu dikonfirmasi"
_CATATAN_UMUM = (
    "Edisi belum diverifikasi dari sumber resmi. Konfirmasi ke BSN (bsn.go.id) "
    "atau Kementerian PUPR sebelum memakai angka standar ini."
)


@dataclass(frozen=True)
class StandardRef:
    """Satu referensi standar SNI.

    Attributes:
        kode: Kode standar, mis. ``"SNI 1727"``.
        judul: Judul umum standar (bukan kutipan resmi).
        edisi: Tahun/edisi standar, atau ``"perlu dikonfirmasi"``.
        status_verifikasi: ``"terverifikasi"`` bila edisi sudah dicek dari
            sumber resmi, selain itu ``"perlu_konfirmasi"``.
        sumber_url: Tautan sumber resmi bila ada.
        catatan: Catatan tambahan untuk pengguna.
    """

    kode: str
    judul: str
    edisi: str
    status_verifikasi: StatusVerifikasi
    sumber_url: str | None
    catatan: str


STANDARD_REFS: tuple[StandardRef, ...] = (
    StandardRef(
        kode="SNI 1727",
        judul="Beban desain minimum untuk bangunan gedung",
        edisi=_EDISI_BELUM,
        status_verifikasi="perlu_konfirmasi",
        sumber_url=None,
        catatan=_CATATAN_UMUM,
    ),
    StandardRef(
        kode="SNI 1726",
        judul="Tata cara perencanaan ketahanan gempa untuk struktur bangunan gedung",
        edisi=_EDISI_BELUM,
        status_verifikasi="perlu_konfirmasi",
        sumber_url=None,
        catatan=_CATATAN_UMUM,
    ),
    StandardRef(
        kode="SNI 2847",
        judul="Persyaratan beton struktural untuk bangunan gedung",
        edisi=_EDISI_BELUM,
        status_verifikasi="perlu_konfirmasi",
        sumber_url=None,
        catatan=_CATATAN_UMUM,
    ),
    StandardRef(
        kode="SNI 1729",
        judul="Spesifikasi untuk bangunan gedung baja struktural",
        edisi=_EDISI_BELUM,
        status_verifikasi="perlu_konfirmasi",
        sumber_url=None,
        catatan=_CATATAN_UMUM,
    ),
    StandardRef(
        kode="SNI 8460",
        judul="Persyaratan perancangan geoteknik",
        edisi=_EDISI_BELUM,
        status_verifikasi="perlu_konfirmasi",
        sumber_url=None,
        catatan=(
            _CATATAN_UMUM + " Rujukan penyelidikan tanah dan perancangan pondasi wajib "
            "divalidasi ahli geoteknik."
        ),
    ),
)


def default_standards() -> list[StandardRef]:
    """Kembalikan salinan daftar standar bawaan.

    Salinan baru dikembalikan setiap panggilan agar pemanggil tidak bisa
    mengubah daftar global.
    """
    return list(STANDARD_REFS)


__all__ = ["STANDARD_REFS", "StandardRef", "StatusVerifikasi", "default_standards"]
