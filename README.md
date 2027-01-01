# StructCollapse AI

Platform **digital stress-test** untuk bangunan: menemukan titik lemah dan
mode kegagalan sebuah desain pada fase perancangan, **sebelum dibangun**.

> ## DISCLAIMER
>
> **Alat bantu analisis awal. Tidak menggantikan perhitungan dan pengesahan
> insinyur sipil bersertifikat.**
>
> Hasil simulasi dan prediksi AI dalam proyek ini **tidak boleh** dijadikan
> satu-satunya dasar keputusan desain atau keselamatan bangunan.

## Status

| Fase | Isi | Status |
|------|-----|--------|
| 0 | Setup monorepo, Docker, lint, CI, ADR, audit lisensi | ✅ SELESAI |
| **1** | **Inti simulasi 2D: gravitasi, gempa, pushover, kurva kapasitas** | ✅ **SELESAI** |
| **2** | **Kolom hilang + deteksi keruntuhan progresif** | ✅ **SELESAI** |
| **3** | **Validasi benchmark — GERBANG KERAS** | ✅ **LULUS (analitik + independen)** |
| **4A** | **Rangka 3D elastis (6 DOF/node) + validasi** | ✅ **SELESAI (tervalidasi)** |
| 4B | Material nonlinear (fiber, korosi, kebakaran) | ⏭ berikutnya |
| **5A** | **Backend FastAPI: health/demo/analyze** | ✅ **SELESAI (vertical slice)** |
| 5B | Antrian + database + progres WebSocket | — |
| **6A** | **Frontend viewer 3D + panel hasil** | ✅ **SELESAI (vertical slice)** |
| 6B | Editor penuh + simpan model | — |
| 7 | Pembangkit skenario multi-bahaya (LHS) | — |
| 8 | Analisis probabilistik (fragility, robustness) | — |
| 9 | Cek awal terhadap SNI 1726/1727/2847 | — |
| 10 | Surrogate model + worst-case search | — |
| 11 | Impor IFC/BIM | — |
| 12 | Rekomendasi desain otomatis | — |
| 13 | Laporan PDF Indonesia (LLM + guardrail) | — |
| 14 | Visual keruntuhan lanjutan | — |
| 15 | Produksi (auth, ops) | — |
| **Dexter 1–2** | **Panduan, proyek, akun, kalkulator, RAB, laporan PDF/Excel** | ✅ **SELESAI** |

| **Dexter 3** | **Perluasan tanah & geologi, katalog material, galeri arsitektur, rekomendasi 2-3 opsi** | **SELESAI** |
| **Dexter UI/UX** | **Token visual, navigasi berkelompok, beranda alur 6 langkah, migrasi seluruh halaman** | **SELESAI** |
| **Dexter Studi Kasus** | **Tahap A: studi kasus rumah saya (lokasi, peta/GPS, lahan, hapus data pribadi)** | **SELESAI** |
| **Dexter Ruang Kerja** | **Tahap 1 (UI-only): ruang kerja konstruksi, asisten data nyata, lembar geser ponsel, mode lapangan** | **SELESAI** |
| **Dexter Backlog Lengkap** | **Persistensi Tahap 2, integritas teknik sipil, kanvas, aksesibilitas, keandalan, asisten jujur** | **SELESAI (lihat batasan)** |
| **Dexter Kawasan Multi-Unit** | **Kawasan lingkungan 6 zona, konektivitas adjacency, peta skematis 2D SVG, ekspor/impor kawasan** | **SELESAI (lihat batasan)** |

Rencana waktu lengkap: [`docs/ROADMAP.md`](docs/ROADMAP.md).

Catatan: 5A/6A adalah **vertical slice antarmuka** yang sengaja mendahului 4B.
Fisika nonlinear (4B) tetap fase berikutnya; GUI saat ini hanya memakai solver
3D elastis yang sudah tervalidasi.

## Mulai cepat (Windows / PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[solver,web,dev,dexter]"

# Siapkan/migrasi database Dexter (opsional; aplikasi yang membuat tabel
# otomatis juga menandai baseline Alembic sehingga upgrade tidak bentrok)
alembic upgrade head

# Periksa lingkungan
structcollapse-doctor

# Jalankan tes
python -m pytest

# Audit lisensi dependensi
structcollapse-licenses

