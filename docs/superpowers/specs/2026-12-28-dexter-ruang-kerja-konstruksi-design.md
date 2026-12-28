# Desain: Dexter Ruang Kerja Konstruksi (Tahap 1, UI-only)

Tanggal: 2026-12-28
Status: disetujui pengguna ("saya setuju dengan semua rekomendasi anda")

## 1. Maksud dan alasan

Dexter sudah memiliki fungsi lengkap (Fase 1-3, Studi Kasus Tahap A), tetapi
tampilannya masih berupa tema gelap navy dengan gradasi cyan yang terasa
generik. Pengguna meminta Dexter terasa seperti **ruang kerja konstruksi yang
dibantu AI**: kanvas denah/3D menjadi pusat layar, tahap dan lapisan di kiri,
asisten di kanan, anggaran dan linimasa di bawah, serta pengalaman ponsel
yang layak di lapangan.

Audit 2026-12-28 (Chrome headless, 1440x1000 dan 390x844) menemukan:

- tema gelap, gradasi cyan, kartu seragam, tanpa kosakata gambar kerja;
- font Segoe UI/system tanpa angka tabular;
- tidak ada kerangka ruang kerja (kanvas, panel kiri/kanan/bawah);
- form Proyek dan RAB meninggalkan separuh panel kosong di desktop;
- overflow horizontal di ponsel 390 px (header, judul, tombol terpotong);
- kontras rendah pada tombol tautan `.dexter-button` di dalam `.panel`;
- judul Beranda "Lima langkah" padahal ada enam langkah;
- karakter panah rusak di beberapa berkas;
- belum ada asisten AI, usulan sebelum-sesudah, langkah nyata, linimasa, atau
  mode lapangan.

## 2. Tujuan, bukan tujuan, anti-tujuan

### Tujuan

- Sistem visual kertas-tinta bergaya gambar kerja: grid, garis dimensi, blok
  judul, stempel status, angka tabular.
- Palet: kertas `#F7F8F6`, tinta `#17212B`, biru cetak `#1F5AA6`, kuning alat
  berat `#F2B705`, hijau `#2E7D4F`, merah `#C23B32`.
- IBM Plex Sans dan IBM Plex Sans Condensed di-host sendiri (WOFF2 di repo,
  tanpa dependensi npm baru).
- Kerangka `WorkspaceShell` pada halaman kerja yang sudah ada: `/analisis`,
  `/studi-kasus/:id`, hasil `/rekomendasi`, dan hasil `/rab`.
- Panel kanan "Asisten" dengan kartu usulan sebelum vs sesudah dan selisih
  biaya (dari data rekomendasi nyata), alasan, sumber, keyakinan, data kurang,
  tombol Terapkan/Tolak (hanya status tampilan; belum disimpan ke server),
  serta penyorotan elemen terkait di kanvas.
- Langkah proses nyata dari panggilan API yang ada; tanpa animasi atau delay
  palsu.
- Lembar geser di ponsel, mode lapangan dengan tombol besar dan kontras
  tinggi.
- Aksesibilitas WCAG 2.1 AA: kontras teks >= 4,5:1, fokus keyboard jelas,
  status tidak hanya warna, `aria-live` untuk hasil, navigasi keyboard untuk
  kanvas 3D.
- 3D lebih ringan di ponsel: batasi devicePixelRatio, hentikan sumber daya
  saat unmount, sediakan kontrol keyboard dan teks alternatif.
- Tangkapan layar uji pada 390x844, 768x1024, dan 1440x900.

### Bukan tujuan (Tahap 1)

- Tidak mengubah backend, API, skema database, atau logika bisnis.
- Tidak menambah endpoint asisten AI, langkah streaming, penyimpanan
  linimasa, atau persistensi Terapkan/Tolak. Itu Tahap 2 dan memerlukan
  persetujuan terpisah.
- Tidak membuat rute baru `/kerja`; ruang kerja memakai rute yang ada.
- Tidak mengubah disclaimer, label "perkiraan awal", status verifikasi SNI,
  atau aturan integritas keinsinyuran.

