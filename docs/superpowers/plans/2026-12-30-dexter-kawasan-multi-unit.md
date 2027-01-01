# Rencana Implementasi Kawasan Multi-Unit Dexter

> **For agentic workers:** Jalankan langsung (inline) sesuai persetujuan pengguna; ikuti TDD dan centang langkah saat selesai.

**Goal:** Menambah wadah kawasan milik pengguna yang menampung beberapa proyek unit bangunan tanpa mengubah alur proyek tunggal yang sudah ada.

**Architecture:** Tabel `kawasan` + kolom nullable `projects.kawasan_id`. Setiap unit tetap `ProjectRow` sehingga ruang kerja, RAB, laporan, analisis, dan ekspor/impor per unit bekerja seperti sebelumnya. Modul baru `assessment/kawasan.py`, `report/kawasan.py`, dan `api/kawasan.py` menangani validasi, agregat, dan endpoint kawasan; frontend menambah halaman `/kawasan` dan `/kawasan/:id`.

**Tech Stack:** FastAPI, SQLAlchemy, Alembic/SQLite, Pydantic, pytest, React + TypeScript + Vitest, tanpa dependensi baru.

**Spec:** `docs/superpowers/specs/2026-12-30-dexter-kawasan-multi-unit-design.md`

## Global Constraints

- Semua hasil tetap berlabel `perkiraan awal`; tidak ada angka/tanggal/kesimpulan tanah yang dikarang.
- Harga pada total kawasan wajib memakai harga contoh bawaan dan diberi peringatan eksplisit, bukan harga wilayah.
- Kawasan dan unit hanya milik pengguna yang masuk; pengguna lain mendapat 404, anonim 401.
- Unit kawasan harus proyek asli milik pengguna, bukan `is_demo`, tidak berada di kawasan lain, dan lokasinya sama dengan kawasan.
- Menghapus kawasan atau melepas unit tidak boleh menghapus proyek unit.
- Tanpa dependensi npm/Python baru; tidak mengubah `NAV_GROUPS` (tetap 3 grup) agar tes navigasi lama hijau.
- UI dan pesan kesalahan berbahasa Indonesia.

## Review Focus

- Upaya menempel proyek taman lain atau proyek yang sudah menjadi unit kawasan lain -> harus ditolak, bukan diam-diam dipindah.
- Mengubah lokasi kawasan saat unit sudah ada -> lokasi seluruh unit harus ikut berubah dan tetap konsisten.
- Impor JSON kawasan dengan lokasi unit berbeda atau data tidak valid -> seluruh impor ditolak sebelum ada baris tersimpan.
- Ekspor/impor kawasan dengan ruang kerja unit -> keputusan/checklist/parameter unit harus terbawa ke proyek baru.
- Akses tanpa sesi atau akun lain ke semua rute kawasan (termasuk ekspor, ringkasan, unit) -> 401/404, bukan data bocor.

---

### Task 1: Validasi kawasan + agregat laporan

**Files:**
- Create: `src/structcollapse/assessment/kawasan.py`
- Create: `src/structcollapse/report/kawasan.py`
- Test: `tests/test_kawasan_model.py`

**Interfaces:**
- Produces: `validate_kawasan(data: dict[str, object]) -> KawasanInput`; `KawasanInput(nama, jenis, alamat, provinsi, kabupaten, luas_tanah_m2, catatan)`; `hitung_ringkasan_kawasan(projects: Sequence[tuple[int, ProjectInput]]) -> RingkasanKawasan`; `buat_ringkasan_kawasan_markdown(kawasan: KawasanInput, projects: Sequence[tuple[int, ProjectInput]]) -> str`.

- [x] Tulis tes validasi (nama/jenis/wilayah wajib, luas opsional harus > 0 berhingga, trim, tolak karakter kontrol) dan tes agregat (total luas lantai = `luas_m2 x jumlah_lantai`, total RAB > 0, label perkiraan awal, peringatan harga contoh, markdown memuat disclaimer/data hilang).
- [x] Jalankan `pytest tests/test_kawasan_model.py -q` dan pastikan gagal karena modul belum ada.
- [x] Implementasikan modul validasi dan laporan; jalankan tes sampai hijau.

### Task 2: Skema, migrasi, dan penyimpanan kawasan

**Files:**
- Modify: `src/structcollapse/storage/models.py`
- Modify: `src/structcollapse/storage/db.py`
- Create: `migrations/versions/0004_kawasan.py`
- Modify: `tests/test_migrations.py`
- Test: `tests/test_kawasan_storage.py`

