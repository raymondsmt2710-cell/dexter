# Desain: Peningkatan UI/UX Dexter (Fondasi Visual, Shell, dan Migrasi Seluruh Halaman)

## 1. Maksud dan alasan

Dexter saat ini memiliki fungsi lengkap (Fase 1-3), tetapi tampilan
frontend terasa tumbuh bertahap di atas shell lama:

- Navigasi atas memuat 13 tautan sejajar sehingga sulit dipindai.
- Beranda menampilkan 12 kartu dengan bobot sama; alur kerja utama
  (proyek/lokasi -> tanah -> material -> gaya -> rekomendasi -> biaya ->
  laporan) tidak terlihat terstruktur.
- `web/src/styles.css` satu berkas besar berisi campuran kelas lama dan
  kelas Fase 3, dengan token warna/permukaan yang belum konsisten.
- Setiap halaman menyusun hero, panel, form, dan hasil dengan pola sendiri.

Tujuan pekerjaan ini adalah membuat Dexter terasa terstruktur dan lebih
indah: navigasi jelas, Beranda memandu pengguna, setiap halaman memakai
pola visual yang sama, dan seluruh halaman (termasuk halaman lama Fase
1-2 dan viewer 3D) memakai sistem visual baru.

## 2. Tujuan, bukan tujuan, dan anti-tujuan

### Tujuan

- Navigasi utama dikelompokkan berdasarkan maksud pengguna dan nyaman
  di desktop maupun ponsel.
- Beranda menjadi peta alur yang memandu dari data proyek sampai
  laporan, dengan alat hitung dan bahan belajar sebagai pendukung.
- Sistem visual terpadu: token warna, tipografi, jarak, radius, bayangan,
  fokus, tombol, form, kartu, panel, badge, tabel, dan header halaman.
- Seluruh 18 halaman memakai sistem yang sama, tanpa mengubah logika
  bisnis, rute, atau kontrak API.
- Keterbacaan, kontras, fokus keyboard, dan label aksesibilitas
  ditingkatkan; tetap rapi pada lebar 320 px.
- Struktur CSS dipecah menjadi bagian-bagian yang jelas.

### Bukan tujuan

- Tidak ada perubahan backend, API, skema database, atau isi data.
- Tidak ada dependensi baru (tidak ada UI kit, font eksternal, atau ikon
  library).
- Tidak membuat wizard multi-langkah dengan sidebar permanen (opsi 3
  ditolak untuk saat ini).
- Tidak menambah tema terang/gelap berganti-ganti; identitas tetap tema
  gelap Dexter yang hangat dan teknis.
- Tidak mengubah disclaimer, label "perkiraan awal", status verifikasi
  SNI, atau catatan keselamatan keinsinyuran.

### Anti-tujuan

- Halaman lama yang rusak, kehilangan fitur, atau berubah perilakunya.
- Tampilan yang ramai dekorasi, animasi berlebihan, atau kontras rendah.
- Teks kecil yang sulit dibaca atau tombol tanpa fokus keyboard.
- Gaya yang berbeda-beda antar halaman.

## 3. Batasan

- Stack tetap: React 19, React Router 6, Vite 6, TypeScript, CSS biasa.
- Tidak ada akses jaringan baru saat runtime; aset tetap lokal.
- Tes Vitest yang ada harus tetap lulus; `npm run build` (tsc + vite)
  harus berhasil.
- Semua fitur Fase 1-3 dipertahankan: beranda, panduan, proyek, tanah,
  material, gaya, rekomendasi, kalkulator, estimasi, RAB, laporan,
  standar, konsultasi, tentang, masuk/daftar, 404, dan viewer 3D
  (`/analisis`).
- Kondisi keinsinyuran sipil (disclaimer, "perkiraan awal", sumber,
  keyakinan, tidak ada klaim pondasi tanpa data) tidak boleh hilang atau
  tersembunyi.

## 4. Pendekatan yang dipertimbangkan

