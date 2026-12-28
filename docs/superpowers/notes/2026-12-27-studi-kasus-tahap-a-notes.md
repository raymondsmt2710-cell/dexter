# Catatan Studi Kasus Rumah Saya - Tahap A

Tanggal: 2026-12-27
Branch: `studi-kasus-tahap-a` (dibuat dari `main` setelah UI/UX redesign)

## Ringkasan

Tahap A fitur **Studi Kasus Rumah Saya** sesuai desain di
`docs/superpowers/specs/2026-12-27-studi-kasus-rumah-saya-tahap-a-design.md`
dan rencana di
`docs/superpowers/plans/2026-12-27-studi-kasus-rumah-saya-tahap-a.md`.
Tidak ada dependensi baru.

Lingkup Tahap A: mencatat identitas, lokasi (alamat, peta, GPS, koreksi
koordinat), dan data lahan (panjang, lebar, arah hadap, kemiringan, riwayat
banjir) sebagai studi kasus pribadi pengguna yang sudah masuk. Denah,
analisis struktur, RAB, dan 3D (Tahap B-E) belum tersedia dan ditampilkan
sebagai langkah berstatus "belum tersedia".

## Yang dibangun

### Backend

- Domain `src/structcollapse/studikasus/model.py`: enum (`arah_hadap`,
  `kemiringan`, `riwayat_banjir`, `sumber_koordinat`), validasi data dan
  patch, konstanta `KETENTUAN_LOKAL`.
- Penyimpanan: tabel `studi_kasus` (`StudiKasusRow`), CRUD di
  `storage/db.py`, migrasi `0002_studi_kasus.py`. `init_db` menandai
  `alembic_version` ke head `0002_studi_kasus`.
- API `/api/studikasus` (`POST`, `GET` daftar, `GET /{id}`, `PATCH /{id}`,
  `DELETE /{id}`): wajib sesi (401 bila belum masuk), kepemilikan ketat
  (404 untuk studi kasus pengguna lain), respons detail menyertakan
  `ketentuan_lokal` yang dihitung per permintaan.
- Koordinat opsional berpasangan; `PATCH` dengan koordinat baru menandai
  sumber `koreksi`; mengosongkan koordinat mengirim `latitude:null` dan
  `longitude:null` sehingga `sumber_koordinat` ikut terhapus.

### Frontend

- Tipe dan klien API (`web/src/types.ts`, `web/src/api.ts`) termasuk
  `requestVoid` untuk respons `DELETE` 204.
- `web/src/studiKasusForm.ts`: validasi form buat/patch, opsi enum, dan
  helper geolokasi (`requestGeolocation`, GPS hanya dipakai setelah tombol
  ditekan).
- `web/src/components/PetaIndonesia.tsx`: peta skematis bersama (dipakai
  halaman Tanah dan Studi Kasus) dengan penanda dan klik untuk memilih
  koordinat.
- Halaman `/studi-kasus` (`web/src/pages/StudiKasus.tsx`): daftar studi
  kasus pengguna, form "Buat studi kasus baru", hapus dengan konfirmasi,
  dan ajakan masuk/daftar bila belum bersesi.
- Halaman `/studi-kasus/:id` (`web/src/pages/StudiKasusDetail.tsx`):
  muat detail, ubah lokasi dan lahan via `PATCH`, kosongkan koordinat,
  pratinjau lahan SVG proporsional (bukan denah rumah), indikator langkah
  A aktif dan B-E "belum tersedia", catatan ketentuan lokal dari server,
  serta hapus dengan konfirmasi.
- Navigasi: "Studi Kasus" menjadi item pertama grup Rencana; Beranda
  memiliki enam langkah dengan "Studi Kasus Rumah Saya" di urutan pertama.
- Komponen presentasional `StudiKasusList`, `StepIndicator`, dan
  `LahanPreview` agar bisa diuji dengan `renderToStaticMarkup`.

## Integritas teknis

- Semua hasil adalah **perkiraan awal** dan bukan pengganti penilaian
  insinyur struktur.
- Kemiringan lahan disimpan sebagai kategori, bukan angka derajat atau
  klaim SNI.
- Ketentuan lokal (PBG, garis sempadan, KDB) tidak dikarang: server
  mengembalikan status `perlu_dicek_ke_dinas_terkait` beserta catatan agar
  pengguna mengecek ke dinas terkait sebelum mengajukan PBG.
- Data lokasi bersifat pribadi: hanya pemilik yang dapat melihat dan
  menghapus. Tanpa data uji tanah, tidak ada rekomendasi jenis/dimensi
  pondasi.

## Verifikasi

- `pytest -o addopts="" -q`: **604 passed**.
- `mypy src`: sukses, 91 file tanpa isu.
- `ruff check src tests migrations`: sukses.
- `ruff format --check src tests migrations`: 152 file sudah terformat.
- `cd web; npm test`: **87 passed** (16 file).
- `cd web; npm run build`: sukses.
- Smoke HTTP pada server lokal: `GET /studi-kasus` 200, `GET /studi-kasus/1`
  200 (SPA fallback), `GET /api/studikasus` tanpa sesi 401. Alur API penuh
  (buat, daftar, detail, ubah, hapus, kepemilikan) diuji lewat TestClient
  di `tests/test_api_studi_kasus.py`.

## Batasan Tahap A

- Tahap B-E (denah, analisis, RAB, 3D) belum tersedia.
- Belum ada UI pemilihan lokasi berbasis batas wilayah resmi; peta bersifat
  skematis dan koordinat dapat dikoreksi manual.
- Belum ada data PBG, garis sempadan, atau KDB per daerah.
- Belum di-merge ke `main` sampai pengguna memeriksa hasil.
