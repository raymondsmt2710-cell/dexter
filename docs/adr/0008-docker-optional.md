# ADR-0008: Docker opsional, pengembangan native Windows

- **Status**: Accepted
- **Tanggal**: 2026-01-01

## Konteks

Arsitektur target menyebut Docker + docker-compose. Kenyataannya, pada mesin
pengembangan ini (`structcollapse-doctor`):

```
[Dilewati] Docker — tidak terpasang
Sistem    : Windows 11
```

Docker Desktop di Windows 11 membutuhkan WSL2 (atau Hyper-V), RAM tambahan
(rekomendasi 8 GB untuk Docker saja, sementara mesin punya total 7,8 GB), dan
lisensi Docker Desktop yang berbayar untuk organisasi besar.

Menjalankan seluruh stack dalam Docker di mesin ini akan memperebutkan RAM
dengan simulasi, dan OpenSees di Linux (image `python:3.12-slim`) belum tentu
mudah dipasang: OpenSeesPy menyediakan wheel untuk Linux, tetapi kompilasi
dari sumber membutuhkan toolchain Fortran/C++.

## Keputusan

1. **Jalur kerja utama = native Windows** dengan virtual environment.
   Semua perintah di README diuji di jalur ini.
2. **Docker disediakan sebagai konfigurasi opsional** (`Dockerfile`,
   `docker-compose.yml`) untuk:
   - deploy produksi nanti,
   - kolaborator di Linux/macOS,
   - reproduksibilitas lingkungan,
   - CI (GitHub Actions memakai runner Ubuntu).
3. **Docker TIDAK wajib untuk menjalankan atau menguji proyek.** `pytest`
   bekerja tanpa Docker.
4. Berkas Docker **ditandai jelas sebagai belum diuji di mesin ini**
   (lihat komentar di dalam file). Mengklaim "sudah jalan" tanpa mengujinya
   adalah pelanggaran aturan #4.

## Alternatif yang ditolak

| Alternatif | Alasan ditolak |
|-----------|----------------|
| Wajib Docker untuk semua orang | RAM 7,8 GB; memperebutkan memori dengan simulasi; belum terpasang |
| Tanpa Docker sama sekali | Kehilangan reproduksibilitas & jalur deploy |
| Dev container / Codespaces sejak awal | Bergantung internet & kuota; tidak cocok offline |
| Mengklaim Docker sudah teruji | Tidak jujur — belum dijalankan di mesin ini |

## Konsekuensi

**Positif**
- Pengembangan tidak terhambat instalasi Docker.
- Semua RAM tersedia untuk simulasi.
- Jalur deploy tetap disiapkan.

**Negatif / harus dijaga**
- **Lingkungan tidak terisolasi**: "jalan di laptop saya" tetap mungkin.
  Mitigasi: `structcollapse-doctor` mendeteksi penyimpangan lingkungan,
  dan versi dependensi dideklarasikan dengan batas bawah.
- **`Dockerfile` belum diuji.** Sebelum dipakai untuk deploy, WAJIB
  dijalankan `docker build` + `docker run` lalu `pytest` di dalamnya, dan
  hasilnya dicatat.
- Bila nanti memakai PostgreSQL + Redis (Fase 5), pengguna Windows harus
  memasangnya native atau akhirnya memasang Docker. Keputusan itu ditunda
  sampai Fase 5.
- Perbedaan path (Windows `\` vs Linux `/`) harus diuji; kode memakai
  `pathlib.Path`, bukan string path, untuk mengurangi risiko.
