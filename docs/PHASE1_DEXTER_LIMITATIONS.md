# Batasan Fase 1 Dexter

> **DISCLAIMER**: Alat bantu analisis awal. Tidak menggantikan perhitungan dan
> pengesahan insinyur sipil bersertifikat.

Dokumen ini wajib dibaca sebelum memakai halaman Dexter (panduan, data proyek,
estimasi, standar, konsultasi).

## 1. Yang sudah ada

- Halaman: Beranda, Panduan Struktur (6 komponen), Data Proyek, Estimasi,
  Standar, Konsultasi, Tentang, NotFound.
- Rute API: `GET /api/standar`, `GET /api/panduan`, `GET /api/panduan/{slug}`,
  `POST /api/proyek`, `GET /api/proyek/{id}`, `POST /api/estimasi`.
- Validasi input di form (TypeScript) dan di API (Pydantic).
- Penyimpanan proyek di SQLite (`data/dexter.db`, di-gitignore).
- Tampilan responsif (ponsel dan desktop).

## 2. Yang BELUM ada

- Akun pengguna dan penyimpanan proyek per pengguna.
- Daftar proyek tersimpan: belum ada endpoint `GET /api/proyek` maupun halaman
  daftar proyek. Proyek tetap tersimpan di SQLite; simpan ID dari URL
  `/proyek/{id}` untuk membukanya kembali. Daftar proyek menyusul bersama akun
  di Fase 2.
- Migrasi skema database (Alembic): skema Fase 1 dibuat dengan `create_all`.
  Migrasi awal wajib disiapkan sebelum Fase 2 mengubah skema, agar
  `data/dexter.db` yang sudah ada tidak perlu dibuat ulang.
- Kalkulator volume beton/besi/bata/semen/pasir terpisah (Fase 2).
- RAB otomatis per daerah (Fase 2).
- Ekspor PDF dan Excel (Fase 2).
- Panduan bergambar (Fase 2).
- Jadwal pekerjaan, daftar periksa mutu, unggah foto, perbandingan material,
  data risiko gempa per lokasi, direktori, forum (Fase 3).
- Visualisasi 3D di halaman Dexter (hanya tautan ke `/analisis`, modul lama).
- Asisten AI, pengingat perawatan, kolaborasi, mode luring, dwibahasa (Fase 4).

## 3. Batasan estimasi material

- Estimasi memakai **koefisien per m² lantai** yang bisa diubah. Nilai bawaan
  adalah **parameter awal**, bukan ketentuan SNI.
- Setiap baris menampilkan **rumus, asumsi, dan satuan** agar bisa diperiksa.
- Hasil adalah **perkiraan awal**; belum memperhitungkan bentuk bangunan,
  bentang, tinggi, atau detail arsitektur.
- Harga satuan (Fase 2) belum diimplementasikan di Fase 1.

## 4. Batasan standar SNI

- Edisi SNI 1727, 1726, 2847, dan 1729 **belum terverifikasi** dari sumber
  resmi. Halaman `/standar` menampilkan status `perlu_konfirmasi`.
- **Tidak ada angka, pasal, atau tabel standar** yang ditampilkan sampai
  edisinya dikonfirmasi.
- Konfirmasi edisi ke BSN (bsn.go.id) atau Kementerian PUPR.

## 5. Batasan interpretasi

1. Perkiraan material bukan bukti bahwa bangunan aman.
2. Dimensi, tulangan, dan detail sambungan wajib dihitung dan disahkan
   insinyur sipil berwenang.
3. Hasil tidak boleh dipakai sebagai satu-satunya dasar keputusan desain atau
   keselamatan bangunan.
