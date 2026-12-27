# Desain: Studi Kasus Rumah Saya - Tahap A (Lokasi, Lahan, dan Penyimpanan)

Tanggal: 2026-12-27
Fitur: "Studi Kasus Rumah Saya" - tahap A dari lima (A-E).
Dokumen ini mencakup **Tahap A saja**; Tahap B (editor denah 2D), C
(aturan analisis), D (RAB rentang + laporan PDF), dan E (tampilan 3D)
akan dirancang terpisah setelah A selesai.

## 1. Maksud dan alasan

Pengguna (pemilik rumah, mahasiswa, kontraktor kecil) ingin menelusuri
"bagaimana kalau saya membangun rumah ini di lahan ini" secara utuh:
lokasi -> lahan -> tanah -> denah -> analisis -> hasil. Saat ini Dexter
hanya punya **Proyek** Fase 1-2 (fungsi, luas, jumlah lantai) untuk
perhitungan cepat, dan halaman **Tanah** Fase 3 untuk skrining geologi
mandiri. Belum ada tempat menyimpan data lokasi detail dan data lahan
(panjang, lebar, arah hadap, kemiringan, riwayat banjir) yang kelak
dipakai editor denah dan aturan analisis.

Tahap A membangun fondasi data dan alur pengguna pertama: mencatat lokasi
(alamat, peta, atau GPS), mencatat data lahan, menyimpan sebagai studi
kasus milik pengguna, dan menghapusnya.

## 2. Tujuan dan bukan tujuan

### Tujuan Tahap A

- Entitas baru **Studi Kasus** yang terpisah dari **Proyek** Fase 1-2,
  dimiliki pengguna (`user_id`), dan bisa dibuat, dibaca, diubah, dihapus
  lewat API dan UI.
- Data lokasi: alamat (teks), latitude/longitude, sumber koordinat
  (ketik/peta/gps/koreksi), semuanya bisa dikoreksi pengguna.
- Data lahan: panjang (m), lebar (m), arah hadap (8 arah + lainnya),
  kemiringan, riwayat banjir, catatan.
- Frontend: halaman daftar `/studi-kasus` dan halaman wizard
  `/studi-kasus/:id` langkah **Lokasi** dan **Lahan**, termasuk peta
  skematis yang sudah ada (klik), tombol GPS (Geolocation API), koreksi
  koordinat manual, pratinjau denah lahan 2D sederhana, dan tombol hapus.
- Ketentuan setempat (PBG, garis sempadan, KDB) tidak ditebak: respons dan
  UI menampilkan status "perlu dicek ke dinas terkait".
- Data lokasi bersifat pribadi: hanya pemilik yang bisa membaca/menghapus,
  dan hapus benar-benar menghapus baris.

### Bukan tujuan Tahap A

- Tidak ada editor denah 2D, aturan analisis, RAB rentang, laporan PDF
  studi kasus, atau tampilan 3D. (Tahap B-E.)
- Tidak ada panggilan jaringan pihak ketiga: tidak ada reverse-geocoding,
  tidak ada fetch peta online, tidak ada analytics. Alamat diketik pengguna;
  GPS memakai API browser (butuh izin pengguna) dan koordinat dikirim ke
  server sendiri.
- Tidak mengubah entitas `projects` Fase 1-2, tabel `users`, atau perilaku
  halaman Fase 1-3 yang sudah ada.
- Tidak ada dependensi baru (tanpa peta/library baru; memakai `map.ts` dan
  komponen yang ada).
- Tidak menambah nomor standar atau ambang teknis baru; Tahap A tidak
  menghitung apa pun.

### Anti-tujuan

- Menyimpan lokasi tanpa persetujuan/izin (GPS hanya setelah tombol
  ditekan dan izin diberikan; tanpa permintaan otomatis saat halaman
  dibuka).
- Data pengguna lain terbaca atau bisa dihapus (harus 404, bukan 403 yang
  membocorkan keberadaan).
- Menebak KDB/GSB/PBG dari koordinat atau alamat.
- Angka tidak valid (NaN, Infinity, negatif, di luar rentang) tersimpan.

## 3. Keputusan yang sudah diambil

- **Terpisah dari Proyek** (pilihan pengguna): tabel `studi_kasus` baru,
  bukan memperluas `projects`. Proyek lama tetap untuk perhitungan cepat.