# Bangun frontend sekali, lalu jalankan GUI
cd web
npm install
npm run build
cd ..
structcollapse-api
# buka http://127.0.0.1:8000
```

Bila PowerShell menolak aktivasi venv:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

Tanpa aktivasi: ganti `python` dengan `.\.venv\Scripts\python.exe`.

## Perintah harian

| Perintah | Fungsi |
|----------|--------|
| `python -m pytest` | Semua tes |
| `python -m pytest -m solver` | Hanya tes yang butuh OpenSees |
| `ruff check src tests` | Lint |
| `ruff format src tests` | Format otomatis |
| `mypy src` | Type check |
| `structcollapse-doctor` | Periksa lingkungan |
| `structcollapse-licenses` | Audit lisensi → `docs/DEPENDENCY_LICENSES.md` |
| `structcollapse --out results` | Analisis lengkap: gravitasi + gempa + pushover + kolom hilang |
| `structcollapse --out results --dlf 1.5` | Sama, dengan faktor dinamis kolom hilang 1.5 |
| `structcollapse-validate` | Jalankan benchmark validasi 2D → `docs/VALIDATION_REPORT.md` |
| `structcollapse-validate --suite 3d` | Benchmark validasi 3D → `docs/VALIDATION_3D_REPORT.md` |
| `structcollapse-validate --suite all` | Jalankan kedua suite validasi |
| `python examples/phase4a_3d_frame.py` | Contoh rangka 3D elastis (butuh OpenSees) |
| `structcollapse-api` | Jalankan GUI + API di `http://127.0.0.1:8000` |
| `alembic upgrade head` | Terapkan migrasi database Dexter |
| `cd web; npm test` | Tes frontend (Vitest) |
| `cd web; npm run build` | Bangun frontend ke `web/dist` |
| `cd web; npm run dev` | Mode pengembangan frontend (port 5173, proxy `/api`) |

## Keluaran analisis (Fase 1 & 2)

```
results/
├── ringkasan.txt              ringkasan gravitasi + gempa
├── drift_gravitasi.csv        simpangan antar lantai
├── drift_gempa.csv
├── gaya_dalam_gravitasi.csv   gaya aksial + momen ujung
├── gaya_dalam_gempa.csv
├── kurva_kapasitas.csv        kurva pushover (d, V, drift, sendi plastis)
├── laporan_pushover.txt       laporan pushover + interpretasi + disclaimer
├── laporan_keruntuhan.txt     laporan skenario kolom hilang
├── keruntuhan_ringkasan.csv   status per skenario (stabil/lokal/runtuh)
├── keruntuhan_iterasi.csv     riwayat iterasi kegagalan
└── keruntuhan_demand.csv      DCR setiap elemen per iterasi
```

## Analisis kolom hilang (Fase 2)

Prosedur: hapus satu kolom lantai dasar, kalikan beban gravitasi dengan
**faktor dinamis (DLF)**, analisis ulang, hitung **DCR = M/Mp**, lalu hapus
elemen yang gagal dan ulangi. Ini menangkap **propagasi** kegagalan.

```powershell
structcollapse --out results              # DLF default 2.0
structcollapse --out results --dlf 1.0    # analisis statik murni (lebih optimistis)
```

Status yang mungkin:

| Status | Arti |
|--------|------|
| `stabil` | Tidak ada elemen tambahan yang gagal |
| `kegagalan_lokal` | Ada elemen gagal, tetapi berhenti |
| `runtuh_progresif` | Kegagalan meluas, tidak konvergen, atau deformasi tidak fisik |

**Penting:** ini analisis **statik dengan DLF**, bukan analisis dinamis.
DCR hanya lentur. Baca [`docs/PHASE2_LIMITATIONS.md`](docs/PHASE2_LIMITATIONS.md)
sebelum memakai hasil. Nilai DLF 2.0 dan ambang 20% **PERLU VERIFIKASI**
terhadap GSA/UFC dan standar proyek Anda.

## Validasi (Fase 3)

Fase 3 menjawab pertanyaan: **apakah program menghitung kasus yang
jawabannya sudah diketahui dengan benar?**

```powershell
python -m structcollapse.validation
structcollapse-validate --out docs/VALIDATION_REPORT.md
```

Isi validasi:

| Kasus | Pembanding | Selisih |
|-------|-----------|--------:|
| Kantilever lateral | rumus 3EI/L³, PL²/2EI, PL | 0.00% |
| Kantilever aksial | rumus PL/EA | 0.00% |
| Balok sederhana | rumus PL³/48EI, PL/4 | 0.00% |
| Portal 1 bentang | solver referensi NumPy independen | 0.00% |
| Pushover kantilever | teori kekakuan awal & leleh | 1.45% |

**Yang sudah dibuktikan:** implementasi elemen, assembling, tumpuan, beban,
dan konvensi tanda benar untuk kasus elastis.

**Yang BELUM:** eksperimen laboratorium, software komersial, kurva
pasca-leleh, dan benchmark keruntuhan progresif. Baca
[`docs/VALIDATION.md`](docs/VALIDATION.md) dan
[`docs/VALIDATION_REPORT.md`](docs/VALIDATION_REPORT.md).

## Validasi 3D (Fase 4A)

