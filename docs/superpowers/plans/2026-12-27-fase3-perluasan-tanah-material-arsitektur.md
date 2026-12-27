# Perluasan Tanah, Material, dan Arsitektur — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Menambahkan alur lokasi → data tanah/bahaya → pilihan struktur → material → gaya arsitektur → estimasi biaya → rekomendasi 2–3 opsi yang dapat ditelusuri di Dexter.

**Architecture:** Domain murni baru (`geotech`, `materials`, `architecture`, `recommendation`) tanpa impor `api`/`engine`; API FastAPI tipis di `api/expansion.py`; frontend React menambah halaman `/tanah`, `/material`, `/gaya`, `/gaya/:slug`, `/rekomendasi` tanpa dependensi baru. Peta dan ilustrasi adalah SVG skematis orisinal CC0.

**Tech Stack:** Python 3.12, FastAPI, Pydantic, pytest, ruff, mypy; React + TypeScript + Vite + vitest. Tanpa dependensi baru.

**Spec:** Permintaan pengguna "PERLUASAN: TANAH, MATERIAL, DAN ARSITEKTUR" (A–D) + `RENCANA.md` aturan integritas teknik sipil.

## Global Constraints

- Semua hasil berlabel **perkiraan awal** + disclaimer insinyur; setiap perhitungan menampilkan rumus, asumsi, satuan.
- Referensi SNI hanya dengan status `perlu dikonfirmasi`; tidak ada nomor pasal/tabel/koefisien resmi yang dikarang.
- Tanpa data uji tanah, Dexter **tidak boleh** menyimpulkan jenis atau dimensi pondasi (`jenis_indikasi=None`, `dimensi_indikasi=None`).
- Sumber resmi hanya berupa tautan/registry; status izin penggunaan selalu `belum terverifikasi`; Dexter tidak mengambil/menyalin data bahaya resmi dan tidak menetapkan tingkat bahaya otomatis.
- Setiap atribut material wajib punya `sumber` tidak kosong.
- Setiap gambar gaya punya lisensi jelas (CC0-1.0 karya orisinal Dexter).
- Satu commit per perubahan logis; TDD; verifikasi penuh sebelum klaim selesai.
- Harga satuan mengikuti aturan Fase 2: wilayah, sumber, tanggal `YYYY-MM-DD`, satuan harus cocok; harga contoh berlabel `Contoh`.

## Review Focus

- Koordinat/angka tidak valid (NaN, Infinity, negatif, overflow) pada input tanah/rekomendasi → tolak 422/ValueError dengan pesan Indonesia, bukan 500.
- Teks pengguna (catatan bahaya, preferensi) berisi karakter kontrol atau terlalu panjang → tolak 422; jangan bocor ke HTML/ekspor.
- `skrining_pondasi` tanpa data tanah atau dengan data parsial → jangan pernah menghasilkan jenis/dimensi pondasi terkonfirmasi; `data_hilang` mencantumkan yang belum ada.
- Katalog material/gaya tidak lengkap atau atribut tanpa sumber → tes domain gagal.
- Rekomendasi dengan preferensi tidak dikenal atau preferensi material tidak cocok dengan jumlah lantai → tolak 422/ValueError atau jelaskan di opsi, tetap 2–3 opsi.

---

### Task 1: Registry sumber resmi geologi + SNI 8460

**Files:**
- Create: `src/structcollapse/geotech/__init__.py`, `src/structcollapse/geotech/official_sources.py`
- Modify: `src/structcollapse/standards/references.py` (tambah SNI 8460 `perlu_konfirmasi`), `tests/test_standards.py`
- Create: `src/structcollapse/api/expansion.py`, `tests/test_geotech.py`
- Modify: `src/structcollapse/api/app.py` (include router)

**Interfaces:**
- Produces:
  - `OfficialSource(id: str, nama: str, institusi: str, url: str, jenis: tuple[str, ...], kegunaan: str, izin_penggunaan: str = "belum terverifikasi", catatan: str = "")`
  - `OFFICIAL_SOURCES: tuple[OfficialSource, ...]`
  - `list_sources(jenis: str | None = None) -> list[OfficialSource]`
  - `GET /api/geologi/sumber` → `list[SourceOut]`
- Semua `OfficialSource.url` diawali `https://`; semua `izin_penggunaan == "belum terverifikasi"`.