- **Wajib login** untuk membuat/melihat/menghapus studi kasus. Proyek Fase 1
  mengizinkan anonim, tetapi "data pribadi bisa dihapus" hanya bermakna bila
  data terikat akun. Tanpa sesi: 401.
- **Kepemilikan**: tanpa sesi -> 401; pengguna lain -> 404 (pola
  `_ambil_proyek` yang sudah ada di `dexter.py`).
- **Sumber koordinat**: `ketik`, `peta`, `gps`, `koreksi` (enum string).
- **Ketentuan lokal**: tidak disimpan sebagai angka; respons memuat
  `ketentuan_lokal: { status: "perlu_dicek_ke_dinas_terkait", catatan: ... }`
  pada detail studi kasus, sampai ada registry sumber resmi per daerah.
  Nilainya dihitung per permintaan dari satu konstanta domain (bukan kolom
  tabel) dan memakai teks yang sama dengan yang dirender UI (UI merender
  string dari server).
- **Baris studi kasus selalu lengkap dan valid**: tidak ada draf setengah
  terisi. Tombol "Buat studi kasus baru" membuka form pembuatan (nama +
  lokasi + lahan) yang mengirim satu `POST` lengkap; halaman detail
  (`/studi-kasus/:id`) dipakai untuk mengubah data yang sudah ada.
  `riwayat_banjir` memiliki default server `tidak_tahu` bila tidak dikirim,
  dan default UI yang sama.
- **Koordinat bisa dikosongkan lewat `PATCH`**: mengirim `latitude: null`
  dan `longitude: null` bersamaan menghapus koordinat sekaligus
  `sumber_koordinat` (dihitung server). Mengirim hanya salah satu sebagai
  `null` -> 422; mengirim `sumber_koordinat` tanpa koordinat -> 422.
- **`jumlah_lantai`** tidak ada di tabel Tahap A dan tidak ada di respons
  (tidak menjanjikan field kosong); akan ditambahkan di Tahap B beserta
  kolomnya.
- **Beranda dan navigasi**: tautan "Studi Kasus" ditambahkan sebagai item
  pertama grup **Rencana**; Beranda ikut menambah langkah/alur "Studi Kasus
  Rumah Saya" (langkah 01 baru atau kartu menonjol) dan tes Beranda
  diperbarui. README status ditambah baris "Dexter Studi Kasus".
- **Peta**: `PetaIndonesia` diekstrak ke komponen bersama dengan prop
  opsional (`caption`, `presets`, `className`, `ariaLabel`); `Tanah.tsx`
  memakai komponen yang sama dengan teks dan preset lamanya sehingga
  tampilan Tanah tidak berubah. Kelas CSS peta dipindah ke komponen
  bersama (`.peta-figure`, `.peta-map`, dst.) dengan alias untuk kelas lama.
- **Tanpa sesi**: halaman daftar dan detail menampilkan ajakan masuk
  (`/masuk`) beserta tautan daftar; tidak ada redirect paksa dan tidak ada
  mekanisme "kembali setelah masuk" di Tahap A (pola Login yang ada tetap).
- **`ketentuan_lokal`**: respons detail memuat
  `{ status, catatan }`; daftar tidak memuatnya. Teks `catatan` adalah satu
  konstanta domain yang juga dirender UI.

## 4. Batasan

- Stack tetap: Python 3.12 + FastAPI + SQLAlchemy + Alembic; React 19 +
  React Router 6 + Vite + TypeScript; tanpa dependensi baru.
- Migrasi Alembic baru `0002_studi_kasus.py` (down_revision `0001_dexter_awal`);
  tidak mengubah migrasi lama.
- Semua model input Pydantic memakai `extra="forbid"`, `allow_inf_nan=False`
  (pola `_StrictModel` yang sudah ada).
- Validasi ketat dan pesan Indonesia; kode status 422 untuk input salah.
- Tes Python, mypy, ruff, Vitest, dan `npm run build` harus lulus.
- Gaya UI: token dan komponen baru (`PageHeader`, `Alert`, `StatusBadge`,
  `.panel`, `.dexter-form`) dari pekerjaan UI/UX terakhir.
- Bahasa Indonesia untuk semua label dan pesan.

## 5. Pendekatan yang dipertimbangkan

1. **Entitas studi kasus terpisah + wizard halaman sendiri (dipilih).**
   Tabel `studi_kasus`, router `/api/studikasus`, modul domain
   `structcollapse/studikasus/`, halaman `/studi-kasus` dan
   `/studi-kasus/:id`. Alur A-E punya rumah sendiri; Proyek tidak
   terganggu.