Fase 4A menambahkan rangka 3D **elastis linier** dengan enam DOF per node
(`UX, UY, UZ, RX, RY, RZ`). Modul 3D terpisah agar jalur 2D yang sudah
divalidasi tidak berubah (lihat [ADR-0012](docs/adr/0012-3d-elastic-model.md)).

```powershell
python -m structcollapse.validation --suite 3d
```

| Kasus 3D | Pembanding | Toleransi |
|----------|-----------|-----------|
| Kantilever aksial | `PL/EA` | 1e-6 relatif |
| Kantilever lentur X–Y | `PL³/3EIz`, `PL²/2EIz` | 1e-6 relatif |
| Kantilever lentur X–Z | `PL³/3EIy`, `PL²/2EIy` | 1e-6 relatif |
| Kantilever torsi | `TL/GJ` | 1e-6 relatif |
| Portal 3D | solver referensi NumPy independen | 1e-6 relatif |
| Ekuivalensi 2D–3D | solver referensi 2D Fase 3 | 1e-6 relatif |

**Yang BELUM di Fase 4A:** fiber section, nonlinearitas, P-Delta, diafragma
pelat, beban terbagi, kolom hilang 3D, serta perbandingan eksperimen/software
komersial. Baca [`docs/PHASE4A_LIMITATIONS.md`](docs/PHASE4A_LIMITATIONS.md)
dan [`docs/VALIDATION_3D_REPORT.md`](docs/VALIDATION_3D_REPORT.md).

## GUI vertical slice (Fase 5A/6A)

GUI pertama menjalankan satu perjalanan ujung-ke-ujung: model contoh →
analisis elastis 3D → viewer deformasi → ringkasan perpindahan/reaksi.

```powershell
pip install -e ".[solver,web,dev,dexter]"
cd web
npm install
npm run build
cd ..
structcollapse-api
# buka http://127.0.0.1:8000
```

Endpoint:

| Endpoint | Fungsi |
|----------|--------|
| `GET /api/health` | Status API + ketersediaan OpenSeesPy |
| `GET /api/demo` | Request contoh 2×1 bentang, 2 lantai |
| `POST /api/analyze` | Analisis elastis linier 3D + JSON hasil |

Catatan penting:

- FastAPI menyajikan `web/dist` bila ada. Tanpa build frontend, endpoint
  `/api/*` tetap berjalan tetapi UI belum tersedia.
- Tanpa OpenSeesPy, `/api/analyze` mengembalikan **503** dengan pesan
  instalasi; API tetap start.
- Viewer menampilkan bentuk terdeformasi dengan faktor skala otomatis.
  Faktor itu alat bantu visual, bukan deformasi sebenarnya.
- Ini **bukan** analisis nonlinear, P-Delta, diafragma pelat, kolom hilang 3D,
  atau prediksi AI. Baca
  [`docs/PHASE5_6_LIMITATIONS.md`](docs/PHASE5_6_LIMITATIONS.md).

## Dexter — panduan, kalkulator, RAB & laporan (Fase 1–2)

Dexter adalah wajah produk untuk belajar dan merencanakan struktur bangunan:
panduan 6 komponen bergambar, data proyek per akun, estimasi material,
kalkulator material, RAB per daerah, laporan PDF/Excel, standar SNI, dan
konsultasi. Modul analisis 3D tetap ada di rute `/analisis`.

```powershell
pip install -e ".[solver,web,dev,dexter]"
# opsional: set kunci sesi tetap di shell (lihat .env.example untuk daftar variabel)
# $env:DEXTER_SECRET_KEY = "string-acak-panjang"
alembic upgrade head
cd web; npm install; npm run build; cd ..
structcollapse-api
# buka http://127.0.0.1:8000
```

Variabel lingkungan Dexter (contoh di `.env.example`; file `.env` tidak dimuat
otomatis, ekspor variabelnya di shell atau process manager Anda):

| Variabel | Fungsi |
|----------|--------|
| `DEXTER_SECRET_KEY` | Kunci penanda tangan cookie sesi. Bila kosong dipakai kunci acak per proses (sesi hilang saat restart; hanya untuk pengembangan). |
| `DEXTER_DATABASE_URL` | URL database SQLAlchemy untuk aplikasi Dexter dan Alembic; default `sqlite:///./data/dexter.db`. |
| `DEXTER_COOKIE_SECURE` | Isi `1`/`true` untuk menandai cookie sesi `Secure` (wajib saat produksi memakai HTTPS). Default mati agar pengembangan `http://127.0.0.1` tetap jalan. |

Rute UI:

