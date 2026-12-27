"""Referensi standar SNI untuk aplikasi Dexter.

Modul ini **tidak** menyimpan angka, pasal, atau tabel standar. Edisi standar
yang berlaku belum terverifikasi daring, sehingga semua entri ditandai
``perlu_konfirmasi``. Aplikasi tidak boleh menampilkan angka standar sampai
edisi dikonfirmasi dari sumber resmi (BSN / PUPR).
"""

from structcollapse.standards.references import (
    STANDARD_REFS,
    StandardRef,
    default_standards,
)

__all__ = ["STANDARD_REFS", "StandardRef", "default_standards"]