2. **Memperluas `projects` dengan kolom lokasi/lahan/denah.**
   Lebih sedikit tabel, tetapi mencampur dua kegunaan (perhitungan cepat vs
   studi kasus lengkap), dan migrasi data lama lebih berisiko. Ditolak
   pengguna.
3. **Hanya localStorage di browser, tanpa backend.**
   Tidak bisa dihapus-terjamin, tidak ada validasi server, dan Tahap C-D
   butuh analisis server. Ditolak.

## 6. Model data

### Tabel `studi_kasus`

| Kolom | Tipe | Aturan |
|---|---|---|
| `id` | Integer PK | autoincrement |
| `user_id` | Integer FK `users.id` | NOT NULL, index |
| `nama` | String(120) | wajib, 1-120 karakter, tanpa karakter kontrol |
| `alamat` | String(300) | opsional (boleh ""), maks 300, tanpa karakter kontrol |
| `latitude` | Float | NULL atau -90..90 |
| `longitude` | Float | NULL atau -180..180 |
| `sumber_koordinat` | String(20) | `ketik`/`peta`/`gps`/`koreksi`; NULL bila koordinat NULL |
| `panjang_m` | Float | 1..1000 |
| `lebar_m` | Float | 1..1000 |
| `arah_hadap` | String(20) | `utara`/`timur_laut`/`timur`/`tenggara`/`selatan`/`barat_daya`/`barat`/`barat_laut`/`lainnya` |
| `kemiringan` | String(20) | `datar`/`landai`/`sedang`/`curam`/`sangat_curam` (kategori, bukan derajat) |
| `riwayat_banjir` | String(20) | `tidak_pernah`/`pernah`/`sering`/`tidak_tahu` |
| `catatan` | String(2000) | opsional, maks 2000, tanpa karakter kontrol |
| `dibuat_pada` | DateTime(timezone) | default now |
| `diperbarui_pada` | DateTime(timezone) | default now, update now |

Catatan desain:

- **Kemiringan memakai kategori** (`datar` <2%, `landai` 2-10%,
  `sedang` 10-20%, `curam` 20-35%, `sangat_curam` >35%) agar pengguna awam
  tidak perlu mengukur persen. Ambang ini adalah **pilihan kategori UI**,
  bukan klaim SNI; ditampilkan sebagai kategori saja tanpa angka di UI.
  Bila kelak Tahap C membutuhkan angka, kategori ini yang dipetakan dan
  sumbernya wajib ditambahkan.
- **Koordinat boleh kosong** (pengguna hanya tahu alamat). Bila koordinat
  kosong, `sumber_koordinat` juga kosong.
- **Kepemilikan wajib**: tidak ada studi kasus anonim.
- **Hapus** = `DELETE` baris; tidak ada soft-delete (data pribadi).
- Tidak ada relasi ke `projects`; studi kasus berdiri sendiri.

### Model domain murni (`src/structcollapse/studikasus/`)

- `data.py` (atau `studi.py`): dataclass `Lokasi`, `Lahan`, `StudiKasusInput`
  dan fungsi `validate_studi_kasus(raw) -> StudiKasusInput` + `ValueError`
  berpesan Indonesia; tanpa impor `api`/`engine`/`storage`.
- `ARAH_HADAP`, `KEMIRINGAN`, `RIWAYAT_BANJIR`, `SUMBER_KOORDINAT` sebagai
  tuple konstanta.
- `KETENTUAN_LOKAL`: konstanta teks status "perlu dicek ke dinas terkait"
  dan catatan (satu tempat, dipakai API).

## 7. API

Router baru `src/structcollapse/api/studikasus.py` (prefix `/api/studikasus`),
didafarkan di `create_app` seperti `expansion_router`.

| Method | Path | Fungsi | Status |
|---|---|---|---|
| POST | `/api/studikasus` | Buat studi kasus (wajib login) | 201 |
| GET | `/api/studikasus` | Daftar milik saya (ringkas) | 200 |
| GET | `/api/studikasus/{id}` | Detail (termasuk `ketentuan_lokal`) | 200 |
| PATCH | `/api/studikasus/{id}` | Ubah sebagian field lokasi/lahan | 200 |
| DELETE | `/api/studikasus/{id}` | Hapus permanen | 204 |