### Anti-tujuan

- Gradasi ungu, efek neon, kartu seragam tanpa hierarki.
- Data atau keyakinan AI yang dikarang ketika sumbernya tidak ada.
- Halaman rusak, fitur hilang, atau tes yang ada gagal.

## 3. Batasan

- Stack tetap: React 19, React Router 6, Vite 6, TypeScript, CSS biasa.
- Tanpa dependensi npm baru. Font WOFF2 disimpan di `web/public/fonts/`.
- Semua rute, tautan, dan teks yang diuji tes yang ada dipertahankan;
  perubahan teks hanya pada inkonsistensi (mis. "Lima" -> "Enam").
- Semua angka/biaya dari data API yang ada; tidak ada data karangan.

## 4. Pendekatan yang dipilih

Dari tiga opsi (A: ruang kerja bertahap UI-only; B: restyle tanpa ruang
kerja; C: tulis ulang dengan API baru), pengguna menyetujui **A**:

1. Fondasi visual baru (token, font, CSS) dan perbaikan responsif/a11y.
2. `WorkspaceShell` + `AssistantPanel` + `BudgetTimeline` dipakai pada halaman
   kerja yang ada; halaman referensi tetap bergaya kertas-tinta.
3. Asisten menampilkan data nyata yang tersedia dan keadaan kosong jujur.
4. Verifikasi, tangkapan layar, catatan.

## 5. Bagian yang diputuskan

- **Font**: satu berkas variabel `ibm-plex-sans-var.woff2` (400-700) dan dua
  berkas Condensed (600, 700), di `web/public/fonts/`.
- **Tema**: terang (kertas), `color-scheme: light`; alias token lama
  dipertahankan agar kelas lama tetap berfungsi.
- **Mode lapangan**: tombol di header, status `aria-pressed`, disimpan di
  `localStorage` (`dexter-field-mode`), kelas `field-mode` pada shell.
- **Ruang kerja**: grid desktop `260px | kanvas | 340px` dengan baris bawah
  melintang; tablet satu kolom dengan panel dapat dilipat; ponsel memakai tab
  bawah `Tahap | Asisten | Biaya` yang membuka lembar geser (role dialog,
  Escape menutup, fokus kembali ke tombol tab).
- **Asisten**:
  - `suggestions` (dari `RecommendationOut.opsi`): Sebelum = opsi pertama,
    Sesudah = opsi lain; selisih = `estimasi_biaya` selisih; alasan dari
    `alasan`; sumber dari struktur/material/gaya; keyakinan dari
    `tingkat_keyakinan` + `alasan_keyakinan`; data kurang dari `data_hilang`.
  - `insights` (dari `AnalysisOut`, `RabOut`, `StudiKasusOut`): temuan nyata
    tanpa mengarang angka.
  - Terapkan/Tolak hanya mengubah pilihan tampilan dan menampilkan catatan
    "belum disimpan ke server".
- **Kanvas**:
  - `/analisis`: `FrameViewer` dengan latar kertas, penyorotan node
    perpindahan maksimum, kontrol keyboard panah/+/-.
  - `/studi-kasus/:id`: pratinjau lahan SVG (diperbesar) + peta.
  - `/rekomendasi`: papan perbandingan opsi.
  - `/rab`: tabel RAB sebagai lembar kanvas.
- **Anggaran & linimasa**: nilai anggaran dari data yang ada (RAB/rekomendasi)
  atau keadaan "belum dihitung" dengan tautan; linimasa adalah daftar tahap
  proyek (bukan jadwal tanggal yang tidak tersedia).

## 6. Yang diserahkan ke pelaksana

- Detail CSS dan struktur komponen mengikuti pola repo (CSS per bagian di
  `web/src/styles/`, komponen presentasional agar dapat diuji dengan
  `renderToStaticMarkup`).
- Tes baru untuk helper usulan/linimasa dan komponen presentasional.
- Skrip tangkapan layar headless Chrome untuk 3 ukuran.