- [ ] Tes: 7 sumber resmi (InaRISK BNPB, Badan Geologi GeoMap, Portal MBG, MAGMA, BMKG Gempa, PATGTL, ARTESIS); tiap jenis bahaya `geologi, gempa, banjir, longsor, likuefaksi` punya minimal satu sumber; SNI 8460 ada dengan status `perlu_konfirmasi`; endpoint `/api/geologi/sumber` 200 dan semua `izin_penggunaan` belum terverifikasi.
- [ ] Implementasi registry + endpoint; jalankan tes.
- [ ] Commit `feat(geotech): registry sumber resmi dan referensi SNI 8460`.

### Task 2: Validasi data tanah + skrining pondasi + kartu bahaya

**Files:**
- Create: `src/structcollapse/geotech/soil.py`, `src/structcollapse/geotech/hazard.py`
- Modify: `src/structcollapse/api/expansion.py`, `tests/test_geotech.py`

**Interfaces:**
- Produces:
  - `SondirData(qc_kg_cm2: float, kedalaman_m: float)`, `BoringData(spt_n: int, kedalaman_m: float)`, `SoilTestData(sondir, boring, muka_air_tanah_m)`
  - `validate_soil_data(sondir: dict | None, boring: dict | None, muka_air_tanah_m: float | None) -> SoilTestData`
  - `FoundationScreening(status, jenis_indikasi, dimensi_indikasi, alasan, asumsi, rujukan, data_hilang, keyakinan)`
  - `skrining_pondasi(soil, jumlah_lantai=1, status_likuefaksi=None) -> FoundationScreening`
  - `HAZARD_KINDS = ("geologi","gempa","banjir","longsor","likuefaksi")`, `STATUS_BAHAYA = ("belum_dicek","rendah","sedang","tinggi")`
  - `HazardCard(jenis, judul, status_pengguna, catatan_pengguna, sumber_resmi, peringatan)`
  - `validate_status_bahaya(status: dict[str,str] | None, catatan: dict[str,str] | None) -> tuple[dict[str,str], dict[str,str]]`
  - `buat_kartu_bahaya(status, catatan) -> list[HazardCard]`
  - `POST /api/geologi/skrining` payload: `provinsi, kabupaten, latitude?, longitude?, sondir?, boring?, muka_air_tanah_m?, status_bahaya?, catatan_bahaya?` → `GeotechScreeningOut(lokasi, koordinat, kartu_bahaya, skrining_pondasi, data_hilang, disclaimer, perkiraan_awal, label)`.
- Aturan skrining transparan (ambang adalah asumsi penyaringan awal Dexter, bukan SNI):
  - qc < 10 atau N < 10 → pertimbangkan pondasi dalam (indikasi awal); 10–25 / 10–30 → perlu verifikasi lanjutan; ≥25 / ≥30 → pondasi dangkal dapat dipertimbangkan (bangunan ≥3 lantai tetap perlu verifikasi ketat).
  - MAT < 1,5 m → catatan air tanah dangkal; likuefaksi `tinggi` → perlu kajian khusus.
  - Tanpa data tanah → `status="data_tanah_kurang"`, `jenis_indikasi=None`, `dimensi_indikasi=None`.

- [ ] Tes: tanpa data tanah tidak ada jenis/dimensi; qc rendah vs tinggi memberi indikasi berbeda; data parsial mengisi `data_hilang`; NaN/negatif/status bahaya invalid ditolak 422; kartu bahaya 5 jenis, tiap kartu punya sumber resmi dan tidak mengklaim tingkat dari koordinat.
- [ ] Implementasi dan verifikasi.
- [ ] Commit `feat(geotech): skrining pondasi dan kartu bahaya berbasis data pengguna`.

### Task 3: Katalog material dengan sumber per atribut

**Files:**
- Create: `src/structcollapse/materials/__init__.py`, `src/structcollapse/materials/catalog.py`, `tests/test_materials.py`
- Modify: `src/structcollapse/api/expansion.py`

**Interfaces:**
- Produces:
  - `ATRIBUT_WAJIB = ("kekuatan","berat","ketahanan_kelembapan","ketahanan_korosi","ketahanan_rayap","ketahanan_kebakaran","perawatan","harga_lokal","dampak_lingkungan")`
  - `AtributMaterial(kunci, label, nilai, keterangan, sumber, sumber_url=None)`
  - `MaterialInfo(slug, nama, kategori, deskripsi, atribut: tuple[AtributMaterial,...])`
  - `MATERIALS` berisi 7 material: `beton`, `baja`, `baja_ringan`, `kayu`, `bambu`, `bata`, `bata_ringan`.
  - `list_materials() -> list[MaterialInfo]`, `get_material(slug) -> MaterialInfo | None`
  - `GET /api/material/katalog` → `list[MaterialOut]`

