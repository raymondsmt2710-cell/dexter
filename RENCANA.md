# RENCANA — Pengembangan Aplikasi "Dexter"

> **Status dokumen**: DRAF FASE 0 — menunggu keputusan pemilik proyek.
>
> **DISCLAIMER**: Dexter adalah alat bantu analisis awal. Tidak menggantikan
> perhitungan dan pengesahan insinyur sipil bersertifikat.

---

## 0. Ringkasan singkat

Repositori ini **tidak kosong**. Isinya adalah **StructCollapse AI** — mesin
analisis struktural (2D/3D elastis, pushover nonlinear, keruntuhan progresif)
yang sudah tervalidasi, beserta API FastAPI dan viewer 3D React/Three.js.

Permintaan baru ("Dexter") adalah **aplikasi panduan belajar & perencanaan
struktur** untuk pemilik rumah, mahasiswa, kontraktor, mandor, dan konsultan
kecil. Kebutuhannya berbeda: bukan sekadar analisis, tetapi **alur panduan →
estimasi material → estimasi biaya → laporan**.

Dokumen ini memetakan: kondisi kode saat ini, apa yang sudah bisa dipakai
ulang, apa yang perlu dibuat baru, model data, teknologi, risiko, dan
**keputusan yang harus diambil pemilik proyek** sebelum mulai menulis kode.

---

## 1. Kondisi kode saat ini (fakta, bukan klaim)

### 1.1 Yang sudah ada dan sudah diuji

| Bagian | Lokasi | Status |
|---|---|---|
| Mesin fisika 2D (gravitasi, gempa, pushover) | `src/structcollapse/engine/`, `analysis/` | Ada, tervalidasi (Fase 1–3) |
| Analisis kolom hilang & keruntuhan progresif | `src/structcollapse/analysis/progressive_collapse.py` | Ada (Fase 2) |
| Rangka 3D elastis (6 DOF/node) | `src/structcollapse/engine/frame3d_solver.py` | Ada, tervalidasi (Fase 4A) |
| API FastAPI: `/api/health`, `/api/demo`, `/api/analyze` | `src/structcollapse/api/` | Ada (Fase 5A) |
| Frontend React + Three.js (viewer 3D) | `web/` | Ada, satu halaman (Fase 6A) |
| CLI validasi & laporan | `src/structcollapse/cli/`, `validation/` | Ada |
| CI 5 lapis (tes, solver, lint, frontend, lisensi) | `.github/workflows/ci.yml` | Ada |
| ADR 0001–0013 | `docs/adr/` | Ada |

### 1.2 Hasil verifikasi baseline (dijalankan 2026-12-03)

| Pemeriksaan | Hasil |
|---|---|
| `pytest -q` | **Lulus semua** (387 tes) |
| `mypy` | Lulus (55 file) |
| `ruff check .` | **1 temuan** — `examples/phase1_example.py`, `__all__` tidak terurut (`RUF022`) |
| OpenSeesPy | Terpasang, versi 3.8.0 |
| Venv | **Perlu diperbaiki** — `.pth` editable menunjuk ke worktree lama; sudah diarahkan ulang ke `D:\dexter` |

> **Catatan kejujuran**: pada pemeriksaan pertama, `tests/test_api_service.py::test_disclaimer_memuat_kalimat_wajib`
> gagal. Penyebabnya **bukan bug kode**, melainkan `.venv` mengimpor paket dari
> worktree lain. Setelah `pip install -e . --no-deps`, tes lulus. Temuan ruff
> di `examples/` belum diperbaiki — kandidat perbaikan kecil di Fase 1.

### 1.3 Batasan penting yang harus diingat

- Fisika saat ini **elastis linier 3D**. Nonlinearitas material, P-Delta, dan
  beban terbagi belum ada.
- GUI saat ini **satu halaman** (viewer + panel kontrol). Tidak ada navigasi,
  database, akun, atau penyimpanan.
- Model hanya **grid segi empat** (jumlah bentang X/Z, lantai, bentang, tinggi).
  Tidak ada input bebas per elemen.
- **Belum ada** kalkulator volume/ material, RAB, PDF/Excel, atau konten panduan.

### 1.4 Kontradiksi yang harus diselesaikan dulu

Ada ketidaksepakatan nama dan tujuan:

| Sumber | Nama | Tujuan |
|---|---|---|
| Kode & dokumen ada | **StructCollapse AI** | Digital stress-test, analisis keruntuhan |
| Permintaan baru | **Dexter** | Panduan belajar & perencanaan struktur, estimasi |

