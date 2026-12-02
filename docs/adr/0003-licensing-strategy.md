# ADR-0003: Strategi lisensi & penggunaan OpenSees

- **Status**: Accepted
- **Tanggal**: 2026-01-01

## Konteks

OpenSeesPy adalah mesin simulasi elemen hingga yang kuat, gratis, dan menjadi
standar riset. Namun teks `COPYRIGHT`-nya (The Regents of the University of
California) **bukan lisensi open source** menurut definisi OSI. Isinya:

- Izin gratis untuk **entitas pendidikan, penelitian, dan nirlaba**, hanya
  untuk **tujuan non-komersial**.
- Entitas lain boleh memakai/memodifikasi **hanya untuk kepentingan internal**.
- **Distribusi komersial memerlukan izin** dari UC Office of Technology
  Licensing.
- Perangkat lunak diberikan "AS IS" tanpa jaminan.

Ini BUKAN GPL (tidak mewajibkan pembukaan sumber), tetapi justru lebih
ketat untuk kasus komersial: GPL mengizinkan komersial asal sumber dibuka;
lisensi OpenSees melarang komersial tanpa izin.

## Keputusan

1. **OpenSeesPy dipisah ke extra `solver`**, bukan dependensi inti. Aplikasi
   harus tetap bisa `pip install -e .` dan lulus tes tanpa OpenSees.
2. **Impor lazy**: `openseespy` hanya diimpor di dalam implementasi engine,
   tidak di level modul. Kegagalan impor menghasilkan
   `SolverUnavailableError` dengan pesan yang jelas.
3. **Audit lisensi otomatis** (`structcollapse-licenses`) mendeteksi paket
   berisiko setiap kali dependensi berubah. OpenSeesPy diklasifikasikan
   `RESTRICTED` lewat basis pengetahuan eksplisit, karena metadata-nya
   melaporkan `LICENSE.md` yang tidak bisa diklasifikasi otomatis.
4. **Jalan keluar disiapkan sejak awal**: abstraksi engine (ADR-0002)
   memungkinkan penambahan mesin alternatif. Kandidat, dengan catatan lisensi
   masing-masing:

| Alternatif | Lisensi | Catatan untuk komersial |
|-----------|---------|------------------------|
| Mesin FE original (NumPy) | milik Anda | Paling aman; cukup untuk rangka 2D linier |
| code_aster | GPL-3.0 | Mewajibkan sumber dibuka |
| CalculiX | GPL-2.0 | Mewajibkan sumber dibuka |
| frame3dd | GPL-2.0 | Mewajibkan sumber dibuka |
| FEniCS/FEniCSx | LGPL-3.0 | Boleh komersial dengan syarat |
| deal.II | LGPL-2.1 | Boleh komersial dengan syarat |
| OpenSees + lisensi komersial | berbayar | Jalur resmi |

## Alternatif yang ditolak

| Alternatif | Alasan ditolak |
|-----------|----------------|
| Menjadikan OpenSeesPy dependensi wajib | Memaksa semua pengguna menerima lisensi terbatas |
| Tidak memakai OpenSees sama sekali, tulis mesin FE sendiri dari nol | Tidak realistis untuk nonlinear 3D + time history dalam waktu skripsi |
| Mengabaikan masalah lisensi | Risiko hukum; juga melanggar aturan #2 proyek |

## Konsekuensi

**Positif**
- Proyek legal untuk tujuan edukasi/penelitian (kasus paling mungkin).
- Keputusan komersial tetap terbuka tanpa menulis ulang aplikasi.
- Pengguna tahu risikonya dari `doctor` dan `docs/LICENSES.md`.

**Negatif / harus dijaga**
- **Bila proyek ini akan dijual, Anda WAJIB mengambil salah satu:**
  (a) lisensi komersial OpenSees, (b) ganti ke mesin lain, atau
  (c) batasi produk pada penggunaan non-komersial.
- Dua jalur instalasi (`.[solver]` vs `.`) menambah kompleksitas dokumentasi.
- **Sangkalan**: dokumen ini bukan nasihat hukum. Baca teks lisensi asli
  (lihat `docs/LICENSES.md` untuk kutipan dan tautan).
