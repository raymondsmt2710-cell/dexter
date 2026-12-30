# Rencana Implementasi Backlog Lengkap Dexter

Tanggal: 2026-12-30
Spec: `docs/superpowers/specs/2026-12-30-dexter-backlog-lengkap-design.md`

## Prinsip eksekusi

- Tes ditulis bersamaan dengan modul baru (TDD untuk logika rawan: validasi,
  keamanan, perhitungan).
- Backend lebih dulu (skema + API), lalu klien API/tipe frontend, lalu UI.
- Setiap tahap diverifikasi dengan pytest/ruff/mypy dan vitest/build.
- Tidak menambah dependensi npm baru; backend memakai FastAPI/SQLAlchemy/
  openpyxl/reportlab yang sudah ada.

## Daftar tugas

### 1. Fondasi backend
- [x] Tes untuk `standards/precheck.py`, `estimate/uncertainty.py`,
      `geotech/soil_import.py` (sudah ada implementasi).
- [x] `estimate/price_import.py`: parser CSV/XLSX harga + validasi.
- [x] `report/summary.py`: ringkasan keputusan + lembar diskusi insinyur.
- [x] `assistant/rules.py`: tanya-jawab berbasis aturan + guardrail.
- [x] `api/ratelimit.py`: pembatas laju in-memory + header keamanan.

### 2. Skema & migrasi
- [x] Model ORM: workspace state, revisi, share link, batch/entri harga.
- [x] Migrasi Alembic `0003_backlog_lengkap` + pembaruan cap baseline.
- [x] Fungsi `storage/db.py` untuk workspace, revisi, share, harga.
- [x] Tes migrasi dan operasi penyimpanan.

### 3. API baru
- [x] `api/workspace.py`: ruang kerja, revisi, pulihkan, share, ekspor/impor,
      ringkasan, diskusi.
- [x] `api/harga.py`: impor/riwayat harga, skenario & sensitivitas RAB,
      precheck SNI, impor tanah, perluasan `/api/rab`.
- [x] `api/assistant.py`: asisten aturan + guardrail.
- [x] `api/jobs.py`: antrean analisis nyata + progress.
- [x] Registrasi router, rate limit, header keamanan, init di `app.py`.
- [x] Tes API end-to-end (auth, isolasi, 401/404, validasi 422).

### 4. Frontend — fondasi
- [x] `types.ts` + `api.ts` untuk semua kontrak baru.
- [x] `preferences.tsx` (ukuran teks, kontras, kurangi gerak, mode belajar).
- [x] `ErrorBoundary.tsx`, `CommandPalette.tsx`, `Glossary`/halaman.
- [x] `MissingDataPanel.tsx`, `LearningNote.tsx`, `GlossaryTerm.tsx`.
- [x] Router, navigasi, Layout: command palette, preferensi, error boundary,
      mode lapangan lanjutan.
- [x] Tes Vitest untuk helper murni (pencarian command, glosarium,
      preferensi tersimpan, guardrail API client, formatter).

### 5. Frontend — halaman
- [x] `/alur`: alur proyek terpadu + panel data hilang.
- [x] `/glosarium`: daftar istilah + pencarian.
- [x] `/preferensi` atau panel preferensi.
- [x] `ProjectDetail`: panel ruang kerja (keputusan, checklist, revisi,
      share, ekspor/impor, ringkasan, diskusi).
- [x] `Rekomendasi`: keputusan tersimpan ke server bila proyek dipilih.
- [x] `Rab`: impor harga, riwayat, rentang, eskalasi, peringatan, skenario,
      sensitivitas.
- [x] `Tanah`: impor data tanah + kurva kedalaman.
- [x] `App` (analisis): precheck SNI, antrean job + progress, asisten tanya,
      mode belajar, panel data hilang, persistensi simpul/parameter.
- [x] `FrameViewer`: label node, mode beban/reaksi, ekspor PNG/SVG, zoom/pan
      2D, kontrol pemutaran deformasi, gaya internal (jujur bila belum ada).
- [x] `Report`: tombol ringkasan/diskusi/ekspor/impor proyek.
- [x] `AssistantPanel`: keputusan dapat disimpan ke proyek, tautan glosarium.
- [x] CSS untuk semua komponen baru + mode lapangan lanjutan.

### 6. Kualitas & dokumentasi
- [x] Skrip a11y statis + CI workflow GitHub Actions (vitest, build, a11y).
- [x] Jalankan pytest lengkap, ruff, mypy; vitest, build.
- [x] Uji browser CDP untuk halaman baru + tangkapan layar.
- [x] Perbarui README dan catatan fitur/batasan.
- [x] Commit bertahap dan laporan akhir jujur.