| Rute | Halaman |
|------|---------|
| `/` | Beranda |
| `/panduan` | Daftar panduan struktur (6 komponen) |
| `/panduan/:slug` | Detail komponen (fungsi, rumus, asumsi, satuan, diagram skematis) |
| `/masuk`, `/daftar` | Masuk / daftar akun |
| `/proyek` | Form data proyek + daftar "Proyek saya" saat masuk |
| `/proyek/:id` | Ringkasan proyek + komponen yang perlu diperhatikan + tautan RAB/laporan |
| `/kalkulator` | Kalkulator volume beton, berat besi, bata, semen & pasir |
| `/estimasi` | Estimasi material (perkiraan awal) |
| `/rab` | RAB per daerah dengan harga satuan berjejak |
| `/laporan` | Unduh laporan proyek PDF & Excel |
| `/standar` | Daftar SNI + status verifikasi |
| `/konsultasi` | Kapan perlu insinyur, hal yang wajib dicek |
| `/tanah` | Peta skematis, data tanah/bahaya, dan skrining pondasi awal |
| `/material` | Katalog perbandingan 7 material dengan sumber tiap atribut |
| `/gaya` | Galeri 9 gaya arsitektur dengan ilustrasi CC0 |
| `/gaya/:slug` | Detail gaya: sejarah, ciri, material, iklim, dekoratif vs struktural |
| `/rekomendasi` | Rekomendasi 2-3 opsi struktur, material, gaya, dan estimasi biaya |
| `/analisis` | Viewer 3D (modul lama) |
| `/tentang` | Batasan, lisensi, sumber |

Endpoint API:

| Endpoint | Fungsi |
|----------|--------|
| `GET /api/standar` | Daftar referensi SNI |
| `GET /api/panduan` | Daftar artikel panduan |
| `GET /api/panduan/{slug}` | Detail artikel panduan (termasuk `gambar_url`) |
| `POST /api/auth/daftar` | Daftar akun (201; 409 bila email sudah terdaftar) |
| `POST /api/auth/masuk` | Masuk akun (401 bila salah) |
| `POST /api/auth/keluar` | Hapus sesi |
| `GET /api/auth/saya` | Pengguna yang sedang masuk atau `null` |
| `POST /api/proyek` | Validasi + simpan proyek (201; tercatat atas nama pengguna bila masuk) |
| `GET /api/proyek` | Daftar proyek milik pengguna yang masuk (401 bila anonim) |
| `GET /api/proyek/{id}` | Ambil proyek (404 bila tidak ada / bukan milik Anda) |
| `POST /api/estimasi` | Estimasi material (perkiraan awal) |
| `POST /api/kalkulator` | Hitung volume/jumlah material dari dimensi pengguna |
| `POST /api/rab` | Susun RAB dari estimasi + harga berjejak wilayah/sumber/tanggal |
| `GET /api/proyek/{id}/laporan.pdf` | Unduh laporan PDF |
| `GET /api/proyek/{id}/laporan.xlsx` | Unduh laporan Excel |
| `GET /api/geologi/sumber` | Registry tautan sumber resmi geologi/bahaya (izin belum terverifikasi) |
| `POST /api/geologi/skrining` | Skrining awal lokasi: kartu bahaya pengguna dan indikasi pondasi |
| `GET /api/material/katalog` | Katalog 7 material dengan sumber tiap atribut |
| `GET /api/arsitektur/gaya` | Galeri 9 gaya arsitektur dan lisensi gambar |
| `GET /api/arsitektur/gaya/{slug}` | Detail satu gaya arsitektur (404 bila tidak dikenal) |
| `POST /api/rekomendasi` | Susun 2-3 opsi rekomendasi awal beserta RAB dasar berjejak |

Catatan penting:

- **Semua hasil adalah perkiraan awal**, bukan desain final atau penawaran
  harga. Estimasi memakai koefisien per m² lantai yang bisa diubah dan
  kalkulator memakai asumsi yang bisa diubah — bukan ketentuan SNI.
- **Harga satuan wajib punya wilayah, sumber, dan tanggal**; harga contoh
  bawaan berwilayah `Contoh` dan bertanggal `2026-12-03`.
- **Edisi SNI belum terverifikasi**; halaman `/standar` menampilkan status
  `perlu_konfirmasi`. Tidak ada angka standar yang ditampilkan sebelum
  edisinya dikonfirmasi.
- Validasi dilakukan di form **dan** di API; request langsung ke API tetap
  ditolak 422.
- Kata sandi di-hash dengan bcrypt; sesi memakai cookie bertanda tangan.
  Hash kata sandi tidak pernah dikirim ke klien.
- Proyek disimpan di SQLite (`data/dexter.db`, sudah di-gitignore).
- Baca [`docs/PHASE1_DEXTER_LIMITATIONS.md`](docs/PHASE1_DEXTER_LIMITATIONS.md)
  dan [`docs/PHASE2_DEXTER_LIMITATIONS.md`](docs/PHASE2_DEXTER_LIMITATIONS.md)
  sebelum memakai hasil — termasuk batasan bahwa harga RAB belum tersimpan dan
  laporan masih memakai harga contoh bawaan.

### Dexter Fase 3 - perluasan tanah, material, dan arsitektur

