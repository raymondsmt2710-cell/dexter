# Dexter Kawasan Multi-Unit — Desain

Tanggal: 2026-12-30
Status: disetujui untuk dikerjakan (pengguna memilih "lakukan yang terbaik dan sebebasmu")

## Maksud dan alasan

Dexter saat ini memakai model **1 proyek = 1 bangunan**. Pengguna ingin dapat
merancang sebuah **kawasan/tapak** yang berisi beberapa unit bangunan, misalnya
lingkungan sekolah (ruang kelas, perpustakaan, kantin, musala) atau komplek
perumahan (beberapa unit rumah dengan tipe berbeda). Proses pengerjaan **setiap
unit harus sama** dengan alur proyek tunggal yang sudah ada: data bangunan,
ruang kerja, rekomendasi, analisis rangka, RAB, laporan, dan ekspor/impor.

## Tujuan

- Menyediakan wadah **Kawasan** milik pengguna yang menyimpan data tapak/lokasi
  bersama: nama, jenis kawasan, alamat, provinsi, kabupaten, luas tanah
  opsional, dan catatan.
- Kawasan menampung **beberapa unit bangunan**; setiap unit adalah proyek
  Dexter yang sudah ada sehingga seluruh alur 1 proyek = 1 bangunan tetap
  dipakai tanpa duplikasi logika.
- Unit dapat dibuat baru dari halaman kawasan, ditempel dari proyek milik
  pengguna yang sudah ada, atau dilepas kembali menjadi proyek mandiri tanpa
  menghapus datanya.
- Halaman kawasan menampilkan ringkasan agregat yang jujur: jumlah unit, total
  luas lantai (`luas_m2 x jumlah_lantai` per unit), dan total RAB perkiraan awal
  memakai harga contoh bawaan—dengan catatan eksplisit bahwa itu bukan harga
  wilayah kawasan.
- Kawasan dapat diekspor/diimpor sebagai JSON (data kawasan + unit + ruang
  kerja tiap unit) dan memiliki ringkasan Markdown.
- Integrasi navigasi tanpa mengubah grup navigasi inti (`Rencana`, `Hitung`,
  `Belajar`): tautan header/footer, halaman `/kawasan` dan `/kawasan/:id`,
  command palette, serta tautan balik di halaman proyek unit.

## Bukan tujuan

- Tidak membuat gambar denah tapak/2D/3D kawasan, perhitungan KDB/KLB, jalan,
  drainase, utilitas, pagar, atau RAB infrastruktur kawasan.
- Tidak mengubah alur analisis struktur, RAB, atau laporan per unit.
- Tidak membuat kawasan demo atau berbagi publik kawasan (tautan baca-saja dan
  ruang kerja tetap per unit).
- Tidak menambah dependensi npm/Python baru.

## Anti-tujuan (gagal jika terjadi)

- Menyalin/menulis ulang logika proyek untuk unit; unit harus tetap proyek asli.
- Mengarang luas tapak, jumlah lantai, atau harga wilayah.
- Menghapus proyek unit saat kawasan dihapus atau unit dilepas.
- Membocorkan kawasan/unit milik pengguna lain (harus 401/404).
- Menghitung total kawasan dengan harga yang diklaim sebagai harga nyata tanpa
  sumber atau tanpa label perkiraan awal.

## Batasan

- Stack tetap: FastAPI + SQLAlchemy + Alembic (SQLite), React + TypeScript +
  Vitest, tanpa dependensi baru.
- Semua data kawasan wajib milik pengguna yang masuk; proyek anonim Fase 1 tidak
  dapat dimasukkan ke kawasan.
- Lokasi unit (provinsi/kabupaten) mengikuti lokasi kawasan. Saat kawasan
  dipindah lokasi, seluruh unit di dalamnya ikut diperbarui; unit yang
  ditempel dengan lokasi berbeda ditolak.
- Proyek bertanda data contoh (`is_demo`) tidak dapat dijadikan unit kawasan
  dan tidak muncul di daftar pilihan.
- Data minimum yang belum ada (denah tapak, jarak antarbangunan, data tanah per
  unit, fasilitas bersama) ditampilkan sebagai data hilang, bukan diasumsikan.

## Pendekatan yang dipertimbangkan

1. **Kawasan sebagai wadah proyek-proyek unit (dipilih)**
   Menambah tabel `kawasan` dan kolom nullable `projects.kawasan_id`. Setiap
   unit tetap `ProjectRow`; semua endpoint proyek, ruang kerja, RAB, laporan,
   analisis, dan ekspor/impor per unit bekerja tanpa perubahan kontrak.
   Perubahan terpusat pada modul kawasan baru + kolom relasi. Risiko regresi
   rendah dan sesuai dengan "proses pengerjaannya sama".

