# Dexter Ruang Kerja Konstruksi (Tahap 1) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Mengubah frontend Dexter menjadi ruang kerja konstruksi bergaya gambar kerja dengan kanvas di tengah, tahap/lapisan di kiri, asisten di kanan, anggaran & linimasa di bawah, responsif, aksesibel, tanpa mengubah API/logika bisnis.

**Architecture:** Ganti fondasi CSS (token kertas-tinta, font IBM Plex self-host, tata letak) dan tambahkan komponen presentasional `WorkspaceShell`, `AssistantPanel`, `BudgetTimeline`, serta helper murni untuk menyusun usulan/linimasa dari data API yang ada. Halaman kerja yang ada memakai komponen tersebut; halaman referensi mewarisi tema baru.

**Tech Stack:** React 19, TypeScript, React Router 6, Vite 6, Vitest, CSS biasa, WOFF2 lokal, Three.js (sudah ada).

**Spec:** `docs/superpowers/specs/2026-12-28-dexter-ruang-kerja-konstruksi-design.md`

## Global Constraints

- Tanpa perubahan backend/API/skema database dan tanpa dependensi npm baru.
- Tanpa data AI karangan; Terapkan/Tolak hanya status tampilan.
- Disclaimer dan label "perkiraan awal" dipertahankan.
- Tes Vitest yang ada harus tetap lulus; `npm run build` sukses.
- Kontras teks >= 4,5:1; target sentuh ponsel >= 44 px.
- Tangkapan layar uji di 390x844, 768x1024, 1440x900.

## Review Focus

- Tombol tautan di dalam panel tetap kontras (tidak tertimpa warna tautan panel).
- Tidak ada overflow horizontal pada 320-390 px di semua halaman.
- Mode lapangan mengubah ukuran tombol/kontras dan dapat dimatikan.
- Lembar geser ponsel dapat ditutup dengan Escape dan mengembalikan fokus.
- Asisten menampilkan keadaan kosong jujur bila tidak ada data; tidak mengarang angka.

---

### Task 1: Fondasi visual (font, token, CSS dasar)

**Files:**
- Create: `web/public/fonts/*.woff2`
- Create: `web/src/styles/fonts.css`
- Modify: `web/src/styles/tokens.css`, `web/src/styles/base.css`, `web/src/styles/layout.css`, `web/src/styles/components.css`, `web/src/styles/pages.css`, `web/src/styles.css`

**Interfaces:**
- Produces: token warna kertas/tinta, kelas utilitas lama tetap berlaku, font IBM Plex.

- [x] **Step 1:** Unduh WOFF2 IBM Plex Sans (variabel) dan Condensed 600/700 ke `web/public/fonts/`.
- [x] **Step 2:** Tulis `fonts.css` dengan `@font-face` lokal, impor paling awal di `styles.css`.
- [x] **Step 3:** Ganti token dan tulis ulang CSS ke tema kertas-tinta, grid gambar kerja, angka tabular, tombol/panel/form/tabel/badge kontras.
- [x] **Step 4:** Perbaiki lebar ponsel (min-width:0, overflow-wrap, grid 1 kolom) dan `.panel a.dexter-button` kontras.
- [x] **Step 5:** `cd web; npm run build` sukses dan ambil tangkapan layar audit awal.

### Task 2: Perbaikan teks dan shell (header, mode lapangan)

**Files:**
- Modify: `web/src/pages/Layout.tsx`, `web/src/pages/Home.tsx`, `web/src/pages/ProjectDetail.tsx` (karakter panah), `web/src/main.tsx`
- Create: `web/src/components/FieldModeToggle.tsx`
- Test: `web/src/components/fieldMode.test.tsx`

**Interfaces:**
- Produces: `FieldModeToggle` dengan `aria-pressed`; kelas `field-mode` pada `.app-shell`; `localStorage` key `dexter-field-mode`.

- [x] **Step 1:** Tulis tes render `FieldModeToggle` (label dan `aria-pressed`), jalankan gagal.
- [x] **Step 2:** Implementasikan toggle dan pasang di header Layout; perbarui brand dan teks "Enam langkah"; perbaiki karakter panah.
- [x] **Step 3:** `cd web; npm test` lulus.
- [x] **Step 4:** Commit.

### Task 3: Helper usulan, temuan, dan linimasa

**Files:**
- Create: `web/src/workspace.ts`
- Test: `web/src/workspace.test.ts`

