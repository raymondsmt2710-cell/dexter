# Dexter Backlog Lengkap — Desain Lanjutan

Tanggal: 2026-12-30
Status: disetujui untuk dikerjakan (hasil brainstorming "lakukan semua ide")

## Tujuan

Melanjutkan ruang kerja konstruksi Dexter dengan enam kelompok backlog yang
disetujui: persistensi Tahap 2, integritas teknik sipil, pengayaan kanvas 3D/2D,
UX/aksesibilitas, keandalan platform, serta edukasi/asisten jujur. Semua fitur
tetap berlabel **perkiraan awal**, menampilkan rumus/asumsi/satuan, dan tidak
mengarang angka, tanggal, atau kesimpulan tanah/pondasi.

## Prinsip yang tidak boleh dilanggar

1. Tidak ada angka, nomor pasal SNI, atau kesimpulan tanah/pondasi yang dikarang.
2. Harga selalu membawa wilayah, sumber, dan tanggal.
3. Tanpa data uji tanah, Dexter tidak menentukan jenis/dimensi/tulangan pondasi.
4. Setiap perhitungan menampilkan rumus, asumsi, dan satuan.
5. Batasan yang belum tersedia ditulis jujur di UI/dokumentasi.
6. Data contoh (harga "Contoh", model demo) dipisahkan dan ditandai jelas.

## Irisan pekerjaan

### A. Backend inti dan kontrak API

- **Cek awal SNI** (`standards/precheck.py`): butir kelengkapan data dan cakupan
  model; merujuk kode standar dengan status edisi/pasal "perlu dikonfirmasi".
  Endpoint `POST /api/analisis/precheck`.
- **Rentang & eskalasi RAB** (`estimate/uncertainty.py`): rentang variasi harga
  asumsi pengguna (bawaan +/-10%), eskalasi majemuk dari tanggal harga ke
  tanggal rencana, peringatan konsistensi. `POST /api/rab` tetap kompatibel dan
  menerima field opsional `variasi_persen`, `tanggal_rencana`,
  `eskalasi_tahunan_persen`; respons memuat `rentang`, `eskalasi`,
  `peringatan`. Endpoint `POST /api/rab/skenario` membandingkan skenario dan
  `POST /api/rab/sensitivitas` menghitung matriks sensitivitas harga/eskalasi.
- **Impor harga** (`estimate/price_import.py` + `api/harga.py`): CSV/XLSX,
  validasi wilayah/sumber/tanggal/satuan lewat `validate_price`, baris ditolak
  dilaporkan. Bila pengguna masuk, batch + entri disimpan sebagai riwayat
  (tabel `price_import_batches`, `price_entries`); riwayat dapat dibaca pemilik.
  Endpoint `POST /api/harga/impor`, `GET /api/harga/riwayat`,
  `GET /api/harga/riwayat/{batch_id}`.
- **Impor tanah** (`geotech/soil_import.py` + endpoint): CSV/XLSX bacaan
  sondir/CPT dan boring/SPT divalidasi, dikelompokkan per titik/jenis, tanpa
  kesimpulan pondasi. Endpoint `POST /api/tanah/impor`.
- **Persistensi ruang kerja** (`storage/models.py`, migrasi `0003`):
  `workspace_states` (keputusan, checklist linimasa, parameter), 
  `workspace_revisions` (riwayat revisi parameter), `share_links` (tautan baca
  saja dengan token acak yang bisa dicabut). Endpoint proyek:
  `GET/PUT /api/proyek/{id}/ruang-kerja`,
  `GET /api/proyek/{id}/ruang-kerja/revisi`,
  `POST /api/proyek/{id}/ruang-kerja/revisi/{rev}/pulihkan`,
  `POST/GET/DELETE /api/proyek/{id}/bagikan`, `GET /api/bagikan/{token}`.
- **Ekspor/impor proyek & ringkasan** (`report/summary.py`):
  `GET /api/proyek/{id}/ekspor`, `POST /api/proyek/impor`,
  `GET /api/proyek/{id}/ringkasan` (JSON), `GET /api/proyek/{id}/ringkasan.md`,
  `GET /api/proyek/{id}/diskusi.md` (lembar diskusi insinyur).
- **Antrean pekerjaan nyata** (`api/jobs.py`): ThreadPoolExecutor dengan
  status queued/running/done/error, endpoint `POST /api/pekerjaan/analisis`
  dan `GET /api/pekerjaan/{id}`. Batasan: antrean in-memory per proses, tidak
  bertahan setelah restart (ditulis di UI/dokumen).