Aturan:

- Tanpa sesi -> 401 "Silakan masuk terlebih dahulu."; milik pengguna lain
  atau tidak ada -> 404 "Studi kasus tidak ditemukan." (pola `_ambil_proyek`).
- `POST` menerima seluruh field; field wajib: `nama`, `panjang_m`,
  `lebar_m`, `arah_hadap`, `kemiringan`; `riwayat_banjir` default server
  `tidak_tahu` bila tidak dikirim (tetap divalidasi bila dikirim).
- `PATCH` menerima subset; field yang dikirim divalidasi sama; field tak
  dikenal ditolak 422 (`extra="forbid"`). `latitude`/`longitude` boleh
  `null` berpasangan untuk menghapus koordinat; `sumber_koordinat` tidak
  boleh dikirim tanpa koordinat (server yang menentukan).
- Semua angka divalidasi finite dan dalam rentang; koordinat harus
  berpasangan (lat tanpa lon -> 422).
- Respons detail memuat:
  - semua field data
  - `ketentuan_lokal`: `{ "status": "perlu_dicek_ke_dinas_terkait",
    "sumber": null, "catatan": "Dexter belum menyimpan data PBG, garis
    sempadan, atau KDB per daerah. Cek ke dinas terkait sebelum mengajukan
    PBG." }`
- `GET /api/studikasus` mengembalikan `id`, `nama`, `alamat`,
  `panjang_m`, `lebar_m`, `diperbarui_pada` (tidak ada `jumlah_lantai`
  sampai Tahap B).
- Validasi 422 disanitasi dengan handler yang sudah ada; detail field
  disertakan.

## 8. Frontend

### Rute dan navigasi

- `/studi-kasus` - daftar studi kasus saya; tombol "Buat studi kasus baru"
  membuka form pembuatan (nama + lokasi + lahan) yang mengirim satu `POST`
  lengkap lalu berpindah ke detail; kartu tiap studi (nama, alamat,
  ukuran lahan, diperbarui) dengan aksi hapus.
- `/studi-kasus/:id` - halaman detail studi kasus: ubah lokasi dan lahan
  yang sudah tersimpan. Header `PageHeader` (nama studi), lalu
  **indikator langkah** (A lokasi & lahan -> B denah -> C analisis -> D RAB
  -> E 3D) dengan hanya langkah yang ada di Tahap A yang bisa dibuka;
  langkah lain ditandai "belum tersedia".
- Navigasi: `navigation.ts` menambah tautan "Studi Kasus" di grup
  **Rencana** (paling awal). Beranda menambahkan langkah "Studi Kasus Rumah
  Saya" pada alur dan tes Beranda diperbarui.
- Tanpa sesi: halaman daftar dan detail menampilkan ajakan masuk
  (`/masuk`) dan tautan daftar.

### Langkah 1 - Lokasi

- Input **alamat** (teks), peta skematis Indonesia yang sudah ada
  (`map.ts`, klik -> lat/lon), **tombol "Pakai lokasi saya"** (Geolocation
  API: hanya dipanggil setelah klik; `navigator.geolocation` tidak ada ->
  pesan; izin ditolak -> pesan; timeout -> pesan).
- Field **latitude** dan **longitude** manual (koreksi), memakai validasi
  rentang yang sama dengan server; perubahan manual menandai
  `sumber_koordinat = "koreksi"`, klik peta = `"peta"`, GPS = `"gps"`,
  ketik = `"ketik"`. Tombol **"Hapus koordinat"** mengosongkan keduanya
  (dan sumber koordinat) agar kembali ke "alamat saja".
- Penanda kecil: **"Ketentuan setempat (PBG, garis sempadan, KDB) belum
  tersedia di Dexter - perlu dicek ke dinas terkait."** (memakai
  `Alert`/catatan, bukan `StatusBadge` hijau).