- [ ] Tes: 7 material ada; setiap material punya 9 atribut wajib; setiap atribut punya nilai, keterangan, dan sumber non-kosong; `harga_lokal` menjelaskan belum ada survei harga dan wajib survei lokal; endpoint 200.
- [ ] Implementasi dan verifikasi.
- [ ] Commit `feat(materials): katalog 7 material dengan sumber tiap atribut`.

### Task 4: Gaya arsitektur + ilustrasi SVG CC0

**Files:**
- Create: `src/structcollapse/architecture/__init__.py`, `src/structcollapse/architecture/styles.py`, `tests/test_architecture.py`
- Create: `web/public/gaya/{tropis,minimalis,industrial,klasik,kontemporer,batak,melayu,minangkabau,joglo}.svg`
- Modify: `src/structcollapse/api/expansion.py`

**Interfaces:**
- Produces:
  - `ArchitectureStyle(slug, nama, kategori, ringkasan, sejarah, ciri_khas, material_umum, respons_iklim, elemen_dekoratif, elemen_struktural, lisensi_gambar="CC0-1.0 (karya orisinal Dexter)", sumber_catatan=...)` with `gambar_url` property `/gaya/{slug}.svg`.
  - 9 slug: `tropis, minimalis, industrial, klasik, kontemporer, batak, melayu, minangkabau, joglo`; kategori `tropis`, `modern`, `nusantara`.
  - `list_styles()`, `get_style(slug)`; `GET /api/arsitektur/gaya`, `GET /api/arsitektur/gaya/{slug}` (404 unknown).

- [ ] Tes: 9 gaya ada; setiap gaya punya sejarah, ciri khas, material, respons iklim, elemen dekoratif dan struktural non-kosong; lisensi menyebut CC0; file SVG ada di `web/public/gaya/`, valid, dan memuat penanda `CC0`; endpoint list/detail/404.
- [ ] Implementasi dan verifikasi.
- [ ] Commit `feat(arsitektur): galeri gaya dan ilustrasi SVG CC0`.

### Task 5: Komposer rekomendasi 2–3 opsi

**Files:**
- Create: `src/structcollapse/recommendation/__init__.py`, `src/structcollapse/recommendation/composer.py`, `tests/test_recommendation.py`
- Modify: `src/structcollapse/api/expansion.py`

**Interfaces:**
- Produces:
  - `RecommendationRequest(luas_m2, jumlah_lantai, tinggi_lantai_m=3.2, provinsi, kabupaten, fungsi="rumah_tinggal", soil=None, status_bahaya=None, preferensi_gaya=(), preferensi_material=(), prices=None)`
  - `RecommendationOption(kode, judul, struktur, material, gaya, gaya_nama, pondasi_indikasi, estimasi_biaya, faktor_biaya, kelebihan, risiko, alasan, data_hilang, tingkat_keyakinan, alasan_keyakinan)`
  - `RecommendationResult(lokasi, opsi, skrining_pondasi, rab_dasar, total_rab_dasar, data_hilang_umum, disclaimer, perkiraan_awal=True, label="perkiraan awal")`
  - `susun_rekomendasi(req) -> RecommendationResult`
  - `POST /api/rekomendasi` payload setara `RecommendationRequest` (soil via `sondir`/`boring`/`muka_air_tanah_m`, `prices` opsional) → `RecommendationOut`.
- Aturan: selalu 3 opsi default (`beton+bata`, `beton+bata ringan`, `baja+bata ringan`); opsi kayu/bambu hanya untuk ≤2 lantai dan preferensi kayu/bambu (menggantikan opsi ketiga); biaya = `total_rab * faktor_biaya` dengan faktor 1.00/1.05/1.20/0.95 yang dijelaskan sebagai asumsi pembanding awal; `rab_dasar` menampilkan baris RAB berjejak; keyakinan `rendah` bila tidak ada data tanah, `sedang` bila ada data tanah (tidak pernah `tinggi` karena belum divalidasi ahli); gaya mengikuti preferensi atau default (tropis/minimalis/industrial).