- **Asisten berbasis aturan & guardrail LLM** (`assistant/rules.py`,
  `api/assistant.py`): jawaban deterministik dengan sitasi panduan/standar,
  tanpa memanggil LLM eksternal. Guardrail memeriksa draf teks: angka tanpa
  sumber, klaim pondasi tanpa data tanah, sitasi tak dikenal, disclaimer hilang.
  Endpoint `POST /api/asisten/tanya`, `POST /api/asisten/guardrail`.
- **Hardening auth/rate limit**: pembatas laju in-memory per IP/aksi untuk
  daftar/masuk/impor/analisis/bagikan, header keamanan, cookie sesi tetap
  HttpOnly/SameSite=Lax. Batas dapat diatur lewat env `DEXTER_RATE_LIMIT`.

### B. Frontend

- **Ruang kerja proyek**: simpan keputusan (Terapkan/Tolak) ke server,
  checklist tahap dapat dicentang dan tersimpan, riwayat revisi parameter
  dapat dilihat/dipulihkan, tombol ringkasan/ekspor/impor proyek, tautan
  berbagi baca-saja, lembar diskusi insinyur.
- **Panel data hilang & glosarium**: komponen panel data hilang kontekstual,
  halaman `/glosarium` dengan pencarian, istilah ditautkan dari panel.
- **Preferensi tampilan & mode lapangan lanjutan**: preferensi tersimpan
  lokal (ukuran teks, kontras/kerapatan, kurangi gerak, mode belajar); mode
  lapangan diperluas (target sentuh, kontras, navigasi ringkas).
- **Command palette**: Ctrl/Cmd+K untuk navigasi dan pencarian istilah.
- **Alur proyek terpadu**: halaman `/alur` menampilkan langkah, status data
  wajib, dan tautan langsung; halaman proyek memuat panel ruang kerja.
- **RAB**: input rentang/eskalasi/tanggal rencana, tampilan rentang total,
  peringatan konsistensi, perbandingan skenario, sensitivitas, impor harga
  CSV/XLSX, riwayat impor.
- **Tanah**: impor data tanah, tabel seri, kurva kedalaman SVG.
- **SNI pre-check**: ditampilkan di halaman analisis setelah hasil keluar.
- **Kanvas**: label node, mode beban/reaksi, diagram gaya internal (dari
  `AnalysisOut.summary`/`reactions` hanya yang tersedia; untuk gaya elemen
  ditampilkan sebagai belum tersedia bila solver tidak mengeluarkan gaya),
  zoom/pan 2D lebih kaya, ekspor PNG/SVG, kontrol pemutaran deformasi
  (putar/ulang skala, jeda, langkah) tanpa angka palsu.
- **Asisten**: panel tanya-jawab berbasis aturan dengan sitasi, problem
  guardrail, mode belajar menampilkan penjelasan tambahan.
- **Error boundary** global dengan pesan ramah dan tombol muat ulang.
- **CI aksesibilitas/visual**: skrip pemeriksaan statis (tanpa dependensi baru)
  untuk label/alt/heading, plus skrip CDP opsional yang terdokumentasi.

### C. Batasan yang diakui

- Diagram gaya internal elemen (momen/geser/aksial) tidak dapat dihitung dari
  respons saat ini; UI menandai "belum tersedia" sampai solver mengeluarkan
  gaya elemen. Mode beban/reaksi menggambar vektor dari beban input dan reaksi
  aktual.
- Antrean pekerjaan dan rate limit bersifat in-memory per proses; deployment
  multi-worker memerlukan Redis/DB (belum ditambahkan).
- Guardrail LLM tidak terhubung ke penyedia LLM eksternal; ia memvalidasi draf
  teks yang diberikan dan asisten utama tetap deterministik.
- Visual regression memakai tangkapan layar CDP lokal, bukan layanan SaaS.
- Cek awal SNI bukan pernyataan kepatuhan; edisi/pasal bertanda perlu
  konfirmasi.

## Kriteria selesai

- Tes unit/API backend untuk semua modul baru lulus, migrasi naik/turun lulus.
- Tes frontend (Vitest) dan build TypeScript lulus.
- Halaman baru terdaftar di router dan navigasi; teks berbahasa Indonesia.
- Tidak ada regresi pada 133 tes frontend dan 604+ tes backend sebelumnya.
- Dokumentasi fitur dan batasan diperbarui di README/catatan.
