# Batasan Fase 3 Dexter

> **DISCLAIMER**: Alat bantu analisis awal. Tidak menggantikan perhitungan dan
> pengesahan insinyur sipil bersertifikat.

Dokumen ini wajib dibaca sebelum memakai fitur perluasan Fase 3 Dexter:
skrining geologi/tanah, katalog material, galeri arsitektur, dan rekomendasi
awal 2-3 opsi. Batasan Fase 1 dan Fase 2 tetap berlaku; lihat
[`PHASE1_DEXTER_LIMITATIONS.md`](PHASE1_DEXTER_LIMITATIONS.md) dan
[`PHASE2_DEXTER_LIMITATIONS.md`](PHASE2_DEXTER_LIMITATIONS.md).

## 1. Yang sudah ada

- **Sumber resmi geologi** `GET /api/geologi/sumber`: daftar tautan resmi
  (InaRISK, Badan Geologi GeoMap, Portal MBG, MAGMA, BMKG Gempa, PATGTL,
  ARTESIS). Dexter **hanya menyimpan URL**; tidak menyalin data bahaya.
  Semua sumber berstatus izin `belum terverifikasi`.
- **Peta skematis** `/tanah`: peta Indonesia yang disederhanakan, klik peta
  atau isi koordinat manual. Batas kotak peta 94,5-141,5 BT dan -11,5 sampai
  6,5 LU; ini bukan batas wilayah resmi dan bukan peta bahaya.
- **Form data tanah/bahaya** `/tanah`: input sondir (CPT), boring (SPT), muka
  air tanah, status bahaya pengguna (geologi, gempa, banjir, longsor,
  likuefaksi), dan catatan singkat. `POST /api/geologi/skrining`
  mengembalikan kartu bahaya, skrining pondasi awal, data hilang, dan
  disclaimer.
- **Katalog material** `GET /api/material/katalog` dan halaman `/material`:
  tujuh material (beton, baja, baja ringan, kayu, bambu, bata, bata ringan)
  dengan sembilan atribut (kekuatan, berat, ketahanan kelembapan, korosi,
  rayap, kebakaran, perawatan, harga lokal, dampak lingkungan). Setiap
  atribut menyebut sumber; tautan sumber memakai HTTPS bila tersedia.
- **Galeri arsitektur** `GET /api/arsitektur/gaya`,
  `GET /api/arsitektur/gaya/{slug}`, halaman `/gaya` dan `/gaya/:slug`:
  sembilan gaya (tropis, minimalis, industrial, klasik, kontemporer, Batak,
  Melayu, Minangkabau, Joglo) dengan sejarah, ciri khas, material umum,
  tanggapan iklim, pembedaan elemen dekoratif vs struktural, dan lisensi
  gambar.
- **Rekomendasi awal** `POST /api/rekomendasi` dan halaman `/rekomendasi`:
  dua sampai tiga opsi berisi struktur, material, gaya, estimasi biaya,
  faktor pembanding, kelebihan, risiko, alasan, data hilang, tingkat
  keyakinan, skrining pondasi, dan RAB dasar yang dapat ditelusuri.
- **Ilustrasi SVG orisinal** di `web/public/gaya/`: sembilan ilustrasi
  skematis karya orisinal Dexter berlisensi `CC0-1.0`.

## 2. Batasan sumber resmi dan bahaya

- **Izin penggunaan belum terverifikasi.** Registry sumber hanya berisi
  tautan; `izin_penggunaan` selalu `belum terverifikasi`. Sebelum memakai
  data dari sumber, pengguna wajib membaca dan mematuhi syarat penggunaan
  situs resmi masing-masing.
- **Bukan penetapan bahaya resmi.** Dexter tidak menentukan tingkat bahaya
  dari koordinat atau lokasi. Status bahaya pada kartu adalah catatan
  pengguna yang diisi setelah memeriksa sumber resmi. Status default
  `belum_dicek` ditampilkan apa adanya dan dicatat sebagai data hilang.
- **Bukan pengganti peta resmi atau kajian geoteknik.** Peta hanya skema
  penyaringan awal. Untuk keputusan lokasi, gunakan peta resmi instansi
  berwenang, penyelidikan tanah lengkap, dan kajian ahli geoteknik.
- **Tidak ada data bahaya yang disalin** ke database atau respons API selain
  status/catatan yang diketik pengguna.