Lihat **Keputusan #1** di Bagian 6.

---

## 2. Daftar halaman (usulan)

Semua halaman **responsif** (ponsel + desktop) dan memakai bahasa Indonesia
sebagai default.

### Fase 1 — Fondasi (wajib)

| # | Rute | Nama | Isi | Status |
|---|---|---|---|---|
| 1 | `/` | Beranda | Penjelasan produk, disclaimer, kartu menu, mulai proyek | Baru |
| 2 | `/panduan` | Panduan Struktur | Pondasi, sloof, kolom, balok, pelat, rangka atap — teks + rumus + asumsi | Baru |
| 3 | `/panduan/:komponen` | Detail Komponen | Satu komponen: fungsi, rumus, asumsi, satuan, kesalahan umum | Baru |
| 4 | `/proyek` | Data Proyek | Form: fungsi bangunan, lokasi (provinsi/kabupaten), luas, jumlah lantai, struktur | Baru |
| 5 | `/proyek/:id` | Ringkasan Proyek | Komponen yang perlu diperhatikan + tautan ke estimasi | Baru |
| 6 | `/estimasi` | Estimasi | Estimasi material & biaya, asumsi, harga satuan (bisa diubah) | Baru |
| 7 | `/standar` | Standar | Daftar SNI 1727/1726/2847/1729, edisi, catatan "perlu dikonfirmasi" | Baru |
| 8 | `/konsultasi` | Konsultasi | Panduan kapan perlu insinyur, daftar hal yang harus dicek, kontak | Baru |
| 9 | `/analisis` | Analisis 3D (warisan) | Viewer 3D yang sudah ada, dipindah ke rute ini | Ada → dipindah |
| 10 | `/tentang` | Tentang & Disclaimer | Batasan, lisensi, sumber | Baru |

### Fase 2 — Prioritas tinggi

| Rute | Nama | Isi |
|---|---|---|
| `/masuk`, `/daftar` | Akun | Login/daftar, penyimpanan proyek per pengguna |
| `/kalkulator` | Kalkulator Material | Volume beton, besi, bata, semen, pasir — dengan rumus & satuan tampil |
| `/rab` | RAB otomatis | Rencana anggaran biaya per daerah, harga satuan bisa diubah |
| `/laporan` | Laporan | Unduh PDF dan Excel |
| `/panduan/:komponen` | Panduan bergambar | Tambah diagram tiap komponen |

### Fase 3 — Prioritas sedang

`/jadwal` (jadwal & progres), `/mutu` (daftar periksa lapangan),
`/foto` (unggah foto & gambar kerja), `/banding` (perbandingan material),
`/gempa` (risiko gempa per lokasi, sumber resmi),
`/direktori` (kontraktor, insinyur, toko bahan), `/forum` (tanya jawab + moderasi).

### Fase 4 — Pengembangan lanjutan

`/visual-3d` (rangka 3D), `/asisten` (AI tanpa keputusan desain),
`/perawatan` (pengingat perawatan), `/kolaborasi`, mode luring, ID/EN.

---

## 3. Model data (usulan awal)

Semua angka **"perkiraan awal"**; tidak menyimpan hasil dihitung ulang bila
input berubah (hitung ulang saat diminta).

```
User            (Fase 2)  id, email, nama, peran, password_hash, dibuat_pada
Project         id, user_id?, nama, fungsi, provinsi, kabupaten, kota_kode,
                luas_m2, jumlah_lantai, tinggi_lantai_m, sistem_struktur,
                jenis_tanah?, catatan, dibuat_pada, diubah_pada
StructureChoice proyek_id, komponen (enum: pondasi|sloof|kolom|balok|pelat|atap),
                pilihan, catatan
Material        id, nama, kategori (beton|besi|bata|semen|pasir|kerikil|lainnya),
                satuan, densitas?, catatan
PriceItem       id, material_id, wilayah_kode, harga, satuan, sumber,
                tanggal_berlaku, diperbarui_oleh?
Estimate        proyek_id, metode, asumsi_json, dibuat_pada
EstimateLine    estimasi_id, komponen, material_id, volume, satuan,
                harga_satuan, subtotal, rumus
StandardRef     kode (SNI 1727 dst), judul, edisi, status_verifikasi,
                sumber_url, catatan
GuideArticle    slug, judul, komponen, isi_md, rumus_json, asumsi_json,
                gambar_url?, diperbarui_pada
ConsentNote     proyek_id, teks_disclaimer, versi, disetujui_pada
```