2. **Satu proyek berisi banyak unit bangunan**
   Mengubah arti proyek menjadi kawasan dan memindahkan seluruh endpoint ke
   tingkat unit. Lebih menyatu, tetapi mewajibkan migrasi dan refactor besar
   pada semua halaman/endpoint yang sudah teruji; risiko regresi tinggi.

3. **Template tipe bangunan × kuantitas**
   Satu tipe unit dikalikan jumlahnya. Sederhana untuk perumahan berulang, tetapi
   tidak mewakili sekolah dengan bangunan berbeda dan tidak memberi ruang kerja,
   analisis, atau laporan per unit.

## Keputusan desain

### Model data

Tabel baru `kawasan`:
- `id` (PK), `user_id` (FK users, wajib, index)
- `nama` (wajib, maks 200), `jenis` (salah satu `sekolah`, `perumahan`,
  `campuran`, `lainnya`)
- `alamat` (opsional, maks 300), `provinsi`, `kabupaten` (wajib, maks 120)
- `luas_tanah_m2` (opsional, harus berhingga > 0 bila diisi)
- `catatan` (opsional, maks 2000)
- `dibuat_pada`, `diperbarui_pada`

Kolom baru `projects.kawasan_id` (nullable FK `kawasan.id`, index). Proyek
lama otomatis `NULL` (proyek mandiri). Unit tidak punya tabel relasi terpisah;
relasi langsung ini cukup karena satu proyek hanya boleh berada di satu kawasan.

Validasi kawasan berada di `assessment/kawasan.py` (`validate_kawasan`) dengan
aturan teks/angka yang sama ketatnya dengan `validate_project` (tolak karakter
kontrol, batas panjang, angka berhingga).

### API (`api/kawasan.py`)

Semua endpoint kawasan wajib login (`401`), hanya pemilik (`404` untuk id
pengguna lain), dan mengikuti pola galat aman yang sudah ada.

- `POST /api/kawasan` — buat kawasan; rate limit aksi `kawasan`.
- `GET /api/kawasan` — daftar kawasan milik pengguna + ringkasan agregat.
- `GET /api/kawasan/{id}` — detail kawasan + daftar unit + total agregat.
- `PUT /api/kawasan/{id}` — ubah data kawasan; propagasi provinsi/kabupaten ke
  seluruh unit.
- `DELETE /api/kawasan/{id}` — lepas semua unit lalu hapus kawasan; proyek unit
  tetap ada sebagai proyek mandiri.
- `POST /api/kawasan/{id}/unit` — buat proyek unit baru dengan validasi
  `validate_project` yang sama; lokasi wajib sama dengan kawasan; batas 200
  unit per kawasan.
- `POST /api/kawasan/{id}/unit/{project_id}` — tempel proyek mandiri milik
  pengguna; tolak data contoh, proyek yang sudah di kawasan lain, dan lokasi
  berbeda.
- `DELETE /api/kawasan/{id}/unit/{project_id}` — lepas unit dari kawasan;
  proyek tetap ada.
- `GET /api/kawasan/{id}/ekspor` — JSON `dexter-kawasan` versi 1 berisi data
  kawasan, unit (`proyek` + `ruang_kerja`), dan `diekspor_pada`.
- `POST /api/kawasan/impor` — impor JSON kawasan sebagai kawasan + unit +
  ruang kerja baru milik pengguna; validasi semua dulu sebelum menyimpan;
  rate limit aksi `impor`.
- `GET /api/kawasan/{id}/ringkasan.md` — ringkasan Markdown kawasan (data
  tapak, tabel unit, total, data hilang, disclaimer).

Perluasan respons proyek yang kompatibel:
- `ProjectOut` dan `ProjectSummaryOut` mendapat field opsional
  `kawasan_id: int | None`, `kawasan_nama: str | None` (default `None`).
- `GET /api/proyek` tetap mengembalikan proyek milik pengguna (termasuk unit
  kawasan) dengan informasi kawasan.

Ringkasan agregat kawasan memakai fungsi murni di `report/kawasan.py`:
- `luas_total_m2` unit = `luas_m2 x jumlah_lantai`.
- `perkiraan_rab` unit = estimasi material (`estimate_material`) dikali harga
  contoh bawaan (`DEFAULT_PRICES`) melalui `susun_rab`; dijumlahkan ke total
  kawasan.
- Respons menyertakan `label: "perkiraan awal"`, `disclaimer`, dan
  `peringatan`/`catatan` bahwa RAB memakai harga contoh bawaan, bukan harga
  wilayah; pengguna harus membuka RAB tiap unit untuk harga daerah.
- Tidak menghitung KDB/KLB, ketapakan, atau biaya infrastruktur.

### Frontend