1. **Fondasi visual + shell + halaman inti** (rekomendasi awal).
   Dampak besar, risiko rendah, halaman lama tetap stabil.
2. **Redesign menyeluruh semua halaman**.
   Konsistensi paling tinggi, cakupan lebih besar.
3. **Shell workspace dengan sidebar + wizard multi-langkah**.
   Paling "aplikasi", tetapi mengubah model navigasi dan routing.

**Keputusan pengguna:** kombinasi opsi 1 dan 2. Fondasi visual baru dan
shell/Beranda dikerjakan lebih dulu, lalu seluruh halaman dimigrasikan
ke sistem yang sama. Opsi 3 tidak dikerjakan. Jika cakupan migrasi
penuh ternyata melebihi batas aman, urutan fallback: selesaikan opsi 1
(shell, Beranda, Fase 3) lebih dulu, lalu lanjutkan halaman lain tanpa
mengorbankan stabilitas.

## 5. Bahasa visual

### Prinsip

- **Tenang dan teknis**: latar biru malam, permukaan berlapis, aksen
  sian/teal, amber untuk peringatan, merah untuk bahaya, hijau untuk
  status baik.
- **Hierarki jelas**: satu judul utama per halaman, eyebrow kecil,
  deskripsi singkat, aksi utama menonjol, aksi sekunder tenang.
- **Konsisten**: radius, jarak, bayangan, dan status memakai token.
- **Fokus pada isi**: dekorasi halus (grid blueprint samar, gradien
  radial), tidak mengganggu teks.

### Token

- Warna: `--bg`, `--bg-elevated`, `--surface-1`, `--surface-2`,
  `--surface-3`, `--border`, `--border-strong`, `--text`, `--text-muted`,
  `--text-soft`, `--accent`, `--accent-strong`, `--teal`, `--amber`,
  `--danger`, `--success`, masing-masing dengan varian lembut untuk
  latar/border.
- Tipografi: font sistem (`Segoe UI`, system-ui) agar tanpa unduhan
  eksternal; skala `--text-xs` sampai `--text-3xl` dengan `clamp` untuk
  judul; heading `letter-spacing` negatif tipis; line-height 1.5-1.65.
- Jarak: skala 0.25/0.5/0.75/1/1.25/1.5/2/2.5/3 rem; lebar konten
  `--content-max` dan `--content-wide`.
- Bentuk: radius kecil 0.5rem, sedang 0.8rem, besar 1rem, pil 999px.
- Bayangan: dua tingkat (kartu dan panel terangkat), tidak berlebihan.
- Gerak: transisi 120-180 ms; hormati `prefers-reduced-motion`.

### Komponen bersama

- **Header halaman** (`.page-header`): eyebrow, judul, lede, area
  disclaimer/catatan, dan baris aksi/tautan. Varian ringkas untuk
  halaman daftar/detail.
- **Panel/kartu**: `.panel`, `.dexter-card`, kartu statistik, kartu
  langkah, kartu opsi; keadaan hover/focus untuk kartu yang dapat
  diklik.
- **Tombol/tautan**: tombol utama, sekunder, tautan-teks, tombol pilihan
  (preset); fokus keyboard selalu terlihat.
- **Form**: grid responsif, label tegas, catatan bantuan, pesan error
  yang terhubung (`aria-invalid` dan `aria-describedby` bila
  memungkinkan), fieldset bergaya konsisten.
- **Status**: badge/pil untuk status bahaya, keyakinan, dan sumber;
  warna mengikuti makna.
- **Tabel**: header lengket dalam pembungkus gulir, zebra halus, sel
  kunci/deskripsi terpisah, tidak terpotong di layar sempit.
- **Umpan balik**: alert error/sukses, tampilan memuat, dan keadaan
  kosong yang seragam.

### Struktur CSS

`web/src/styles.css` menjadi pintu masuk yang mengimpor berkas di
`web/src/styles/`:

