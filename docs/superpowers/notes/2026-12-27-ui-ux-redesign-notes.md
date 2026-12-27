# Catatan Peningkatan UI/UX Dexter

Tanggal: 2026-12-27
Branch: `ui-ux-redesign` (dibuat dari `main` setelah merge Fase 3)

## Ringkasan perubahan

Peningkatan ini mengikuti desain di
`docs/superpowers/specs/2026-12-27-dexter-ui-ux-redesign-design.md` dan
rencana di `docs/superpowers/plans/2026-12-27-ui-ux-redesign.md`. Tidak ada
perubahan backend, API, skema database, atau dependensi baru.

### 1. Fondasi visual dan CSS terstruktur

- `web/src/styles.css` kini hanya berisi `@import` ke lima bagian di
  `web/src/styles/`:
  - `tokens.css` - token warna, permukaan, teks, status, tipografi, jarak,
    lebar konten, radius, bayangan, dan transisi.
  - `base.css` - reset, elemen dasar, fokus `:focus-visible`, skip-link,
    `prefers-reduced-motion`.
  - `layout.css` - shell, header, navigasi berkelompok, menu ponsel, halaman,
    grid, footer.
  - `components.css` - tombol, form, panel, kartu, status badge, tabel,
    alert, daftar.
  - `pages.css` - gaya khusus beranda, tanah, material, gaya, rekomendasi,
    RAB/laporan, dan viewer 3D.
- Token lama (`--panel`, `--muted`, dll.) dipertahankan sebagai alias agar
  tidak ada aturan yang rusak.

### 2. Navigasi dan shell baru (`web/src/pages/Layout.tsx`)

- Header dua baris: baris utama berisi merek Dexter dan akun
  (Masuk/Daftar atau nama pengguna + Keluar); baris navigasi berisi Beranda
  dan tiga grup menu:
  - **Rencana**: Proyek, Tanah, Material, Gaya, Rekomendasi.
  - **Hitung**: Kalkulator, Estimasi, RAB, Laporan.
  - **Belajar**: Panduan, Standar, Konsultasi, Tentang.
- Menu grup desktop berupa tombol dengan `aria-expanded`/`aria-controls`,
  dapat ditutup dengan Escape, klik di luar, atau memilih tautan; tautan
  aktif ditandai (termasuk sub-rute seperti `/gaya/joglo`).
- Di ponsel/tablet (lebar <= 900 px) menu berubah menjadi tombol lipat
  ("Menu") yang membuka panel navigasi vertikal berkelompok.
- Ditambahkan skip-link "Lewati ke konten utama" ke `#konten-utama`.
- Brand di header bukan lagi `<h1>`; setiap halaman memiliki satu `<h1>`
  lewat `PageHeader`.

### 3. Beranda sebagai alur terpandu (`web/src/pages/Home.tsx`)

Urutan baru:

1. Hero dengan dua aksi: "Mulai dari data proyek" dan
   "Susun rekomendasi awal".
2. Alur perencanaan lima langkah bernomor:
   data proyek -> tanah & geologi -> material & gaya -> rekomendasi awal ->
   biaya & laporan, masing-masing dengan tautan langsung.
3. Alat hitung: Kalkulator, Estimasi, RAB, Laporan.
4. Belajar & referensi: Panduan, Standar, Konsultasi, Tentang.
5. Pita pengingat "Perkiraan awal - wajib diperiksa insinyur".

### 4. Komponen bersama

- `web/src/components/PageHeader.tsx` - header halaman seragam (eyebrow,
  judul `<h1>`, lede, catatan/disclaimer, aksi).
- `web/src/components/Alert.tsx` - alert error dengan `role="alert"`.
- `web/src/components/StatusBadge.tsx` - badge status dengan nada
  `ok`/`warn`/`danger`/`info`/`neutral`.
- `web/src/navigation.ts` - konfigurasi navigasi murni + helper
  `isNavLinkActive` dan `groupAktif`.