- Pratinjau: koordinat terpilih + status sumber (mis. "Koordinat dari
  GPS, bisa dikoreksi").
- Tombol **Simpan lanjut ke lahan**.

### Langkah 2 - Lahan

- Field: panjang (m), lebar (m), arah hadap (8 arah + lainnya), kemiringan
  (kategori), riwayat banjir (4 kategori), catatan (opsional, maks 2000).
- **Pratinjau denah lahan 2D sederhana**: persegi panjang proporsional
  `panjang x lebar` (SVG), panah arah hadap, label ukuran; ukuran sisi
  skala relatif. Bukan denah rumah - hanya lahan.
- Pesan validasi di dekat field (`aria-invalid`), pola `soilForm.ts`.
- Tombol **Simpan** (PATCH) dan **Kembali ke lokasi**.
- Area **hapus studi** dengan konfirmasi ("Hapus permanen termasuk lokasi
  dan data lahan?"); sukses -> kembali ke daftar.

### Komponen dan file

- `web/src/pages/StudiKasus.tsx` (daftar) dan
  `web/src/pages/StudiKasusDetail.tsx` (wizard A), atau dipecah menjadi
  `components/studikasus/LokasiForm.tsx` dan `LahanForm.tsx` bila terlalu
  besar.
- `web/src/studiKasusForm.ts`: validasi murni + pemetaan nilai form ke
  payload + helper `geolocation` (fungsi yang menerima objek
  `navigator.geolocation` agar bisa dites tanpa browser), dengan
  `studiKasusForm.test.ts`.
- `web/src/api.ts`: `getStudiKasusList`, `getStudiKasus`, `postStudiKasus`,
  `patchStudiKasus`, `deleteStudiKasus`; tipe di `types.ts`.
- Peta: ekstrak komponen `PetaIndonesia` dari `Tanah.tsx` ke
  `components/PetaIndonesia.tsx` dengan prop opsional (`caption`,
  `presets`, `ariaLabel`, `className`); `Tanah.tsx` memakai komponen yang
  sama dengan teks dan preset lamanya sehingga tampilannya tidak berubah.
  Kelas CSS peta dipindah ke komponen bersama dengan alias untuk kelas lama.
  Ini refactor kecil yang diuji dengan tes yang ada (`map.test.ts`) dan
  render Tanah tetap.

## 9. Privasi dan penghapusan

- `DELETE /api/studikasus/{id}` menghapus baris; pemilik lain tidak bisa
  (404). Tidak ada endpoint publik untuk daftar studi.
- Daftar hanya berisi studi milik sesi saat ini.
- UI: konfirmasi sebelum hapus, lalu baris hilang dari daftar.
- Koordinat dan alamat tidak dikirim ke layanan pihak ketiga (tidak ada
  fetch eksternal di frontend; peta skematis lokal).

## 10. Yang diserahkan ke pelaksana

- Nama berkas/kelas persis di modul domain (mis. `data.py` vs `studi.py`).
- Struktur respons daftar/detail (field mana yang ringkas).
- Detail pratinjau SVG lahan dan tata letak indikator langkah.
- Nilai token CSS bila perlu tambahan kelas (mis. `.step-indicator`).
- Pemecahan commit (usul: domain+validasi, API+storage+migrasi, UI daftar,
  UI wizard lokasi, UI lahan+pratinjau+hapus, tes e2e HTTP, dokumen).
- Urutan tes TDD per unit.

## 11. Verifikasi

- Tes domain: validasi batas (0, negatif, >1000, lat 90, lon 180, NaN,
  Infinity, enum tak dikenal, karakter kontrol, panjang teks), koordinat
  berpasangan, nilai default.
- Tes API (`TestClient`): 201 buat; 401 tanpa sesi; 404 milik orang lain;
  GET daftar hanya milik sendiri; PATCH subset & penolakan field tak dikenal;
  DELETE menghapus (GET berikutnya 404); respons detail memuat
  `ketentuan_lokal` berstatus `perlu_dicek_ke_dinas_terkait`; 422 untuk
  angka tidak valid.
- Tes migrasi: upgrade/downgrade `0002_studi_kasus` (pola tes migrasi yang
  ada).
- Tes frontend: `studiKasusForm.test.ts` (validasi + mapping + helper
  geolocation dengan mock), tes render halaman daftar/ wizard, tes
  `navigation.test.ts` memperbarui daftar tautan grup.
- `npm test`, `npm run build`, `pytest`, `mypy src`, `ruff check`,
  `ruff format --check`.
- Smoke HTTP manual: buat studi kasus (login dulu), lihat daftar, ubah
  lahan, hapus; rute `/studi-kasus` dan `/studi-kasus/{id}` 200.
- Studi kasus Budi (Medan, lahan 10 x 15 m) dicatat sebagai fixture tes
  domain/API (alamat bebas; koordinat Medan mis. 3.5952, 98.6722) untuk
  Tahap A.