- `/kawasan` (`pages/Kawasan.tsx`): daftar kawasan + form buat kawasan (nama,
  jenis, provinsi, kabupaten, alamat, luas tanah opsional, catatan) untuk
  pengguna masuk; ajakan masuk bila anonim. Ringkasan tiap kartu: jenis,
  lokasi, jumlah unit, total luas lantai, perkiraan RAB contoh.
- `/kawasan/:id` (`pages/KawasanDetail.tsx`): data tapak, tombol ubah data,
  ringkasan agregat + peringatan harga contoh, tabel unit dengan tautan ke
  halaman proyek unit dan aksi lepas, form tambah unit baru (field sama dengan
  form proyek, lokasi dikunci ke kawasan, divalidasi `validateProjectForm`),
  pilihan tempel proyek mandiri yang lokasinya sama, tombol unduh ringkasan
  Markdown, ekspor JSON, impor kawasan (file JSON), dan hapus kawasan dengan
  konfirmasi yang menjelaskan unit tidak dihapus.
- `ProjectDetail`: bila `kawasan_id` ada, tampilkan tautan "Bagian dari kawasan
  {nama}" ke `/kawasan/{id}`.
- `ProjectForm`: daftar proyek menampilkan penanda kawasan bila ada; tautan ke
  `/kawasan`.
- Navigasi: tautan header/footer ke `/kawasan`, command palette item
  "Kawasan multi-unit" dengan kata kunci sekolah, komplek, perumahan, unit.
  `NAV_GROUPS` tidak diubah agar tes navigasi lama tetap hijau.
- Semua halaman memakai `PageHeader`, label form, tombol `type`, serta teks
  bahasa Indonesia sederhana; tetap ramah a11y check statis.

### Migrasi dan kompatibilitas data

- Migrasi Alembic `0004_kawasan`: buat tabel `kawasan`, tambah kolom/index
  `projects.kawasan_id`; downgrade menghapus kolom/index lalu tabel.
- `storage/db.py`: `_ALEMBIC_HEAD = "0004_kawasan"`, `_REVISI_APP_LAMA`
  mencakup `0003_backlog_lengkap`, dan upgrade ringan `init_db` menambah kolom
  `projects.kawasan_id` bila database lama dibuat tanpa migrasi. `create_all`
  membuat tabel `kawasan` baru.
- Proyek lama tetap berjalan sebagai proyek mandiri; ekspor/impor proyek
  tunggal tidak berubah dan hasil impor menjadi proyek mandiri.

### Keamanan dan integritas

- Semua operasi kawasan memeriksa kepemilikan; proyek yang ditempel wajib milik
  pengguna, bukan demo, dan belum berada di kawasan lain.
- Rate limit aksi `kawasan` dan `impor` ditambahkan ke konfigurasi yang ada.
- Total kawasan selalu berlabel perkiraan awal dan harga contoh; tidak ada
  angka wilayah yang dikarang.
- Test backend: validasi, CRUD, kepemilikan 401/404, buat/tempel/lepas unit,
  alur unit (workspace/RAB/laporan tetap jalan), propagasi lokasi, ekspor/impor,
  ringkasan Markdown, migrasi naik/turun, dan data demo ditolak.
- Test frontend: helper API kawasan, halaman `/kawasan` dan `/kawasan/:id`
  (SSR), command palette, dan penanda kawasan di proyek.

## Addendum: Zona kawasan dan peta skematis 2D (perluasan terpadu)

Setelah desain awal disetujui, permintaan selanjutnya memperluas kawasan menjadi
**lingkungan terpadu** yang menampung berbagai jenis bangunan/fasilitas dengan
fungsi berbeda. Perluasan ini tetap di dalam batas stack Dexter (data terstruktur
+ peta skematis 2D SVG); render 3D kota realistis secara eksplisit **bukan
tujuan** karena di luar kemampuan stack/agent dan memerlukan tool ekstual
(CityEngine/Unreal/SketchUp) yang dijalankan pengguna sendiri.

### Tujuan tambahan

- Menyediakan **zona** di dalam kawasan untuk mengelompokkan unit berdasarkan
  fungsi: `pendidikan`, `permukiman`, `komersial`, `pelayanan`, `rekreasi`,
  `infrastruktur`.
- Setiap zona menampung nol atau beberapa unit bangunan (proyek) dan menyimpan
  metadata sendiri (nama, jenis, luas zona opsional, catatan, posisi skematis).
- Menyediakan **konektivitas antarzona** sebagai data adjacency sederhana
  (daftar pasangan zona yang berbatasan/terhubung) untuk menunjang peta
  skematis dan narasi tata ruang.
- Menampilkan **peta skematis 2D SVG** sebuah kawasan: blok zona (rect
  berlabel), titik unit dalam zona, garis koneksi antarzona, dan simbol
  vegetasi/ruang terbuka. Peta **skematis**, bukan denah to-scale atau GIS.
