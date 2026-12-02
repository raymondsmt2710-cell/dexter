"""Satuan dan konstanta fisika.

Semua besaran di StructCollapse memakai satuan SI yang konsisten:
  - panjang : meter (m)
  - gaya    : newton (N)  --> tegangan N/m^2 = Pa
  - massa   : kilogram (kg)
  - waktu   : detik (s)

Mengapa SI ketat? Karena pencampuran satuan (kN dengan mm, atau kg dengan m/s^2)
adalah sumber kesalahan paling umum pada analisis struktur. Semua input dari
pengguna sebaiknya dikonversi ke SI tepat di *boundary* aplikasi (CLI/API),
bukan di dalam mesin hitung.
"""

from __future__ import annotations

# Percepatan gravitasi standar (konvensi CGPM / BIPM, nilai eksak sejak 1901).
# Catatan: SNI 1727 dan ASCE 7 memakai g = 9,81 m/s^2 untuk konversi berat.
# PERLU VERIFIKASI bila proyek Anda mensyaratkan nilai lain.
GRAVITY: float = 9.80665

# Faktor konversi yang sering dipakai.
KN_TO_N: float = 1.0e3
KNM_TO_NM: float = 1.0e3
MPA_TO_PA: float = 1.0e6
KG_TO_N: float = GRAVITY