**Aturan data yang dipegang:**

- Setiap baris `EstimateLine` menyimpan **rumus dan asumsi** yang dipakainya,
  bukan hanya hasil.
- Setiap `PriceItem` wajib punya `wilayah`, `sumber`, dan `tanggal` — tidak ada
  harga tanpa jejak asal.
- `StandardRef` menyimpan `status_verifikasi`. Aplikasi **tidak boleh**
  menampilkan angka standar tanpa penanda edisi yang sudah dikonfirmasi.

---

## 4. Teknologi (usulan)

### 4.1 Yang sudah dipakai — dipertahankan

| Lapisan | Saat ini | Usulan |
|---|---|---|
| Bahasa | Python 3.10–3.12 | Tetap |
| Validasi | Pydantic v2 | Tetap (validasi input form) |
| API | FastAPI + Uvicorn | Tetap, perluas rute |
| Frontend | Vite + React 19 + TypeScript | Tetap, tambah routing |
| Viewer 3D | Three.js langsung | Tetap |
| Tes | pytest, vitest | Tetap |
| Lint/tipe | ruff, mypy (strict) | Tetap |
| CI | GitHub Actions 5 lapis | Tetap, tambah job |

### 4.2 Yang perlu ditambah (belum dipasang — minta persetujuan)