- `web/src/status.ts` - pemetaan status bahaya dan keyakinan ke nada badge.

### 5. Migrasi seluruh halaman

Semua halaman (Fase 1-3 dan akun) kini memakai `PageHeader`, `Alert`, tabel
dalam pembungkus gulir dengan caption tersembunyi, dan kelas komponen
bersama:

- Fase 3: `/tanah`, `/material`, `/gaya`, `/gaya/:slug`, `/rekomendasi`.
  Field utama Fase 3 kini memiliki `aria-invalid` saat error validasi.
- Fase 1-2: `/proyek`, `/proyek/:id`, `/kalkulator`, `/estimasi`, `/rab`,
  `/laporan`, `/panduan`, `/panduan/:slug`, `/standar`, `/konsultasi`,
  `/tentang`, `/masuk`, `/daftar`, halaman 404.
- Teks disclaimer, label "perkiraan awal", status verifikasi SNI, dan
  catatan keinsinyuran tidak diubah maknanya.

### 6. Viewer 3D dan identitas aplikasi

- `/analisis` tetap berdiri sendiri di luar `Layout`, tidak masuk navigasi
  atau Beranda, dan teks "StructCollapse AI" beserta disclaimer-nya tidak
  diubah (keputusan di desain bagian 9a). Warna dan panel viewer mengikuti
  token baru.
- `web/index.html` kini berjudul "Dexter - Panduan & Perencanaan Struktur"
  dengan meta description Dexter.

## Yang sudah diverifikasi

- `cd web; npm test` - 14 berkas, 62 tes Vitest lulus (termasuk tes baru
  `architecture.test.ts`, `navigation.test.ts`, `status.test.ts`,
  `components/components.test.tsx`, `pages/home.test.tsx`).
- `cd web; npm run build` - `tsc --noEmit` + `vite build` berhasil.
- `pytest -o addopts="" -q` - 542 tes lulus (backend tidak diubah).
- `mypy src` - 88 berkas bersih; `ruff check` dan `ruff format --check`
  bersih.
- Smoke HTTP pada `http://127.0.0.1:8000`: 21 rute (semua halaman, aset
  `/gaya/joglo.svg`, `/api/health`) mengembalikan 200; `index.html`
  menyajikan judul Dexter dan CSS baru dimuat; `POST /api/rekomendasi`
  tetap mengembalikan 3 opsi dengan alasan preferensi material.

## Yang belum diverifikasi

- Tampilan visual akhir (tata letak, warna, keterbacaan, menu di desktop dan
  ponsel) belum dilihat manusia; tidak ada browser otomatis di lingkungan
  ini. Mohon periksa manual di desktop (>= 1200 px), tablet (~768 px), dan
  ponsel (~320-480 px).

## Cara memeriksa manual

1. Jalankan server (jika belum):
   `$env:PYTHONPATH = (Join-Path (Get-Location) "src"); .\.venv\Scripts\python.exe -m structcollapse.api --host 127.0.0.1 --port 8000`
2. Buka `http://127.0.0.1:8000/`:
   - Header dua baris dengan grup Rencana / Hitung / Belajar; klik grup
     membuka panel; Escape/klik luar menutup.
   - Beranda menampilkan lima langkah bernomor dan tautan tiap langkah.
   - Perkecil jendela ke <= 900 px: navigasi berganti tombol "Menu".
   - Tekan Tab dari awal halaman: muncul tautan "Lewati ke konten utama".
3. Buka `/tanah`, `/material`, `/gaya`, `/gaya/joglo`, `/rekomendasi`,
   `/rab`, `/laporan`, `/kalkulator`, `/panduan`, `/masuk`: header halaman
   seragam, form, tabel, status badge, dan tombol konsisten.
4. Buka `/analisis`: viewer 3D tetap berdiri sendiri dan berfungsi.