Fase 3 menambahkan alur lokasi -> data tanah/bahaya -> material -> gaya
arsitektur -> estimasi biaya -> rekomendasi 2-3 opsi. Tidak ada dependensi
atau variabel lingkungan baru.

- Status bahaya diisi pengguna dari tautan sumber resmi; Dexter tidak
  menyalin data bahaya dan tidak menetapkan tingkat bahaya dari koordinat.
- Tanpa data uji tanah, Dexter tidak menentukan jenis atau dimensi pondasi.
- Ambang skrining adalah asumsi Dexter (bukan ketentuan SNI); edisi SNI
  8460/1726 tetap **perlu dikonfirmasi** dan wajib divalidasi ahli.
- Estimasi biaya rekomendasi = RAB dasar x faktor pembanding awal
  (1,00 / 1,05 / 1,20 / 0,95); faktor adalah asumsi, bukan penawaran harga.
  Keyakinan tidak pernah `tinggi` (rendah tanpa data tanah, sedang dengan
  data tanah).
- Baca [`docs/PHASE3_DEXTER_LIMITATIONS.md`](docs/PHASE3_DEXTER_LIMITATIONS.md)
  sebelum memakai fitur Fase 3.

### Dexter Ruang Kerja Konstruksi (Tahap 1, UI-only)

Tampilan Dexter kini bergaya kertas-tinta gambar kerja dengan font IBM Plex
yang di-host sendiri (`web/public/fonts/`). Halaman kerja `/analisis`,
`/studi-kasus/:id`, hasil `/rekomendasi`, dan hasil `/rab` memakai kerangka
ruang kerja: tahap dan lapisan di kiri, kanvas di tengah, asisten di kanan,
serta anggaran dan linimasa di bawah.

- Desktop memakai grid `260px | kanvas | 340px`; tablet menumpuk satu kolom;
  ponsel memakai tab bawah `Tahap | Asisten | Biaya` dengan lembar geser
  (Escape menutup dan mengembalikan fokus ke tombol tab).
- Asisten hanya menampilkan data nyata dari API yang sudah ada (opsi
  rekomendasi, ringkasan analisis, baris RAB, studi kasus) dan keadaan kosong
  yang jujur. Tombol Terapkan/Tolak hanya status tampilan dan **belum
  disimpan ke server**. Temuan dapat menyorot elemen nyata di kanvas: node 3D,
  pratinjau lahan atau peta studi kasus, dan baris tabel RAB, disertai catatan
  teks status (bukan hanya warna).
- Proses analisis menampilkan tiga langkah nyata di atas kanvas (parameter
  model siap, menunggu respons solver beserta `elapsed_ms`, lalu temuan dan
  kanvas diperbarui) tanpa timer atau animasi palsu.
- Linimasa adalah daftar tahap nyata (Lokasi & Lahan, Denah, Analisis,
  Rekomendasi, RAB, 3D), bukan jadwal tanggal. Anggaran berasal dari total RAB
  atau RAB dasar rekomendasi, dengan keadaan "belum dihitung" bila belum ada.
- Mode lapangan di header (`localStorage` `dexter-field-mode`, `aria-pressed`)
  memperbesar tombol menjadi minimal 56 px dan menaikkan kontras.
- Viewer 3D membatasi devicePixelRatio, menghentikan render saat di luar layar
  atau unmount, mendukung tombol panah/+/- pada kanvas, mempertahankan kamera
  saat sorotan/deformasi berubah, dan menyediakan tombol "Tampilan 2D" serta
  fallback 2D otomatis bila WebGL tidak tersedia.
- Tidak ada perubahan backend, API, skema database, atau dependensi npm baru.
  Tahap 2 (asisten/linimasa persisten) memerlukan persetujuan terpisah.

Catatan lengkap dan bukti tangkapan layar:
[`docs/superpowers/notes/2026-12-28-dexter-ruang-kerja-konstruksi-notes.md`](docs/superpowers/notes/2026-12-28-dexter-ruang-kerja-konstruksi-notes.md),
[`docs/superpowers/screenshots/2026-12-28-ruang-kerja/`](docs/superpowers/screenshots/2026-12-28-ruang-kerja/).

### Dexter Backlog Lengkap

Perluasan setelah ruang kerja Tahap 1, tetap berlabel **perkiraan awal** dan
tidak menggantikan pengesahan insinyur sipil:

- **Ruang kerja Tahap 2 tersimpan di server** (wajib masuk): keputusan
  Terapkan/Tolak, checklist linimasa dengan catatan, parameter JSON, riwayat
  revisi yang dapat dipulihkan, tautan berbagi baca-saja yang dapat dicabut,
  ringkasan JSON/Markdown, lembar diskusi insinyur, serta ekspor/impor proyek
  JSON. Data pengguna demo tidak ikut diekspor dan terpisah dari akun.