**Interfaces:**
- Produces: `KawasanRow`, `ProjectRow.kawasan_id`; `KawasanRecord`; `save_kawasan`, `get_kawasan`, `list_kawasan_by_user`, `update_kawasan` (propagasi provinsi/kabupaten ke unit), `delete_kawasan` (lepas unit), `list_projects_by_kawasan`, `set_project_kawasan`, `get_project_meta`, `list_projects_meta_by_user`, `save_project(..., kawasan_id=None)`.

- [x] Tulis tes migrasi naik/turun (`kawasan`, `projects.kawasan_id`) dan tes penyimpanan (CRUD, kepemilikan, unit dilepas saat kawasan dihapus, propagasi lokasi, data proyek lama tetap `kawasan_id=None`).
- [x] Jalankan tes dan pastikan gagal.
- [x] Implementasikan model, fungsi DB, migrasi `0004_kawasan` (head `0004_kawasan`, baseline lama mencakup `0003_backlog_lengkap`, upgrade ringan `kawasan_id`); jalankan tes sampai hijau.

### Task 2b: Skema, penyimpanan, dan validasi zona + koneksi

**Files:**
- Modify: `src/structcollapse/storage/models.py` (tambah `ZonaRow`, `ZonaKoneksiRow`, `ProjectRow.zona_id`)
- Modify: `src/structcollapse/storage/db.py` (fungsi zona & koneksi)
- Modify: `migrations/versions/0004_kawasan.py` (tambah tabel `zona`, `zona_koneksi`, kolom `projects.zona_id`)
- Modify: `src/structcollapse/assessment/kawasan.py` (`validate_zona`, `validate_zona_koneksi`, `JENIS_ZONA`)
- Modify: `src/structcollapse/report/kawasan.py` (agregat per zona + ringkasan zona)
- Modify: `tests/test_migrations.py`
- Test: `tests/test_kawasan_storage.py` (zona & koneksi), `tests/test_kawasan_model.py` (validasi zona)

**Interfaces:**
- Produces: `ZonaRow`, `ZonaKoneksiRow`, `ZonaRecord`, `ZonaKoneksiRecord`; `save_zona`, `get_zona`, `list_zona_by_kawasan`, `update_zona`, `delete_zona` (lepas unit dari zona), `set_project_zona`, `list_koneksi_by_kawasan`, `save_koneksi`, `delete_koneksi`; validasi `validate_zona`, `validate_zona_koneksi`; `hitung_ringkasan_per_zona`.

- [x] Tulis tes validasi zona (nama/jenis wajib, posisi 0–100, luas opsional > 0) dan tes koneksi (zona_a < zona_b, duplikat ditolak, jenis valid).
- [x] Tulis tes storage zona & koneksi (CRUD, kepemilikan, hapus zona melepas unit, hapus kawasan cascade zona+koneksi).
- [x] Jalankan tes dan pastikan gagal.
- [x] Implementasikan model, fungsi DB, perluasan migrasi, validasi, dan agregat per zona; jalankan tes sampai hijau.

### Task 2c: Peta skematis SVG kawasan

**Files:**
- Modify: `src/structcollapse/report/kawasan.py` (`gambar_peta_kawasan_svg`)
- Test: `tests/test_kawasan_model.py`

**Interfaces:**
- Produces: `gambar_peta_kawasan_svg(kawasan, zona, unit, koneksi) -> str` (SVG string).

- [x] Tulis tes SVG: mengandung `<svg`, label zona, titik unit, garis koneksi, simbol vegetasi, dan label "skematis".
- [x] Jalankan tes dan pastikan gagal.
- [x] Implementasikan generator SVG skematis (rect zona berdasarkan posisi_x/posisi_y, titik unit, polyline koneksi, simbol `<>`/lingkaran vegetasi); jalankan tes sampai hijau.

### Task 3: API kawasan + zona + koneksi + peta + perluasan respons proyek

**Files:**
- Create: `src/structcollapse/api/kawasan.py`
- Modify: `src/structcollapse/api/dexter.py`
- Modify: `src/structcollapse/api/app.py`
- Modify: `src/structcollapse/api/ratelimit.py`
- Test: `tests/test_api_kawasan.py`