- Ringkasan kawasan diperluas menampilkan pembagian per zona (jumlah unit,
  luas lantai, perkiraan RAB per zona) selain total keseluruhan.

### Bukan tujuan tambahan

- Render 3D kota, vegetasi realistis, aktivitas manusia, atau elevasi.
- Perhitungan KDB/KLB, routing jalan nyata, drainase, atau utilitas tapak.
- Impor peta dari GIS/shapefile; posisi zona hanya skematis 0–100.

### Model data tambahan

Tabel baru `zona`:
- `id` (PK), `kawasan_id` (FK `kawasan.id`, wajib, index, ON DELETE CASCADE)
- `user_id` (FK `users.id`, wajib, index) — denormalisasi untuk query cepat
  dan penegakan kepemilikan tanpa join tambahan
- `nama` (wajib, maks 200), `jenis` (salah satu 6 jenis di atas)
- `luas_m2` (opsional, berhingga > 0 bila diisi)
- `posisi_x` (opsional, 0.0–100.0), `posisi_y` (opsional, 0.0–100.0) —
  koordinat skematis untuk peta SVG; `None` bila belum ditentukan
- `catatan` (opsional, maks 2000)
- `dibuat_pada`, `diperbarui_pada`

Kolom baru `projects.zona_id` (nullable FK `zona.id`, index). Unit tetap
proyek; zona opsional. Satu unit hanya boleh di satu zona dalam satu kawasan.

Tabel baru `zona_koneksi` (adjacency antarzona dalam satu kawasan):
- `id` (PK), `kawasan_id` (FK, index), `user_id` (FK, index)
- `zona_a` (FK `zona.id`, wajib), `zona_b` (FK `zona.id`, wajib)
- `jenis` (`jalan_utama` | `jalan_lingkungan` | `pedestrian` | `jalur_hijau`)
- `catatan` (maks 500)
- Constraint: `zona_a < zona_b` (id) agar tidak dobel; unique `(zona_a, zona_b)`.

Validasi zona di `assessment/kawasan.py` (`validate_zona`,
`validate_zona_koneksi`) dengan aturan ketat yang sama (karakter kontrol,
batas panjang, jenis valid, posisi 0–100 bila diisi).

### API tambahan (dalam `api/kawasan.py`)

- `POST /api/kawasan/{id}/zona` — buat zona; `GET /api/kawasan/{id}/zona` —
  daftar zona + ringkasan per zona.
- `GET/PUT/DELETE /api/kawasan/{id}/zona/{zona_id}` — CRUD zona.
- `POST /api/kawasan/{id}/zona/{zona_id}/unit/{project_id}` — tempel unit
  proyek ke zona (proyek harus unit kawasan tersebut); `DELETE` lepas dari
  zona (proyek tetap unit kawasan).
- `POST /api/kawasan/{id}/koneksi`, `GET`, `DELETE /api/kawasan/{id}/koneksi/{kid}` —
  kelola adjacency antarzona.
- `GET /api/kawasan/{id}/peta.svg` — SVG skematis kawasan (zona, unit,
  koneksi, simbol vegetasi/ruang terbuka); `Content-Type: image/svg+xml`.
- Respons `KawasanOut` dan `KawasanSummaryOut` menyertakan daftar zona
  ringkas (`id`, `nama`, `jenis`, `jumlah_unit`).

### Frontend tambahan

- `KawasanDetail` menambah: peta SVG skematis (inline atau `<img>`),
  daftar zona dengan form tambah/edit/hapus zona, daftar koneksi antarzona,
  pindah unit antarzona/lepas zona.
- `Kawasan` (daftar) menampilkan jumlah zona per kawasan.
- Tetap memakai kelas CSS/token yang ada (`panel`, `dexter-table`,
  `status-pill`); CSS zona baru di `web/src/styles/kawasan.css`.

### Integritas tambahan

- Zona dan koneksi wajib milik pengguna yang masuk; akses silang → 401/404.
- Menghapus kawasan cascade menghapus zona & koneksi; unit tetap ada
  sebagai proyek mandiri (zona_id diset NULL).
- Peta SVG selalu berlabel "skematis, bukan denah to-scale".
- Total per zona menggunakan harga contoh bawaan + peringatan eksplisit,
  sama seperti total kawasan.

## Yang diserahkan ke pelaksana

- Penamaan field/endpoint di atas boleh disesuaikan kecil selama kontrak UI
  dan tes tetap konsisten.
- Tampilan tabel/form mengikuti token dan kelas CSS yang sudah ada
  (`panel`, `dexter-form`, `dexter-table`, `status-pill`, `workspace-*`),
  tanpa dependensi baru.
- Dokumentasi README diperbarui dengan fitur dan batasan kawasan.