- **Integritas teknik sipil**: cek awal kelengkapan SNI (bukan pernyataan
  kepatuhan; edisi/pasal ditandai *perlu dikonfirmasi*), rentang RAB dari
  asumsi variasi harga pengguna (bawaan +/-10%, bukan interval statistik),
  eskalasi majemuk `(1+r)^(hari/365,25)`, peringatan konsistensi harga,
  perbandingan skenario dan matriks sensitivitas, impor harga CSV/XLSX dengan
  validasi wilayah/sumber/tanggal dan riwayat tersimpan, serta impor data
  tanah CSV/XLSX dengan kurva kedalaman (tetap tanpa kesimpulan pondasi).
- **Kanvas**: label node, mode beban/reaksi dari input dan hasil nyata,
  zoom/geser 2D, ekspor PNG/SVG, kontrol pemutaran deformasi (menghormati
  preferensi kurangi gerak). Diagram gaya internal elemen ditandai **belum
  tersedia** karena solver saat ini tidak mengeluarkan gaya elemen.
- **Aksesibilitas & UX**: halaman `/alur`, `/glosarium`, `/preferensi`, panel
  data hilang, mode belajar, preferensi lokal (ukuran teks, kontras tinggi,
  kurangi gerak), command palette `Ctrl/Cmd+K`, error boundary, dan mode
  lapangan lanjutan. Pemeriksaan statis dijalankan lewat `cd web; npm run a11y`
  di CI; audit peramban opsional memakai
  `node web/scripts/cdp-audit.mjs` (butuh Chrome/Edge, dijelaskan di kepala
  skrip).
- **Keandalan & asisten**: antrean pekerjaan analisis dengan status
  nyata (queued/running/done/error), impor/ekspor proyek, header keamanan dan
  validasi galat yang aman, pembatas laju in-memory, asisten tanya berbasis
  aturan bersitasi, serta guardrail teks draf LLM. Asisten tidak memanggil
  LLM eksternal.

**Batasan yang diakui (jujur):**

- Antrean pekerjaan dan pembatas laju bersifat **in-memory per proses**:
  hilang setelah restart dan tidak berbagi antar-proses. Deployment
  multi-worker/Redis belum tersedia.
- Diagram gaya internal elemen belum tersedia sampai solver mengeluarkan gaya
  elemen; mode beban/reaksi hanya menggambar data yang benar-benar ada.
- Guardrail LLM hanya memvalidasi draf teks yang diberikan; tidak ada
  integrasi penyedia LLM eksternal.
- Rentang RAB adalah skenario asumsi pengguna, bukan probabilitas/interval
  kepercayaan; harga tetap wajib membawa wilayah, sumber, dan tanggal.
- Cek awal SNI hanya daftar kelengkapan dan rujukan kode; edisi/pasal wajib
  dikonfirmasi dan tidak menyatakan kepatuhan.
- Tanpa data uji tanah, Dexter tidak menentukan jenis, dimensi, atau tulangan
  pondasi. Impor tanah hanya memvalidasi dan memvisualisasikan bacaan.
- Tangkapan layar audit visual CDP bersifat lokal, bukan layanan SaaS.

Spec dan rencana:
[`docs/superpowers/specs/2026-12-30-dexter-backlog-lengkap-design.md`](docs/superpowers/specs/2026-12-30-dexter-backlog-lengkap-design.md),
[`docs/superpowers/plans/2026-12-30-dexter-backlog-lengkap.md`](docs/superpowers/plans/2026-12-30-dexter-backlog-lengkap.md).

### Dexter Kawasan Multi-Unit

Dexter dapat mengelola kawasan berskala lingkungan berisi banyak bangunan.
Setiap unit tetap proyek Dexter biasa dengan workspace, RAB, laporan, analisis,
serta ekspor/impor sendiri. Halaman `/kawasan` menyediakan:

- **Data kawasan** (nama, jenis kawasan, provinsi, kabupaten/kota, alamat,
  luas tanah opsional, catatan) dengan enam jenis zona: pendidikan, permukiman,
  komersial, pelayanan, rekreasi, dan infrastruktur.
- **Unit bangunan**: tambah unit baru di dalam kawasan, tempel proyek mandiri
  yang provinsi/kabupatennya sama, atau lepas unit tanpa menghapus proyeknya.
  Lokasi unit mengikuti kawasan; mengubah lokasi kawasan ikut memperbarui
  seluruh unitnya. Batas 200 unit per kawasan. Menghapus kawasan tidak
  menghapus unit (unit menjadi proyek mandiri).
- **Zona dan konektivitas**: zona memiliki jenis dan posisi skematis 0–100;
  konektivitas berupa pasangan adjacency antarzona tanpa duplikat
  (`jalan_lingkungan`, `jalan_utama`, `jalur_pejalan`, `jalur_hijau`,
  `lainnya`). Menghapus zona melepas unit dan koneksinya.