## 3. Batasan skrining tanah dan pondasi

- **Tanpa data uji tanah**: status `data_tanah_kurang`, `jenis_indikasi`
  kosong, keyakinan `rendah`. Dexter tidak menentukan jenis atau dimensi
  pondasi.
- **Dengan data uji tanah**: status `indikasi_awal`, keyakinan `sedang`.
  `dimensi_indikasi` selalu kosong. Jenis, dimensi, kedalaman, dan daya
  dukung pondasi wajib ditentukan ahli geoteknik.
- **Ambang adalah asumsi penyaringan Dexter, bukan ketentuan SNI**:
  - Sondir/CPT: `qc < 10 kg/cm²` indikasi pondasi dalam; `10-25` perlu
    verifikasi lanjutan; `>= 25` indikasi pondasi dangkal.
  - Boring/SPT: `N < 10` indikasi pondasi dalam; `10-30` perlu verifikasi
    lanjutan; `>= 30` indikasi pondasi dangkal.
  - Bila keduanya ada, Dexter memakai gabungan konservatif.
  - Muka air tanah dangkal (`< 1,5 m`) dicatat sebagai catatan risiko.
  - Status likuefaksi `tinggi` menambah peringatan, bukan perhitungan
    likuefaksi.
  - Bangunan `>= 3 lantai` tidak langsung diarahkan ke pondasi dangkal.
    Jumlah lantai wajib diisi di form `/tanah` atau dikirim sebagai
    `jumlah_lantai` pada `POST /api/geologi/skrining` (bawaan API `1` bila
    tidak dikirim; form selalu mengirim nilai pengguna).
- **Rujukan SNI**: SNI 8460 dan SNI 1726 disebut sebagai rujukan dengan
  status edisi **perlu dikonfirmasi** dan wajib divalidasi ahli geoteknik.
- **Catatan pengguna**: maksimal 300 karakter setelah trim, tanpa karakter
  kontrol. Validasi dilakukan di form dan API.

## 4. Batasan katalog material

- **Nilai kualitatif edukatif.** Ringkasan tinggi/sedang/rendah bukan angka
  desain, bukan ketentuan SNI, dan tidak menggantikan data produsen atau
  pengujian.
- **Setiap atribut wajib bersumber**, tetapi sumber dapat berupa rujukan
  umum (mis. BSN, PUPR, lembaga internasional) yang edisi/nomornya tetap
  perlu dikonfirmasi. Tautan sumber hanya pelengkap.
- **Harga lokal tidak diklaim.** Atribut `harga_lokal` selalu menyatakan
  belum ada survei harga dan wajib survei harga lokal sesuai wilayah, mutu,
  volume, dan tanggal. Katalog tidak menyediakan harga satuan.
- **Kategori material terbatas pada tujuh material** yang terdaftar; data
  untuk merek, mutu spesifik, atau produk khusus tidak tersedia.

## 5. Batasan galeri arsitektur

- **Uraian bersifat edukatif umum**, bukan panduan desain atau standar
  bangunan. Detail sejarah, istilah daerah, dan penerapan struktur perlu
  diverifikasi ke literatur arsitektur atau ahli.
- **Ilustrasi SVG adalah karya orisinal Dexter (CC0-1.0) dan skematis**,
  bukan gambar desain, bukan foto, dan bukan proporsi teknis. Setiap kartu
  dan halaman detail menampilkan lisensi gambar.
- **Elemen dekoratif dibedakan dari elemen struktural**, tetapi daftar
  tersebut tidak menghitung beban, sambungan, atau keamanan struktur.
  Elemen struktural tetap wajib dihitung dan disahkan insinyur struktur.
- **Penerapan gaya Nusantara** tidak otomatis memenuhi kaidah struktur
  modern; sambungan kayu/bambu, atap, dan fondasi tetap butuh desain ahli.

## 6. Batasan rekomendasi dan estimasi biaya

- **Selalu perkiraan awal, keyakinan tidak pernah `tinggi`.** Keyakinan
  `rendah` tanpa data uji tanah dan `sedang` dengan data uji tanah. Dexter
  belum memvalidasi rekomendasi dengan ahli geoteknik atau insinyur
  struktur.