- `tokens.css` - token warna, tipografi, jarak, radius, bayangan.
- `base.css` - reset, elemen dasar, fokus, aksesibilitas, utilitas.
- `layout.css` - shell, header, navigasi, footer, halaman, grid.
- `components.css` - tombol, form, kartu, panel, badge, tabel, alert.
- `pages.css` - gaya khusus halaman dan viewer 3D.

Aturan lama yang masih dipakai dipindahkan/dinormalisasi ke bagian yang
tepat; tidak ada aturan yang dihapus bila masih dipakai halaman.

## 6. Navigasi dan shell

- Header dua tingkat di desktop:
  - Baris utama: merek Dexter (tautan ke Beranda) dan area akun
    (Masuk/Daftar atau nama pengguna + Keluar).
  - Baris navigasi: Beranda + tiga grup menu:
    - **Rencana**: Proyek, Tanah, Material, Gaya, Rekomendasi.
    - **Hitung**: Kalkulator, Estimasi, RAB, Laporan.
    - **Belajar**: Panduan, Standar, Konsultasi.
- Grup desktop memakai tombol menu (bukan tautan mati) yang membuka
  panel tautan; mendukung klik, Escape, klik di luar, dan `aria-expanded`.
  Tautan aktif tetap ditandai pada item di dalam grup (termasuk saat
  berada di sub-rute seperti `/gaya/joglo`).
- Ponsel/tablet: tombol menu lipat (hamburger) membuka panel navigasi
  vertikal berisi semua tautan dalam kelompok yang sama; menutup saat
  tautan dipilih atau Escape.
- Tambahkan skip-link "Lewati ke konten utama" dan `id` konten utama.
- Footer tetap memuat disclaimer lengkap dan catatan perkiraan awal,
  ditata lebih tenang.
- Judul dan meta `web/index.html` diperbarui menjadi identitas Dexter
  ("Dexter - Panduan & Perencanaan Struktur") tanpa menghapus fungsi.

## 7. Beranda

Urutan baru:

1. **Hero** dengan eyebrow, judul utama, lede, disclaimer ringkas, dan
   dua aksi: "Mulai dari data proyek" (utama) dan "Susun rekomendasi
   awal" (sekunder).
2. **Alur perencanaan Dexter** (5 langkah bernomor, kartu terhubung):
   1. Data proyek/lokasi - `/proyek`
   2. Tanah & geologi - `/tanah`
   3. Material & gaya - `/material` dan `/gaya` (dua tautan)
   4. Rekomendasi awal - `/rekomendasi`
   5. Biaya & laporan - `/rab` dan `/laporan`
   Setiap kartu memuat nomor, judul, deskripsi singkat, dan penanda
   tautan; dua kartu pertama/utama menonjol tanpa mengorbankan urutan.
3. **Alat hitung** (Kalkulator, Estimasi, RAB, Laporan) dalam grid kartu
   lebih ringkas.
4. **Belajar & referensi** (Panduan, Standar, Konsultasi, Tentang) dalam
   baris/kartu ringkas.
5. Pita pengingat "Perkiraan awal - wajib diperiksa insinyur" tetap ada.

Pada layar sempit, langkah menjadi satu kolom dengan garis penghubung
vertikal halus; tidak ada gulir horizontal.

## 8. Migrasi seluruh halaman

Semua halaman memakai token, komponen, dan header halaman yang sama.
Perubahan utama per kelompok:

- **Beranda & shell** (`Home`, `Layout`): struktur baru di atas.
- **Fase 3** (`Tanah`, `Material`, `Gaya`, `GayaDetail`, `Rekomendasi`):
  header halaman seragam, kartu langkah/petunjuk, peta dan form lebih
  rapi, hasil rekomendasi lebih mudah dipindai (opsi, kelebihan, risiko,
  data hilang, RAB) tanpa menghilangkan teks/disclaimer.
- **Fase 1-2** (`ProjectForm`, `ProjectDetail`, `Calculator`, `Rab`,
  `Report`, `Estimate`, `Guide`, `GuideDetail`, `Standards`, `Consult`,
  `About`, `Login`, `Register`, `NotFound`): header halaman, panel,
  form, tombol, tabel, dan hasil diselaraskan; perilaku dan teks
  penting tidak diubah.