**Interfaces:**
- Endpoints kawasan: `POST/GET /api/kawasan`, `GET/PUT/DELETE /api/kawasan/{id}`, `POST /api/kawasan/{id}/unit`, `POST/DELETE /api/kawasan/{id}/unit/{project_id}`, `GET /api/kawasan/{id}/ekspor`, `POST /api/kawasan/impor`, `GET /api/kawasan/{id}/ringkasan.md`.
- Endpoints zona: `POST/GET /api/kawasan/{id}/zona`, `GET/PUT/DELETE /api/kawasan/{id}/zona/{zona_id}`, `POST/DELETE /api/kawasan/{id}/zona/{zona_id}/unit/{project_id}`, `POST/GET/DELETE /api/kawasan/{id}/koneksi`.
- Endpoint peta: `GET /api/kawasan/{id}/peta.svg` (SVG).
- `ProjectOut`/`ProjectSummaryOut` mendapat field opsional `kawasan_id`, `kawasan_nama`, `zona_id`, `zona_nama`.

- [x] Tulis tes API kawasan (auth 401/404, CRUD, unit lokasi/propagasi, tempel/lepas, ekspor/impor + ruang kerja, ringkasan Markdown, batas unit) dan tes API zona+koneksi+peta (CRUD zona, koneksi zona_a<zona_b & duplikat, peta SVG mengandung `<svg` dan label skematis, kepemilikan 401/404, hapus kawasan cascade).
- [x] Jalankan tes dan pastikan gagal.
- [x] Implementasikan API, registrasi router, rate limit `kawasan`, field kawasan+zona pada respons proyek, dan endpoint peta SVG; jalankan tes sampai hijau.

### Task 4: Klien API + tipe + helper frontend (kawasan, zona, peta)

**Files:**
- Modify: `web/src/types.ts`
- Modify: `web/src/api.ts`
- Create: `web/src/kawasan.ts`
- Test: `web/src/kawasan.test.ts`, `web/src/apiKawasan.test.ts`

**Interfaces:**
- Fungsi API kawasan: `getKawasanList`, `getKawasan`, `postKawasan`, `putKawasan`, `deleteKawasan`, `postKawasanUnit`, `attachKawasanUnit`, `detachKawasanUnit`, `exportKawasan`, `importKawasan`.
- Fungsi API zona: `getZonaList`, `postZona`, `putZona`, `deleteZona`, `attachZonaUnit`, `detachZonaUnit`, `postKoneksi`, `getKoneksiList`, `deleteKoneksi`.
- Helper: `validateKawasanForm`, `validateZonaForm`, `labelJenisKawasan`, `labelJenisZona`, `JENIS_KAWASAN`, `JENIS_ZONA`.

- [x] Tulis tes helper validasi (kawasan + zona) dan tes klien API (URL/metode/body untuk kawasan, zona, koneksi).
- [x] Jalankan `npm test -- --run src/kawasan.test.ts src/apiKawasan.test.ts` dan pastikan gagal.
- [x] Implementasikan tipe, klien API, dan helper; jalankan tes sampai hijau.

### Task 5: Halaman kawasan + peta SVG + zona + integrasi navigasi/proyek

**Files:**
- Create: `web/src/pages/Kawasan.tsx`
- Create: `web/src/pages/KawasanDetail.tsx`
- Create: `web/src/components/PetaKawasan.tsx`
- Create: `web/src/styles/kawasan.css`
- Modify: `web/src/styles.css`
- Modify: `web/src/main.tsx`
- Modify: `web/src/pages/Layout.tsx`
- Modify: `web/src/commands.ts`
- Modify: `web/src/pages/ProjectForm.tsx`
- Modify: `web/src/pages/ProjectDetail.tsx`
- Test: `web/src/pages/kawasanPages.test.tsx`

**Interfaces:**
- Rute `/kawasan` dan `/kawasan/:id`; tautan header/footer/mobile; command palette "Kawasan multi-unit"; penanda kawasan/zona di daftar/detail proyek.
- `KawasanDetail` menampilkan peta SVG skematis (inline), daftar zona + form CRUD, daftar koneksi antarzona, ringkasan agregat per zona & total, dan aksi unit.

- [x] Tulis tes SSR halaman (ajakan masuk anonim, judul, form kawasan), tes rute di `main.tsx`, tes command palette, dan tes komponen peta (render `<svg` + label skematis).
- [x] Jalankan tes dan pastikan gagal.
- [x] Implementasikan halaman, komponen peta, CSS, rute, navigasi, penanda proyek; jalankan tes sampai hijau.

### Task 6: Verifikasi lengkap, dokumentasi, dan commit

**Files:**
- Modify: `README.md`
- Modify: plan ini (centang semua)

- [ ] Jalankan `pytest -q`, `ruff check`, `ruff format --check`, `mypy src`.
- [ ] Jalankan `cd web; npm test -- --run; npm run build; npm run a11y`.
- [ ] Perbarui README dengan fitur kawasan, batasan jujur, dan tautan spec/rencana.
- [ ] Commit bertahap logis di `main` dan laporkan hasil apa adanya.