- **Peta skematis 2D SVG** dari posisi zona (`GET /api/kawasan/{id}/peta.svg`,
  juga dapat diunduh `.svg`), **ringkasan agregat Markdown**
  (`GET /api/kawasan/{id}/ringkasan.md`), serta **ekspor/impor JSON** kawasan
  (`dexter-kawasan` v1) yang membuat ulang zona, koneksi, unit, dan ruang kerja
  tiap unit. Impor memvalidasi semua data lebih dulu dan menolak unit yang
  lokasinya berbeda dari kawasan.

**Batasan yang diakui (jujur):**

- Semua angka kawasan berlabel **perkiraan awal**. Total kawasan memakai
  harga contoh bawaan, bukan harga wilayah; harga daerah yang bersumber dan
  bertanggal tetap ada di RAB tiap unit.
- Peta kawasan **skematis** (kotak zona pada koordinat 0–100), bukan denah
  to-scale, bukan peta GIS, dan tidak menghitung jarak atau waktu tempuh.
- Konektivitas hanya data adjacency antarzona, bukan routing jalan atau
  analisis aksesibilitas nyata. Render 3D kota di luar cakupan.
- Luas tanah kawasan, luas zona, dan posisi zona bersifat opsional; nilai yang
  belum diisi ditampilkan sebagai "belum diketahui"/"belum ditentukan", bukan
  dikarang.
- Impor selalu membuat kawasan baru; belum ada penggabungan ke kawasan yang
  sudah ada.

Spec dan rencana:
[`docs/superpowers/specs/2026-12-30-dexter-kawasan-multi-unit-design.md`](docs/superpowers/specs/2026-12-30-dexter-kawasan-multi-unit-design.md),
[`docs/superpowers/plans/2026-12-30-dexter-kawasan-multi-unit.md`](docs/superpowers/plans/2026-12-30-dexter-kawasan-multi-unit.md).

## Struktur proyek

```
dexter/
├── src/structcollapse/       # paket Python
│   ├── core/                 # geometri, material, penampang plastis
│   ├── model/                # model bangunan, generator, konfigurasi nonlinear
│   ├── loads/                # beban: gravitasi, gempa
│   ├── engine/               # abstraksi + OpenSees + objek hasil
│   ├── analysis/             # drift, gaya dalam, kapasitas, kolom hilang
│   ├── output/               # laporan teks & ekspor
│   ├── validation/           # solver referensi, benchmark, laporan validasi
│   ├── tools/                # audit lisensi, doctor
│   ├── api/                  # FastAPI: skema, service, endpoint, runner, auth
│   ├── auth/                 # validasi akun + hash kata sandi (bcrypt)
│   ├── storage/              # model SQLAlchemy + operasi database
│   ├── estimate/             # koefisien, estimasi, harga, RAB
│   ├── material/             # kalkulator volume beton, besi, bata, mortar
│   ├── guide/                # konten panduan 6 komponen
│   ├── report/               # laporan PDF (ReportLab) & Excel (openpyxl)
│   ├── config.py             # konfigurasi terpusat (Pydantic)
│   └── cli/                  # antarmuka baris perintah
├── web/                      # Vite + React + TypeScript + Three.js
│   ├── public/panduan/       # diagram SVG statis panduan
│   ├── public/fonts/         # IBM Plex WOFF2 yang di-host sendiri
│   ├── src/components/       # viewer, panel kontrol, ruang kerja, panel hasil
│   ├── src/pages/            # halaman Dexter (akun, kalkulator, RAB, laporan)
│   ├── src/styles/           # token, base, layout, komponen, halaman, ruang kerja
│   └── dist/                 # hasil build (tidak di-commit)
├── migrations/               # migrasi Alembic (skema awal users + projects)
├── tests/                    # pytest (466 tes)
├── config/default.yaml       # konfigurasi operasional (BUKAN parameter teknik)
├── docs/
│   ├── ARCHITECTURE.md       # arsitektur & alur data
│   ├── ROADMAP.md            # rencana waktu & gerbang
│   ├── LICENSES.md           # lisensi + risiko komersial
│   ├── DEPENDENCY_LICENSES.md# audit otomatis (dibuat oleh tools)
│   ├── PERFORMANCE_LOG.md    # angka waktu terukur
│   ├── PHASE1_LIMITATIONS.md # batasan Fase 1 (WAJIB DIBACA)
│   ├── PHASE2_LIMITATIONS.md # batasan Fase 2 (WAJIB DIBACA)
│   ├── PHASE4A_LIMITATIONS.md# batasan Fase 4A (WAJIB DIBACA)
│   ├── PHASE5_6_LIMITATIONS.md# batasan GUI Fase 5A/6A (WAJIB DIBACA)
│   ├── PHASE1_DEXTER_LIMITATIONS.md # batasan Dexter Fase 1 (WAJIB DIBACA)
│   ├── PHASE2_DEXTER_LIMITATIONS.md # batasan Dexter Fase 2 (WAJIB DIBACA)
│   ├── PHASE3_DEXTER_LIMITATIONS.md # batasan Dexter Fase 3 (WAJIB DIBACA)
│   ├── VALIDATION.md         # metodologi validasi (WAJIB DIBACA)
│   ├── VALIDATION_REPORT.md  # hasil validasi 2D otomatis
│   ├── VALIDATION_3D_REPORT.md# hasil validasi 3D otomatis
│   └── adr/                  # 13 Architecture Decision Records
├── examples/                 # model contoh
├── Dockerfile                # ⚠ belum diuji (Docker tidak terpasang)
└── docker-compose.yml        # ⚠ belum diuji
```

