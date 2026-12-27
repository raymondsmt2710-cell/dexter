# Batasan Fase 2 Dexter

> **DISCLAIMER**: Alat bantu analisis awal. Tidak menggantikan perhitungan dan
> pengesahan insinyur sipil bersertifikat.

Dokumen ini wajib dibaca sebelum memakai fitur Fase 2 Dexter: akun pengguna,
kalkulator material, RAB per daerah, laporan PDF/Excel, dan panduan bergambar.
Batasan Fase 1 tetap berlaku; lihat
[`PHASE1_DEXTER_LIMITATIONS.md`](PHASE1_DEXTER_LIMITATIONS.md).

## 1. Yang sudah ada

- **Akun**: `/masuk`, `/daftar`; kata sandi di-hash bcrypt; sesi cookie
  bertanda tangan (`DEXTER_SECRET_KEY`); `POST /api/auth/{daftar,masuk,keluar}`,
  `GET /api/auth/saya`.
- **Proyek per pengguna**: proyek yang dibuat saat masuk disimpan atas nama
  pengguna; `GET /api/proyek` (401 bila anonim). Proyek milik pengguna lain
  mengembalikan 404 agar id tidak bocor. Proyek anonim Fase 1 (tanpa pemilik)
  tetap dapat dibaca lewat id.
- **Kalkulator material** `/kalkulator`: volume beton kolom, balok, pelat,
  pondasi telapak, sloof; berat besi pendekatan `d²/162`; jumlah bata; semen &
  pasir mortar. Semua baris menampilkan rumus, asumsi, satuan.
- **RAB per daerah** `/rab`: subtotal = volume x harga, total = jumlah subtotal.
  Harga satuan wajib punya wilayah, sumber, dan tanggal; harga contoh bawaan
  berwilayah `Contoh` dan bertanggal `2026-12-03`.
- **Laporan** `/laporan`: unduh PDF (ReportLab) dan Excel (openpyxl) lewat
  `GET /api/proyek/{id}/laporan.pdf` dan `.xlsx`, mengikuti hak akses proyek.
- **Panduan bergambar**: 6 diagram SVG statis di `web/public/panduan/`,
  ditampilkan di `/panduan/:slug` lewat field `gambar_url`.
- **Validasi input & ekspor**: angka `NaN`/`Infinity`/overflow ditolak; panjang
  dan karakter kontrol teks proyek divalidasi; satuan dan tanggal harga
  (`YYYY-MM-DD` + tanggal kalender nyata) diperiksa server; sel teks Excel
  ditulis sebagai string agar tidak dieksekusi sebagai formula.
- **Migrasi**: Alembic (`alembic upgrade head`), plus upgrade ringan otomatis
  untuk DB Fase 1 yang belum punya kolom `projects.user_id`. Database yang
  dibuat otomatis oleh aplikasi ditandai revisi baseline `0001_dexter_awal`
  sehingga `alembic upgrade head` berikutnya tidak gagal.

## 2. Yang BELUM ada / batasan penting

- **Harga RAB tidak disimpan per pengguna/proyek**. Harga kustom hanya hidup
  selama satu permintaan `POST /api/rab`; memuat ulang halaman mengosongkannya.
  Laporan PDF/Excel selalu memakai harga contoh bawaan (`Contoh`, 2026-12-03),
  bukan harga kustom dari halaman RAB.
- **Rumus kalkulator memakai asumsi yang bisa diubah**, bukan angka SNI:
  berat besi `d²/162` adalah pendekatan praktis; ukuran bata, tebal nat, rasio
  campuran, faktor kembang, massa jenis semen lepas, dan berat sak adalah input
  pengguna yang perlu disesuaikan dengan data proyek.
- **Koefisien estimasi per m²** tetap parameter awal yang bisa diubah dan bukan
  ketentuan SNI.
- **Belum ada lupa/reset kata sandi, verifikasi email, atau ubah profil**.
- **Belum ada pembatasan laju (rate limit) login**; perlindungan brute force
  belum disiapkan untuk produksi.
- **Kunci sesi**: bila `DEXTER_SECRET_KEY` tidak diset, aplikasi membuat kunci
  acak per proses sehingga semua sesi hilang setiap server dimulai ulang.
  Untuk produksi wajib set `DEXTER_SECRET_KEY` dan HTTPS.
- **Cookie sesi default belum `Secure`** agar bisa dipakai di
  `http://127.0.0.1` saat pengembangan. Di produksi HTTPS, set
  `DEXTER_COOKIE_SECURE=1` (atau `true`).
- **Belum ada token CSRF eksplisit**; perlindungan mengandalkan cookie
  `SameSite=Lax`. Untuk produksi, aktifkan HTTPS dan pertimbangkan token CSRF.
- **Proyek anonim Fase 1 tetap dapat dibaca lewat id oleh siapa pun** (tanpa
  login), sesuai perilaku Fase 1. Proyek yang dibuat saat masuk hanya dapat
  dibaca pemiliknya.
- **SQLite** dipakai untuk pengembangan; belum diuji pada PostgreSQL/MySQL.
- **Diagram panduan adalah ilustrasi skematis statis** (SVG), bukan gambar
  desain atau detail penulangan.
- **Belum ada penghapusan/ubah proyek, atau RAB yang tersimpan**.
- **Satuan harga harus sama dengan satuan volume material** (mis. beton `m³`);
  harga dengan satuan lain ditolak, dan satu material tidak boleh diberi harga
  ganda dalam satu permintaan RAB.
- **Teks laporan yang sangat panjang dipotong** di sel PDF/Excel agar dokumen
  tetap bisa dibuat; isi lengkap tetap tersimpan di database (batas kolom).
- **Laporan tidak menampilkan gambar panduan** dan belum memuat tanda tangan
  atau kop insinyur.

## 3. Batasan interpretasi

1. Semua hasil (estimasi, kalkulator, RAB, laporan) adalah **perkiraan awal**
   dan bukan penawaran harga atau desain final.
2. Harga satuan wajib disurvei ulang sesuai wilayah dan tanggal pemakaian.
3. Dimensi, tulangan, dan keputusan desain wajib dihitung dan disahkan insinyur
   sipil berwenang.
4. Edisi SNI 1727/1726/2847/1729 belum terverifikasi; tidak ada angka standar
   yang ditampilkan.