- [ ] Tes: default 3 opsi dengan field lengkap; tanpa data tanah semua opsi `pondasi_indikasi` menyatakan belum dapat ditentukan dan `tingkat_keyakinan == "rendah"`; dengan data tanah `sedang`; preferensi gaya dipakai; gaya/material tidak dikenal ditolak; harga kustom mengubah biaya; preferensi kayu + 1 lantai memunculkan opsi kayu/bambu; 3 lantai tidak; endpoint validasi 422 untuk angka invalid.
- [ ] Implementasi dan verifikasi.
- [ ] Commit `feat(rekomendasi): komposer 2-3 opsi dengan biaya dan keyakinan`.

### Task 6: Frontend halaman `/tanah` (peta skematis + data tanah/bahaya)

**Files:**
- Create: `web/src/map.ts`, `web/src/map.test.ts`, `web/src/soilForm.ts`, `web/src/soilForm.test.ts`, `web/src/pages/Tanah.tsx`
- Modify: `web/src/types.ts`, `web/src/api.ts`, `web/src/main.tsx`, `web/src/pages/Layout.tsx`, `web/src/styles.css`

**Interfaces:**
- Produces: `koordinatDariKlik(fx, fy) -> {lat, lon}` (batas Indonesia 94.5–141.5 BT, -11.5–6.5 LU); `parseSoilForm(...)`/`bangunPayloadTanah(...)` pure helpers; SVG peta skematis interaktif (klik/tombol titik) + input lat/lon; form data tanah & status bahaya; menampilkan kartu bahaya, tautan sumber resmi, hasil skrining pondasi, data hilang, rujukan SNI 8460, disclaimer.

- [ ] Tes vitest untuk konversi klik & parsing form (angka invalid/kosong/negatif); API client baru; halaman render dan panggil endpoint; build sukses.
- [ ] Implementasi, `npm test`, `npm run build`.
- [ ] Commit `feat(web): halaman tanah dengan peta skematis dan kartu bahaya`.

### Task 7: Frontend halaman `/material` dan `/gaya`

**Files:**
- Create: `web/src/pages/Material.tsx`, `web/src/pages/Gaya.tsx`, `web/src/pages/GayaDetail.tsx`
- Modify: `web/src/types.ts`, `web/src/api.ts`, `web/src/main.tsx`, `web/src/pages/Layout.tsx`, `web/src/pages/Home.tsx`, `web/src/styles.css`

- [ ] `/material`: tabel/kartu perbandingan 7 material untuk 9 atribut, setiap sel menampilkan sumber; `/gaya`: galeri 9 gaya dengan gambar, lisensi; `/gaya/:slug`: detail lengkap (sejarah, ciri, material, iklim, dekoratif vs struktural, lisensi); rute + nav + kartu beranda.
- [ ] `npm test`, `npm run build`; cek HTTP route/static di dist.
- [ ] Commit `feat(web): halaman katalog material dan galeri gaya arsitektur`.

### Task 8: Frontend `/rekomendasi`, dokumentasi, dan verifikasi akhir

**Files:**
- Create: `web/src/pages/Rekomendasi.tsx`, `docs/PHASE3_DEXTER_LIMITATIONS.md`
- Modify: `web/src/api.ts`, `web/src/types.ts`, `web/src/main.tsx`, `web/src/pages/Layout.tsx`, `web/src/pages/Home.tsx`, `web/src/styles.css`, `README.md`, `docs/ROADMAP.md`

- [ ] Form alur lengkap (proyek, lokasi, data tanah, status bahaya opsional, preferensi gaya/material) → `POST /api/rekomendasi`; tampilkan 3 opsi dengan struktur, material, gaya, estimasi biaya + asumsi, kelebihan, risiko, alasan, data hilang, tingkat keyakinan, rujukan pondasi, RAB dasar berjejak, disclaimer.
- [ ] `docs/PHASE3_DEXTER_LIMITATIONS.md`: batasan sumber resmi (izin belum terverifikasi, bukan pengganti peta resmi/ahli geoteknik), ambang penyaringan, katalog sumber edukatif, CC0 illustrations, estimasi biaya berbasis faktor, keyakinan tidak pernah tinggi.
- [ ] README/ROADMAP update env/rute/fase.
- [ ] Verifikasi penuh: pytest, mypy, ruff check/format, vitest, npm build, HTTP smoke via TestClient untuk semua endpoint baru + `dist` file SVG; review subagent; perbaiki temuan; merge/push.
- [ ] Commit `feat(web): halaman rekomendasi dan dokumentasi Fase 3`.