## Prinsip yang dipegang proyek ini

1. **Kode asli.** Tidak ada kode/antarmuka/dokumentasi yang disalin dari
   software lain (ELS, ETABS, SAP2000, ABAQUS, ANSYS). Teori publik dipakai
   dengan sitasi.
2. **Lisensi transparan.** Setiap pustaka dicatat; audit otomatis berjalan di
   CI. Lihat [`docs/LICENSES.md`](docs/LICENSES.md).
3. **Anti-halusinasi.** Parameter teknik (Sds, R, Ie, fy, fc', batas drift)
   **tidak punya nilai bawaan**. Yang tidak pasti ditandai
   `PERLU VERIFIKASI` beserta sumber yang harus dicek.
4. **Validasi dulu.** Fase 3 adalah gerbang keras. Validasi analitik dan
   solver independen sudah lulus; validasi eksperimen/komersial **belum**.
   Tidak ada fitur kompleks sebelum fisika terbukti benar.
5. **Ketidakpastian dinyatakan.** Prediksi AI wajib disertai tingkat
   keyakinan dan dibedakan jelas dari hasil simulasi penuh.
6. **Penggunaan bertanggung jawab.** Beban ledakan/benturan hanya pada tingkat
   ekuivalen sesuai GSA/UFC untuk menilai ketahanan.

## ⚠️ Peringatan lisensi OpenSees

OpenSeesPy memakai lisensi **UC Berkeley yang bukan open source (OSI)** dan
**membatasi penggunaan komersial**. Untuk tugas kuliah, penelitian, dan
prototipe internal: boleh. Untuk produk yang dijual: **perlu izin UC Berkeley**
atau ganti mesin simulasi.

Detail & alternatif: [`docs/LICENSES.md`](docs/LICENSES.md).

## ⚠️ Docker belum diuji

Docker tidak terpasang di mesin pengembangan, sehingga `Dockerfile` dan
`docker-compose.yml` **belum pernah dijalankan**. Jalur kerja utama adalah
native Windows. Lihat [`docs/adr/0008-docker-optional.md`](docs/adr/0008-docker-optional.md).

## Referensi metode (akan bertambah per fase)

| Metode | Referensi |
|--------|-----------|
| Elemen balok-kolom 2D | Cook et al., *Concepts and Applications of Finite Element Analysis* |
| Matriks transformasi | McGuire, Gallagher & Ziemian, *Matrix Structural Analysis* |
| Reaksi & momen balok | Hibbeler, *Structural Analysis* |
| Deformasi aksial | Gere & Goodno, *Mechanics of Materials* |
| Gaya lateral ekuivalen | ASCE 7 Bab 12.8; SNI 1726 |
| Berat seismik efektif | ASCE 7 §12.7.2; SNI 1726 |
| Modulus beton | ACI 318 §19.2.2.1a; SNI 2847 |
| Beban minimum | SNI 1727 |
| Keruntuhan progresif | GSA *Alternate Path Analysis*; UFC 4-023-03; Starossek (2009) |
| Desain terhadap beban abnormal | Ellingwood & Dusenberry (2005), *Computer-Aided Civil and Infrastructure Engineering* 20(3) |
| Latin Hypercube | McKay, Beckman & Conover (1979), *Technometrics* 21(2) |
| Krylov-accelerated Newton | Scott & Fenves (2010), *Earthquake Eng. & Struct. Dyn.* 39(3) |
| Sendi plastis HingeRadau | Scott & Fenves (2006), *J. Struct. Eng.* 132(2):244-252 |
| Kurva kapasitas & pushover | FEMA 356; ATC-40; FEMA 440 |
| Modulus penampang plastis | Gere & Goodno, *Mechanics of Materials* |
| Solver referensi (direct stiffness) | McGuire, Gallagher & Ziemian, *Matrix Structural Analysis* |
| Verifikasi vs validasi | ASME V&V 10-2019; Scott & Fenves (2006) |