- **Opsi bawaan**: beton + bata, beton + bata ringan, baja + bata ringan.
  Preferensi kayu atau bambu hanya menggantikan opsi ketiga bila jumlah
  lantai `<= 2`; untuk lebih dari dua lantai preferensi dicatat sebagai data
  yang belum dapat dipenuhi. Preferensi material lain tetap dicatat, tetapi
  tidak mengubah opsi bawaan.
- **Estimasi biaya = total RAB dasar x faktor pembanding awal**:
  - `1,00` beton + bata
  - `1,05` beton + bata ringan
  - `1,20` baja + bata ringan
  - `0,95` kayu/bambu + bata ringan (hanya bila preferensi dan `<= 2` lantai)
  Faktor ini adalah **asumsi pembanding awal Dexter, bukan harga penawaran
  atau hasil analisis harga**. Faktor hanya mengalikan total RAB dasar;
  komposisi material tiap opsi tidak dihitung ulang per material.
- **RAB dasar memakai koefisien per m² lantai** dan harga contoh bawaan
  (wilayah `Contoh`, sumber `CONTOH - ganti dengan harga survei Anda`,
  tanggal `2026-12-03`) bila pengguna tidak mengirim harga kustom. Input
  tinggi lantai dicatat, tetapi belum dimodelkan terpisah dari koefisien
  per m². Setiap baris RAB menampilkan volume, satuan, harga,
  wilayah, sumber, tanggal, rumus, dan asumsi.
- **Harga kustom** bila dikirim wajib lengkap untuk semua material, dengan
  wilayah, sumber, tanggal `YYYY-MM-DD`, dan angka valid. Harga kustom tidak
  disimpan dan tidak dipakai oleh laporan Fase 2.
- **Tanpa data uji tanah**, `pondasi_indikasi` pada setiap opsi berbunyi
  "belum dapat ditentukan" dan tidak memuat dimensi. Dengan data uji tanah,
  indikasi hanya berupa jenis indikasi awal dari skrining; dimensi tetap
  tidak ditentukan.
- **Status bahaya hanya memengaruhi skrining likuefaksi** (status tinggi
  menambah peringatan); rekomendasi tidak menetapkan bahaya dari koordinat
  dan tidak menerima koordinat.
- **Rekomendasi tidak disimpan** ke database; memuat ulang halaman
  mengosongkan form dan hasil.
- **Tidak ada perhitungan struktur, desain arsitektur, gambar kerja, atau
  penawaran harga.** Semua opsi wajib diperiksa dan disahkan insinyur sipil,
  insinyur struktur, dan ahli geoteknik.

## 7. Batasan teknis

- **Tidak ada dependensi baru** untuk Fase 3; frontend memakai React/Vite
  yang sudah ada dan backend memakai FastAPI/Pydantic yang sudah ada.
- **Tidak ada variabel lingkungan baru**; konfigurasi tetap sama dengan
  Fase 2 (`DEXTER_SECRET_KEY`, `DEXTER_DATABASE_URL`,
  `DEXTER_COOKIE_SECURE`). Batasan autentikasi, sesi, CSRF, dan SQLite Fase 2
  tetap berlaku.
- **Peta skematis dan SVG tidak diuji di peramban otomatis**; verifikasi
  dilakukan lewat tes Vitest, build TypeScript/Vite, dan HTTP smoke test.
  Tata letak peta dapat berbeda dari peta resmi.
- **Penyimpanan SQLite** belum diuji pada PostgreSQL/MySQL.
- **Perlu validasi ahli**: ambang skrining pondasi, uraian material,
  uraian sejarah arsitektur, dan faktor pembanding biaya belum ditinjau
  ahli geoteknik, insinyur struktur, arsitek, atau ahli pelestarian/cagar
  budaya.

## 8. Aturan interpretasi

1. Semua hasil Fase 3 adalah **perkiraan awal** untuk edukasi dan
   penyaringan, bukan desain final.
2. Jangan pernah menganggap status bahaya dari Dexter sebagai penetapan
   resmi; periksa sumber resmi dan ikuti ketentuan penggunaannya.
3. Jangan menentukan jenis/dimensi pondasi hanya dari skrining Dexter;
   wajib penyelidikan tanah dan validasi ahli geoteknik.
4. Survei harga lokal (wilayah, mutu, volume, tanggal) sebelum menyusun
   anggaran.
5. Edisi SNI 1727/1726/2847/1729/8460 masih **perlu dikonfirmasi**; tidak ada
   angka standar yang ditetapkan Dexter.