**Interfaces:**
- Produces:
  - `buildRecommendationSuggestions(result: RecommendationOut): Suggestion[]`
  - `buildAnalysisInsights(result: AnalysisOut): Insight[]`
  - `buildRabInsights(result: RabOut): Insight[]`
  - `buildTimeline(activeStep: string, opts?: { selesai?: string[] }): TimelineStep[]`
  - tipe `Suggestion`, `Insight`, `TimelineStep`.

- [x] **Step 1:** Tulis tes untuk: usulan dari opsi (sebelum=opsi pertama, selisih biaya benar), insight analisis (nilai mm dari summary nyata), insight RAB (material subtotal terbesar + persentase), linimasa (tahap aktif, B-E belum tersedia untuk studi kasus).
- [x] **Step 2:** Jalankan tes (gagal).
- [x] **Step 3:** Implementasikan helper murni.
- [x] **Step 4:** Jalankan tes lulus; commit.

### Task 4: `WorkspaceShell`, `AssistantPanel`, `BudgetTimeline`

**Files:**
- Create: `web/src/components/WorkspaceShell.tsx`, `web/src/components/AssistantPanel.tsx`, `web/src/components/BudgetTimeline.tsx`
- Test: `web/src/components/workspaceComponents.test.tsx`

**Interfaces:**
- `WorkspaceShell({ title, left, canvas, assistant, bottom })`: desktop 3 kolom + baris bawah; ponsel tab `Tahap|Asisten|Biaya` + lembar geser (role dialog, Escape).
- `AssistantPanel({ suggestions?, insights?, emptyMessage?, onHighlight?, onApply?, onReject? })`
- `BudgetTimeline({ budget?, timeline, links? })`

- [x] **Step 1:** Tulis tes render: tahap/lapisan kiri, kanvas, asisten, anggaran/linimasa; kartu usulan sebelum/sesudah + selisih + tombol; panel punya tab ponsel; linimasa menandai status.
- [x] **Step 2:** Jalankan tes gagal; implementasikan komponen + CSS.
- [x] **Step 3:** Tes lulus; commit.

### Task 5: Integrasi ruang kerja ke halaman kerja

**Files:**
- Modify: `web/src/App.tsx`, `web/src/main.tsx`, `web/src/components/FrameViewer.tsx`, `web/src/pages/StudiKasusDetail.tsx`, `web/src/pages/Rekomendasi.tsx`, `web/src/pages/Rab.tsx`

**Interfaces:**
- `/analisis` dibungkus `Layout`; `FrameViewer` menerima `highlightNode?: number | null`; latar kertas dan batas DPR; keyboard panah/+/-.
- `/studi-kasus/:id`: WorkspaceShell (kiri tahap/lapisan, kanvas LahanPreview + PetaIndonesia, kanan asisten + ketentuan lokal, bawah anggaran & linimasa); form ubah tetap di bawah.
- `/rekomendasi`: hasil memakai WorkspaceShell; asisten memakai `buildRecommendationSuggestions`; papan opsi di kanvas; detail lain tetap.
- `/rab`: hasil memakai WorkspaceShell; tabel di kanvas; asisten memakai `buildRabInsights`; total di bawah.

- [x] **Step 1:** Integrasikan satu per satu; jalankan `npm run build` tiap selesai satu halaman.
- [x] **Step 2:** `npm test`; tambah tes bila ada komponen baru.
- [x] **Step 3:** Commit.

### Task 6: Verifikasi, tangkapan layar, dokumentasi

- [x] `cd web; npm test` (semua lulus) dan `npm run build`.
- [x] Ambil tangkapan layar 390x844, 768x1024, 1440x900 ke `docs/superpowers/screenshots/2026-12-28-ruang-kerja/`.
- [x] Periksa visual: tidak ada overflow horizontal, kontras, field mode.
- [x] Tulis catatan `docs/superpowers/notes/2026-12-28-dexter-ruang-kerja-konstruksi-notes.md`, perbarui README.
- [x] Commit dan laporkan.

### Task 7: Tindak lanjut audit celah brief (pasca-merge)

- [x] Tes + implementasi `buildAnalysisProcess` dan komponen `AnalysisProcess` (langkah nyata di atas kanvas, `role="status"`, status teks).
- [x] Tes + implementasi `Insight.highlight` dan sorotan asisten pada denah lahan, peta studi kasus, dan baris RAB (kelas `is-highlighted`, `aria-pressed`, catatan teks status).
- [x] Sorotan node 3D menandai temuan terkait (`highlightedNode`).
- [x] `npm test` (20 berkas, 133 tes) dan `npm run build` lulus.
- [x] Verifikasi CDP terfokus 10/10 lulus tanpa error konsol; regenerasi 18 tangkapan layar + 6 tangkapan layar bukti baru.
- [x] Perbarui catatan dan README.
