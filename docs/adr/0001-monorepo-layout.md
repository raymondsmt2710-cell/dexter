# ADR-0001: Tata letak monorepo

- **Status**: Accepted
- **Tanggal**: 2026-01-01

## Konteks

Visi akhir mencakup backend Python (simulasi, API, ML) dan frontend React
(editor 3D, viewer). Keduanya harus hidup dalam satu repo agar perubahan
kontrak API dan model data bisa dilakukan dalam satu commit.

Kendala: pengguna mengembangkan di Windows dengan Python 3.12, tanpa Docker,
RAM 7,8 GB. Struktur harus tetap bisa dijalankan tanpa menyentuh frontend,
karena fase 1-4 murni Python.

## Keputusan

Monorepo dengan pemisahan tegas antara kode Python dan (nanti) frontend:

```
dexter/
├── src/structcollapse/      # paket Python (installable)
│   ├── core/                # geometri, material, satuan (tanpa solver)
│   ├── model/               # model bangunan & generator grid
│   ├── loads/               # beban: gravitasi, gempa, angin (nanti)
│   ├── engine/              # jembatan solver (OpenSees + abstraksi)
│   ├── analysis/            # pasca-proses hasil
│   ├── output/              # laporan, ekspor
│   ├── tools/               # utilitas: audit lisensi, doctor
│   ├── config.py            # konfigurasi terpusat
│   └── cli/                 # antarmuka baris perintah
├── tests/                   # pytest, mirror struktur src
├── config/                  # default.yaml (konfigurasi operasional)
├── docs/                    # arsitektur, ADR, batasan, lisensi
├── examples/                # model contoh yang bisa dijalankan
├── web/                     # (Fase 6) React + Three.js
├── services/                # (Fase 5) worker antrian
└── scripts/                 # skrip operasional
```

Aturan ketergantungan (dijaga untuk mencegah spaghetti code):

```
core  <-  model  <-  loads  <-  engine  <-  analysis  <-  output  <-  cli
                      ^                                      ^
                      |                                      |
                 (tidak ada impor balik)         (import satu arah)
```

**`core`, `model`, `loads`, `analysis` tidak boleh mengimpor `engine`.**
Ini memungkinkan seluruh logika non-solver diuji tanpa OpenSees terpasang,
dan memungkinkan penggantian mesin simulasi (lihat ADR-0002).

## Alternatif yang ditolak

| Alternatif | Alasan ditolak |
|-----------|----------------|
| Dua repo terpisah (backend + frontend) | Kontrak API berubah cepat di fase 5-6; dua repo menyulitkan sinkronisasi versi |
| Satu file script besar | Tidak bisa diuji, tidak bisa diskalakan ke 16 fase |
| Kode di root tanpa `src/` | Sulit membedakan kode paket dan skrip; import test rawan salah |
| Lapisan `domain/application/infrastructure` (DDD penuh) | Terlalu berat untuk proyek satu orang; menambah boilerplate tanpa manfaat jelas |

## Konsekuensi

**Positif**
- Tes bagian non-solver jalan tanpa OpenSees (penting untuk CI).
- Struktur folder mencerminkan alur data, mudah dijelaskan.
- Satu commit bisa mengubah backend + frontend bersamaan.

**Negatif / harus dijaga**
- Aturan ketergantungan tidak ditegakkan otomatis oleh Python. Alternatifnya
  menambah `import-linter` (belum dilakukan). Saat ini dijaga lewat review
  dan disiplin diri — risiko nyata untuk proyek panjang.
- `src/` layout mengharuskan `pip install -e .` sebelum import berfungsi.
  Sudah dijelaskan di README.