- **Viewer 3D** (`/analisis` + `ControlPanel`, `ResultsPanel`,
  `FrameViewer`): tetap berfungsi, warna panel/kontrol mengikuti token,
  kanvas tidak tertutup elemen baru.

Halaman yang saat ini memakai `<div className="dexter-hero">` diganti
memakai komponen/pola header halaman baru bila perubahannya aman. Bila
sebuah halaman membutuhkan markup khusus, gaya tetap dipetakan ke token
dan komponen bersama.

## 9. Aksesibilitas dan responsivitas

- Fokus keyboard terlihat di semua tautan, tombol, input, dan menu.
- Menu navigasi dapat dioperasikan keyboard; Escape menutup; klik di
  luar menutup; `aria-expanded`/`aria-controls` dipakai.
- Form: error tetap tampil dekat field; atribut `aria-invalid` dan
  `aria-describedby` ditambahkan pada field utama Fase 3 dan form
  penting lain bila tidak mengubah logika.
- Hasil dinamis tetap memakai `aria-live` yang sudah ada.
- Kontras teks minimal memadai pada latar gelap; tidak mengandalkan
  warna saja (badge memuat teks).
- Uji lebar 320 px, 768 px, dan desktop: navigasi tidak meluap, tabel
  dapat digulir, grid satu kolom di ponsel.
- `prefers-reduced-motion` mematikan transformasi/animasi non-esensial.

## 9a. Keputusan yang sudah diambil

- **Viewer 3D `/analisis` tetap berdiri sendiri** di luar `Layout` global:
  rute ini tidak ditambahkan ke navigasi utama atau Beranda dan tetap
  dapat dibuka lewat URL langsung. Header/footer internal serta kanvas
  viewer tidak dibungkus ulang agar tata letak 3D tidak terganggu;
  warna, panel, tombol, dan tipografinya diselaraskan dengan token dan
  komponen baru. Ini adalah pengecualian sadar dari keseragaman shell.
- **Identitas lama viewer tidak diubah**: teks "StructCollapse AI" dan
  disclaimer pada `App.tsx`/panel viewer dipertahankan apa adanya agar
  tidak mengubah konten keinsinyuran yang dilindungi. Judul/meta
  `index.html` aplikasi utama diperbarui menjadi identitas Dexter;
  disclaimer dari backend tidak disentuh.

## 10. Yang diserahkan ke pelaksana

- Nilai token akhir dan detail komponen CSS.
- Struktur komponen React kecil yang wajar (mis. komponen header
  halaman, konfigurasi navigasi + tesnya) tanpa menambah dependensi.
- Urutan migrasi halaman dan pemecahan commit logis.
- Penyesuaian teks kecil untuk kejelasan tanpa mengubah makna
  keinsinyuran atau klaim.
- Bila ada konflik antara keindahan dan keterbacaan/aksesibilitas,
  dahulukan keterbacaan dan aksesibilitas.

## 11. Verifikasi

- `npm test` (Vitest) lulus, termasuk tes baru untuk konfigurasi
  pengelompokan navigasi dan perilaku murni lain bila ditambahkan.
- `npm run build` berhasil tanpa error TypeScript.
- Smoke test HTTP dengan `TestClient` untuk rute halaman dan aset statis
  (termasuk `/gaya/*.svg`) tetap 200.
- Tes Python, mypy, dan ruff tidak berubah/terganggu (tidak ada
  perubahan backend).
- Pemeriksaan manual oleh pengguna di `http://127.0.0.1:8000` untuk
  desktop dan lebar sempit; tidak ada browser otomatis di lingkungan
  ini sehingga tata letak akhir tetap perlu dilihat manusia.
- Tidak ada regresi fitur: setiap tautan navigasi, tombol utama, form,
  dan unduhan laporan tetap berfungsi.