| Kebutuhan | Usulan | Alasan | Ukuran |
|---|---|---|---|
| Routing halaman | `react-router-dom` | 10+ halaman butuh rute nyata, bukan state | Kecil |
| Database | **SQLite + SQLAlchemy 2** | Cukup untuk eksperimen & sekali-deploy; jalur ke PostgreSQL tersedia | Sedang |
| Migrasi | Alembic | Perubahan skema terlacak | Kecil |
| Ekspor PDF | **ReportLab** *atau* WeasyPrint | Butuh keputusan (Keputusan #3) | Sedang |
| Ekspor Excel | `openpyxl` | Standar de-facto | Kecil |
| Auth | `passlib[bcrypt]` + sesi bertanda tangan | Wajib untuk Fase 2 (Keputusan #4) | Kecil |
| Gambar panduan | SVG statis di repo | Ringan, bisa di-cache, tanpa dependensi | Kecil |
| Data gempa | Impor CSV peta bahaya resmi | Jangan mengarang angka (Keputusan #5) | Sedang |

> **Aturan**: tidak ada dependensi besar yang dipasang tanpa persetujuan.
> Daftar di atas adalah usulan, bukan keputusan.

### 4.3 Struktur folder yang diusulkan

```
src/structcollapse/
  api/            (ada) — perluas dengan rute proyek, estimasi, akun
  guide/          (baru) — konten panduan struktur + rumus
  material/       (baru) — kalkulator volume/material + sumber harga
  estimate/       (baru) — mesin estimasi biaya (RAB)
  standards/      (baru) — referensi SNI + status verifikasi
  storage/        (baru) — model ORM, repository
  pdf/            (baru) — pembuat laporan PDF/Excel
  assessment/     (baru) — "komponen yang perlu diperhatikan" dari input proyek
  assessment/...
web/src/
  pages/          (baru) — satu file per halaman
  components/     (ada) — tambah komponen form & kartu
  lib/            (baru) — satuan, format angka, i18n ID/EN
```

**Aturan ketergantungan tetap**: `guide`, `material`, `estimate`,
`standards`, `assessment` adalah domain murni — **tidak** boleh mengimpor
`api` atau `engine`. Semua dapat diuji tanpa OpenSees dan tanpa basis data.

---

## 5. Risiko

| # | Risiko | Dampak | Mitigasi |
|---|---|---|---|
| R1 | **Angka SNI salah/kadaluarsa** — edisi berubah, tabel berbeda | Tinggi — keselamatan | Semua angka standar diberi `status_verifikasi`; UI menampilkan "perlu dikonfirmasi"; tidak ada angka SNI ditulis tanpa sumber |
| R2 | Pengguna mengira ini desain final | **Sangat tinggi** | Semua hasil berlabel "perkiraan awal"; disclaimer di UI, laporan, dan API; halaman Konsultasi menegaskan batas |
| R3 | Harga satuan tidak akurat / basi | Sedang | Setiap harga wajib punya wilayah, sumber, tanggal; tampilkan tanggal; pengguna bisa ubah |
| R4 | Repo berisi dua produk (StructCollapse + Dexter) yang bercampur | Sedang | Keputusan #1 menentukan: satu aplikasi dua modul, atau dua produk terpisah |
| R5 | Beban tes bertambah besar (387 tes + frontend) | Rendah–Sedang | Jaga lapis tes "tanpa solver" tetap cepat (wajib hijau); tes domain murni |
| R6 | Unggahan file (Fase 3) disalahgunakan | Sedang | Batas ukuran, validasi MIME/isi, nama acak, direktori di luar web root |
| R7 | Auth ditunda terlalu lama sampai sulit ditambahkan | Sedang | Siapkan skema `User`/`user_id` sejak Fase 2 awal, meski UI menyusul |
| R8 | Lingkungan pengembangan telah rusak (`.venv` menunjuk worktree lama) | Rendah | Sudah diperbaiki; catat di README bahwa `pip install -e .` wajib setelah clone |
| R9 | OpenSeesPy lisensi membatasi komersial | Sedang | Fase 1 (panduan/estimasi) **tidak** membutuhkan OpenSees; jaga pemisahan |
| R10 | Cakupan 5 fase terlalu besar untuk waktu yang ada | Tinggi | Fase berurutan dengan gerbang persetujuan; setiap fase berdiri sendiri dan bisa dihentikan |

---

## 6. Keputusan yang perlu pemilik proyek ambil

> **Blocker**: jawaban #1 dan #2 menentukan hampir semua pekerjaan berikutnya.

### Keputusan #1 — Nama dan posisi produk (BLOCKER)

Repo berisi **StructCollapse AI**. Permintaan menyebut **Dexter**.

- **A. Satu aplikasi, dua modul** — "Dexter" jadi wajah produk (panduan,
  estimasi, biaya), analisis 3D menjadi modul "Analisis Lanjutan" di dalamnya.
  *(Rekomendasi saya: paling sesuai alur utama yang diminta.)*
- **B. Dua produk terpisah** — Dexter aplikasi baru di repo/folder sendiri;
  StructCollapse AI dibiarkan apa adanya.
- **C. Ganti nama penuh** — seluruh proyek berganti nama jadi Dexter.

### Keputusan #2 — Cakupan data untuk estimasi material (BLOCKER)

Agar tidak mengarang angka, perlu tahu **metode estimasi** yang dipakai.

- **A. Berbasis koefisien mengikuti luas (paling sederhana)** — mis.
  volume beton per m² lantai sebagai **parameter yang bisa diubah**, bukan
  klaim SNI. *(Rekomendasi: transparan, mudah diuji, mudah dikoreksi.)*
- **B. Berbasis daftar komponen yang dipilih pengguna** — pengguna pilih
  komponen (pondasi, sloof, kolom, dst.), angka per komponen tersedia.
- **C. Berbasis hitungan dari input geometri** — hitung dari dimensi yang
  diisi pengguna (lebih akurat, lebih banyak input).

### Keputusan #3 — Format laporan (Fase 2)

- **A. PDF via ReportLab** — ringan, tanpa dependensi sistem.
- **B. PDF via WeasyPrint** — HTML/CSS jadi PDF, lebih rapi, butuh GTK di Windows.
- **C. Keduanya** — nilai dulu, haluskan kemudian.

### Keputusan #4 — Akun pengguna (Fase 2)

- **A. Email + kata sandi** (hash bcrypt), sesi via cookie bertanda tangan.
- **B. Tanpa akun dulu** — proyek disimpan di browser (localStorage), akun menyusul.
- **C. Login pihak ketiga** (Google) — butuh pendaftaran aplikasi & kunci.

### Keputusan #5 — Sumber data gempa (Fase 3)

- **A. Impor CSV peta bahaya resmi** yang disediakan Anda (saya butuh filenya
  atau URL-nya).
- **B. Tampilkan saja tautan ke sumber resmi**, tanpa data numerik.
- **C. Isi manual oleh pengguna** dengan sumber yang dicatat.

### Keputusan #6 — Bahasa (Fase 4)

- **A. Indonesia dulu, Inggris belakangan.**
- **B. Dua bahasa sejak Fase 1** (lebih banyak kerja di tiap halaman).

### Keputusan #7 — Perbaikan kecil yang ditemukan

- Temuan ruff di `examples/phase1_example.py` (`RUF022`): boleh saya perbaiki
  sekalian di Fase 1? (perubahan 1 baris, bukan logika baru)

---

## 7. Rencana kerja per fase (ringkas)

### Fase 0 — Perencanaan (sedang dikerjakan)
- [x] Periksa repositori
- [x] Jalankan tes baseline
- [x] Tulis `RENCANA.md`
- [ ] **Menunggu persetujuan & jawaban keputusan #1–#7**

### Fase 1 — Fondasi
- Halaman Beranda, Panduan Struktur (6 komponen), Data Proyek, Estimasi,
  Standar, Konsultasi
- Tampilan responsif, validasi input, database (SQLite), penanganan error
- Tes: domain murni (rumus, validasi), API (rute baru), frontend (komponen)
- **Selesai bila**: semua halaman bisa dibuka, form tervalidasi, estimasi
  menampilkan rumus+asumsi+satuan, tes lulus, alur utama jalan di ponsel & desktop

### Fase 2 — Prioritas tinggi
- Akun + simpan proyek, kalkulator volume beton/besi/bata/semen/pasir,
  RAB per daerah, ekspor PDF + Excel, panduan bergambar
- **Selesai bila**: pengguna daftar → buat proyek → isi → lihat RAB → unduh
  PDF & Excel; semua tes lulus; tes kalkulator mencocokkan hitungan manual

### Fase 3 — Prioritas sedang
- Jadwal & progres, daftar periksa mutu, unggah foto/gambar, perbandingan
  material, risiko gempa per lokasi, direktori, forum + moderasi
- **Selesai bila**: tiap fitur punya tes dan bisa dipakai pada ponsel

### Fase 4 — Pengembangan lanjutan
- Visualisasi 3D rangka, asisten AI (tanpa keputusan desain), pengingat
  perawatan, kolaborasi, mode luring, dwibahasa ID/EN

### Fase 5 — Rilis
- Tes kalkulator vs contoh hitungan manual, tes alur utama, cek keamanan
  akun & unggahan, lengkapi README + panduan deployment
- **Selesai bila**: instalasi dari nol berhasil, semua tes lolos, alur utama
  jalan di ponsel & desktop, dokumentasi sesuai kode

---

## 8. Aturan kerja yang akan saya pegang

1. **Satu perubahan logis per commit**, di **branch terpisah** (mis.
   `phase1-foundation`).
2. **Di akhir tiap fase**: jalankan tes → laporkan hasil → **tunggu persetujuan**.
3. **Tidak menulis kunci API / kata sandi di kode** — hanya lewat `.env`
   (`.env` sudah ada di `.gitignore`).
4. **Tidak menghapus fitur atau menambah dependensi besar tanpa bertanya**.
5. **Tidak menyatakan sesuatu berfungsi sebelum benar-benar dijalankan** —
   termasuk tidak menyebut "lulus" tanpa melihat keluaran tes.
6. **Teknik sipil**: rujukan SNI 1727 (beban), 1726 (gempa), 2847 (beton),
   1729 (baja). Edisi diverifikasi dulu; bila belum, ditandai
   `PERLU VERIFIKASI`. Setiap perhitungan menampilkan **rumus, asumsi, satuan**.
7. Semua hasil berlabel **"perkiraan awal"**.

---

## 9. Catatan sumber standar (perlu dikonfirmasi)

Pada pemeriksaan Fase 0, **akses internet ke sumber resmi tidak tersedia** dari
lingkungan ini. Karena itu edisi standar **tidak** diklaim. Yang saya catat:

| Kode | Judul (umum) | Edisi | Status |
|---|---|---|---|
| SNI 1727 | Beban desain minimum | **perlu dikonfirmasi** | Belum terverifikasi daring |
| SNI 1726 | Ketahanan gempa struktur bangunan gedung | **perlu dikonfirmasi** | Belum terverifikasi daring |
| SNI 2847 | Persyaratan beton struktural | **perlu dikonfirmasi** | Belum terverifikasi daring |
| SNI 1729 | Spesifikasi struktur baja | **perlu dikonfirmasi** | Belum terverifikasi daring |

**Aplikasi akan** menyimpan `StandardRef.status_verifikasi` dan **tidak**
menampilkan angka apa pun dari standar tanpa edisi yang sudah dikonfirmasi.
Sumber resmi yang disarankan untuk rujukan: situs BSN (bsn.go.id) dan
Kementerian PUPR. Bila Anda punya salinan resmi standar yang berlaku,
kirimkan — akan saya pakai sebagai rujukan angka di Fase 1.

---

*Dokumen ini adalah draf Fase 0. Menunggu keputusan §6 sebelum Fase 1 dimulai.*
