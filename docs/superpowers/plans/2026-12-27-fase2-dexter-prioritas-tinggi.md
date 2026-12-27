# Fase 2 Dexter â€” Prioritas Tinggi Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans (native) or superpowers:subagent-driven-development. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Menyelesaikan Fase 2 Dexter: akun pengguna + penyimpanan proyek per pengguna, kalkulator material, RAB per daerah dengan harga yang bisa diubah dan berjejak, laporan PDF & Excel, serta panduan bergambar.

**Architecture:** Domain murni di `src/structcollapse/{auth,material,estimate,report}`; API FastAPI di `src/structcollapse/api`; penyimpanan SQLAlchemy + SQLite dengan Alembic; frontend React/Vite di `web/src`.

**Tech Stack:** Python 3.10â€“3.13, FastAPI, SQLAlchemy 2, Alembic, bcrypt, itsdangerous (Starlette SessionMiddleware), ReportLab, openpyxl, React 19, React Router, TypeScript, Vitest.

**Spec:** `RENCANA.md` (Fase 2, Keputusan #2/#3/#4) dan `docs/PHASE1_DEXTER_LIMITATIONS.md`.

## Global Constraints

- Semua hasil berlabel **"perkiraan awal"**; setiap perhitungan menampilkan **rumus, asumsi, satuan**.
- Harga satuan wajib punya **wilayah, sumber, tanggal**; tidak ada harga tanpa jejak asal.
- Edisi SNI belum terverifikasi: **jangan** menampilkan angka/pasal standar; tulis `perlu dikonfirmasi`.
- Tidak ada kunci rahasia di kode: `DEXTER_SECRET_KEY` dari env (fallback acak per proses hanya untuk dev, didokumentasikan).
- Pesan error berbahasa Indonesia, huruf awal kecil bila diuji `match=` case-sensitive.
- Ruff: line-length 100, target py312; `timezone.utc` + `# noqa: UP017` (kompatibel Python 3.10); mypy strict.
- Satu perubahan logis per commit di branch `phase2-dexter`.

## Review Focus

- Input angka negatif/nol/NaN pada kalkulator, RAB, dan form auth â†’ ditolak 422/validasi, tidak menghasilkan angka aneh.
- Akses proyek milik pengguna lain / tanpa login â†’ tidak membocorkan data (401/404).
- Harga tanpa wilayah/sumber/tanggal lewat API langsung â†’ ditolak 422.
- Path traversal / slug asing pada gambar panduan dan rute laporan â†’ aman (404/fallback statis).
- Sesi cookie setelah login/logout/daftar ulang email â†’ perilaku konsisten (409 duplikat, cookie dibersihkan saat keluar).

## Interfaces

- `storage.db`: `create_user(engine, *, email, nama, password_hash, peran="pengguna") -> int`, `get_user_by_email(engine, email) -> UserRecord | None`, `get_user_by_id(engine, user_id) -> UserRecord | None`, `save_project(engine, project, user_id=None) -> int`, `get_project_with_owner(engine, project_id) -> tuple[ProjectInput, int | None] | None`, `list_projects_by_user(engine, user_id) -> list[tuple[int, ProjectInput]]`, `UserRecord(id, email, nama, peran, password_hash)`.
- `auth.security`: `normalisasi_email(email) -> str`, `validasi_kata_sandi(password) -> str`, `validasi_nama(nama) -> str`, `hash_password(password) -> str`, `verify_password(password, hashed) -> bool`.
- `api/auth.py`: router `/api/auth` dengan `POST /daftar` (201), `POST /masuk` (200), `POST /keluar` (200 `{ok}`), `GET /saya` (200 `{user: UserOut | null}`).
- `dexter.py`: tambah `GET /api/proyek` (daftar milik user, 401 bila anonim), `GET /api/proyek/{id}` cek kepemilikan, `POST /api/kalkulator`, `POST /api/rab`, `GET /api/proyek/{id}/laporan.pdf`, `GET /api/proyek/{id}/laporan.xlsx`.
- `material.calculator`: `hitung_volume_kolom`, `hitung_volume_balok`, `hitung_volume_pelat`, `hitung_volume_pondasi`, `hitung_volume_sloof`, `hitung_berat_besi`, `hitung_jumlah_bata`, `hitung_mortar` â†’ `list[EstimateLine]`/`EstimateLine`.
- `estimate.rab`: `RabLine`, `susun_rab(lines, prices) -> tuple[list[RabLine], float]`.
- `report.laporan`: `buat_laporan_pdf(...) -> bytes`, `buat_laporan_excel(...) -> bytes`.
- `guide.content.GuideArticle` + `api.dexter.GuideOut`: tambah `gambar_url: str` (`/panduan/<slug>.svg`).

---

### Task 1: Penyimpanan akun, kepemilikan proyek, dan dependensi

**Files:** Modify `pyproject.toml`, `src/structcollapse/storage/models.py`, `src/structcollapse/storage/db.py`; Test `tests/test_storage.py`.

- [x] Tulis tes: `create_user`/`get_user_by_email`/`get_user_by_id`; `save_project(..., user_id=...)` + `get_project_with_owner` + `list_projects_by_user`; `init_db` menambah kolom `user_id` pada tabel `projects` lama (skema Fase 1 tanpa kolom).
- [x] Jalankan tes â†’ gagal.
- [x] Implementasi `UserRow`, `ProjectRow.user_id` nullable FK, fungsi storage, dan upgrade kolom legacy di `init_db`.
- [x] Tambah extra `dexter` di `pyproject.toml` (fastapi, uvicorn, sqlalchemy, alembic, bcrypt, itsdangerous, reportlab, openpyxl).
- [x] Jalankan seluruh tes Python â†’ hijau; commit.

### Task 2: Autentikasi & kepemilikan proyek di API

**Files:** Create `src/structcollapse/auth/{__init__,security}.py`, `src/structcollapse/api/auth.py`; Modify `src/structcollapse/api/{app,dexter}.py`; Test `tests/test_auth.py`, `tests/test_api_dexter.py`.

- [x] Tulis tes: validasi registrasi (email, password min 8, nama), duplikat email 409, login salah 401, login benar + `/api/auth/saya`, logout menghapus sesi; proyek milik user: daftar hanya miliknya, user lain 404, anonim 401; proyek anonim lama tetap bisa dibaca.
- [x] Jalankan â†’ gagal.
- [x] Implementasi `auth/security.py` (bcrypt), `api/auth.py`, SessionMiddleware di `create_app(secret_key=...)` (env `DEXTER_SECRET_KEY`, fallback `secrets.token_urlsafe(32)`), `ProjectSummaryOut`, `GET /api/proyek`, cek kepemilikan di `GET /api/proyek/{id}`.
- [x] Seluruh tes Python hijau; commit.

### Task 3: Kalkulator material (domain + API)

**Files:** Create `src/structcollapse/material/{__init__,calculator}.py`; Modify `src/structcollapse/api/dexter.py`; Test `tests/test_material_calculator.py`.

- [x] Tulis tes hitungan manual: beton kolom/balok/pelat/pondasi/sloof (`V = b x h x L x n`, dst.), besi (`d^2/162 x L x n`), bata (`luas / ((p+nat) x (t+nat))`), mortar (semen kg & pasir mÂ³ dengan faktor kembang), validasi nilai <= 0 ditolak; API `POST /api/kalkulator` sukses + 422 untuk input tidak valid/kosong.
- [x] Jalankan â†’ gagal.
- [x] Implementasi fungsi kalkulator + endpoint `POST /api/kalkulator` (respons `EstimateOut` dengan rumus/asumsi/satuan).
- [x] Seluruh tes Python hijau; commit.

### Task 4: RAB per daerah (domain + API)

**Files:** Create `src/structcollapse/estimate/rab.py`; Modify `src/structcollapse/api/dexter.py`; Test `tests/test_rab.py`.

- [x] Tulis tes: subtotal = volume x harga, total = jumlah subtotal; harga tanpa wilayah/sumber/tanggal ditolak 422; material tanpa harga ditolak 422; default prices dipakai bila `prices` tidak dikirim dan jejak `Contoh`/sumber/tanggal ada di respons; baris memuat rumus & asumsi; API `POST /api/rab`.
- [x] Jalankan â†’ gagal.
- [x] Implementasi `RabLine`, `susun_rab`, skema `PriceIn`/`RabIn`/`RabOut`, endpoint `POST /api/rab` (validasi via `validate_price`).
- [x] Seluruh tes Python hijau; commit.

### Task 5: Laporan PDF dan Excel

**Files:** Create `src/structcollapse/report/{__init__,laporan}.py`; Modify `src/structcollapse/api/dexter.py`; Test `tests/test_report.py`.

- [x] Tulis tes: `buat_laporan_pdf` menghasilkan bytes berawalan `%PDF-` dan memuat disclaimer; `buat_laporan_excel` dapat dibuka openpyxl dan memuat nama proyek, "perkiraan awal", total, jejak harga (wilayah/sumber/tanggal), rumus; endpoint PDF/XLSX 200 + content-type + content-disposition, 404 proyek tidak ada, 401/404 sesuai kepemilikan.
- [x] Jalankan â†’ gagal.
- [x] Implementasi builder ReportLab + openpyxl dan endpoint `GET /api/proyek/{id}/laporan.pdf` / `.xlsx` dengan akses yang sama seperti `GET /api/proyek/{id}`.
- [x] Seluruh tes Python hijau; commit.

### Task 6: Migrasi Alembic

**Files:** Create `alembic.ini`, `migrations/env.py`, `migrations/script.py.mako`, `migrations/versions/0001_dexter_awal.py`; Test `tests/test_migrations.py`.

- [x] Tulis tes: `alembic upgrade head` pada SQLite kosong membuat tabel `users` dan `projects` dengan kolom `user_id`; `downgrade base` menghapus keduanya.
- [x] Jalankan â†’ gagal.
- [x] Implementasi konfigurasi Alembic yang membaca `DEXTER_DATABASE_URL` atau URL dari config; revisi awal sesuai model ORM.
- [x] Seluruh tes Python hijau; commit.

### Task 7: Gambar panduan (SVG statis + API)

**Files:** Create `web/public/panduan/{pondasi,sloof,kolom,balok,pelat,atap}.svg`; Modify `src/structcollapse/guide/content.py`, `src/structcollapse/api/dexter.py`, `web/src/types.ts`, `web/src/pages/GuideDetail.tsx`, `web/src/styles.css`; Test `tests/test_guide.py`.

- [x] Tulis tes: setiap artikel `GuideArticle` punya `gambar_url == f"/panduan/{slug}.svg"`; file SVG ada di `web/public/panduan` dan berisi `<svg`; API detail memuat `gambar_url`; tes gagal dulu.
- [x] Buat 6 diagram SVG sederhana berlabel komponen; tambah field `gambar_url` di dataclass + `GuideOut`; tampilkan `<img>` di `GuideDetail`.
- [x] Seluruh tes Python hijau; `npm test`/`npm run build`; commit.

### Task 8: Frontend akun & proyek per pengguna

**Files:** Modify `web/src/api.ts`, `web/src/types.ts`, `web/src/main.tsx`, `web/src/pages/Layout.tsx`, `web/src/pages/ProjectForm.tsx`, `web/src/styles.css`; Create `web/src/auth.tsx`, `web/src/authValidation.ts`, `web/src/authValidation.test.ts`, `web/src/pages/Login.tsx`, `web/src/pages/Register.tsx`; Test `web/src/authValidation.test.ts`.

- [x] Tulis tes vitest validasi email/kata sandi/nama (merah dulu).
- [x] Implementasi validasi + `api.ts` (credentials include, auth endpoints, `getProjects`), `AuthProvider`, halaman `/masuk` & `/daftar`, nav auth + tombol keluar, daftar "Proyek saya" di `/proyek` saat login, CSS.
- [x] Vitest + build hijau; commit.

### Task 9: Frontend kalkulator material

**Files:** Modify `web/src/api.ts`, `web/src/types.ts`, `web/src/main.tsx`, `web/src/pages/Layout.tsx`, `web/src/styles.css`; Create `web/src/pages/Calculator.tsx`.

- [x] Implementasi halaman `/kalkulator` dengan form kelompok beton (kolom, balok, pelat, pondasi, sloof), besi, bata, mortar; kirim `POST /api/kalkulator`; tampilkan tabel hasil dengan volume/satuan/rumus/asumsi dan disclaimer "perkiraan awal".
- [x] `npm run build` hijau; commit.

### Task 10: Frontend RAB, laporan, dan tautan proyek

**Files:** Modify `web/src/api.ts`, `web/src/types.ts`, `web/src/main.tsx`, `web/src/pages/Layout.tsx`, `web/src/pages/ProjectDetail.tsx`, `web/src/styles.css`; Create `web/src/pages/Rab.tsx`, `web/src/pages/Report.tsx`, `web/src/format.ts`, `web/src/format.test.ts`, `web/src/rabForm.ts`, `web/src/rabForm.test.ts`.

- [x] Tulis tes vitest format rupiah & validasi baris harga (wilayah/sumber/tanggal wajib, harga > 0) â†’ merah dulu.
- [x] Implementasi `/rab` (form luas/lantai + tabel harga editable, prefill proyek via `?proyek=`), `/laporan` (input/daftar proyek + unduh PDF/Excel), tautan di `/proyek/:id`, nav, CSS responsif.
- [x] Vitest + build hijau; commit.

### Task 11: Dokumentasi, batasan, dan verifikasi akhir Fase 2

**Files:** Modify `README.md`, `docs/ROADMAP.md`, `.env.example`; Create `docs/PHASE2_DEXTER_LIMITATIONS.md`.

- [x] Perbarui instalasi (`pip install -e ".[solver,dev,dexter]"`), rute/endpoint Fase 2, env `DEXTER_SECRET_KEY`/`DEXTER_DATABASE_URL`, alembic; catat batasan (harga belum tersimpan per wilayah, belum panduan gambar interaktif, belum lupa kata sandi, dll.).
- [x] Jalankan seluruh verifikasi: pytest, mypy, ruff check, ruff format --check, npm test, npm run build.
- [x] Review akhir branch oleh subagent reviewer; perbaiki temuan Critical/Important dengan TDD; catat minor; commit.

---

## Catatan keputusan (rulings pra-implementasi)

- **bcrypt langsung (bukan passlib)** â€” passlib 1.7 belum kompatibel dengan bcrypt 4+/5+; lebih aman memakai modul `bcrypt` resmi. Sesi memakai `SessionMiddleware` Starlette (itsdangerous).
- **Proyek anonim Fase 1 tetap jalan** â€” `user_id` nullable; proyek ber-`user_id` hanya untuk pemiliknya; proyek lama tanpa pemilik tetap dapat dibaca lewat ID agar tes/Fase 1 tidak rusak.
- **Harga default berwilayah "Contoh"** â€” tidak pernah diberi label wilayah pengguna secara otomatis; pengguna mengubah sendiri wilayah/sumber/tanggal/harga.
- **Migrasi DB lama** â€” `init_db` menambahkan kolom `user_id` bila tabel `projects` Fase 1 sudah ada; Alembic tersedia untuk DB baru.
