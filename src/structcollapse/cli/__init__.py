"""CLI StructCollapse AI.

Catatan: sengaja TIDAK mengimpor `structcollapse.cli.main` di sini. Bila
modul itu diimpor di `__init__`, menjalankan `python -m structcollapse.cli.main`
memicu RuntimeWarning ("found in sys.modules after import of package").
Pengguna cukup mengimpor `structcollapse.cli` untuk memakai `main` secara
eksplisit:

    from structcollapse.cli import main  # tidak tersedia; gunakan modul main

Atau, yang lebih disarankan, pakai entry point konsol `structcollapse`
(terpasang otomatis lewat `pip install -e .`).
"""
