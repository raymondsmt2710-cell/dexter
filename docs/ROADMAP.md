# Roadmap StructCollapse AI

Status: **Fase 0-3, 4A, 5A, dan 6A selesai**, plus **Fase 1, Fase 2, dan
Fase 3 Dexter selesai** (Fase 1: beranda, panduan 6 komponen, data proyek,
estimasi material, standar SNI, konsultasi. Fase 2: akun & proyek per
pengguna, kalkulator material, RAB per daerah, laporan PDF/Excel, panduan
bergambar, migrasi Alembic. Fase 3: skrining geologi/tanah dengan peta
skematis, katalog 7 material bersumber, galeri 9 gaya arsitektur dengan
ilustrasi CC0, rekomendasi awal 2-3 opsi beserta RAB dasar berjejak).
Rencana di bawah adalah **usulan**, menunggu konfirmasi pemilik proyek
(terutama tujuan: tugas akhir / penelitian / produk, dan target waktu).

Lihat [`RENCANA.md`](../RENCANA.md) untuk rencana produk Dexter secara
keseluruhan (Fase 1-5), [`docs/PHASE1_DEXTER_LIMITATIONS.md`](PHASE1_DEXTER_LIMITATIONS.md),
[`docs/PHASE2_DEXTER_LIMITATIONS.md`](PHASE2_DEXTER_LIMITATIONS.md), dan
[`docs/PHASE3_DEXTER_LIMITATIONS.md`](PHASE3_DEXTER_LIMITATIONS.md)
untuk batasan Dexter.

## Asumsi roadmap

- Pengembangan sambil belajar → **1 fase besar ≈ 1–2 minggu** kalender.
- Perangkat keras: i5-10210U (4 core), 7,8 GB RAM, MX250 2 GB, tanpa Docker.
- Prioritas: **kebenaran fisika** di atas banyaknya fitur.

## Jalur yang diusulkan

### Jalur A — "Skripsi Kuat" (12–16 minggu) — REKOMENDASI

| Minggu | Fase | Definition of Done |
|--------|------|--------------------|
| 1 | 0 ✅ | `pytest` hijau, lint hijau, CI hijau, ADR lengkap |
| 2–3 | 1 ✅ | Pushover 2D; kurva kapasitas cocok hand-calc; drift & gaya dalam |
| 4–5 | 2 ✅ | Urutan kegagalan + DCR + luas keruntuhan keluar & teruji |
| 6 | **3 GATE** ✅ | Selisih vs benchmark < ambang, **terdokumentasi jujur** (analitik + independen; eksperimen belum) |
| 7 | **4A** ✅ | Rangka 3D elastis 6 DOF; validasi analitik + solver independen lulus |
| 8 | 4B | Fiber section 3D; kurva M–φ cocok teoritis |
| 9–10 | **5A** ✅ | FastAPI health/demo/analyze + GUI satu perintah |
| 9–10 | 5B | Antrian + DB + progres WebSocket |
| 11 | **6A** ✅ | Viewer deformasi 3D + panel hasil di browser |
| 11 | 6B | Editor node/element penuh + simpan/muat model |
| 12–13 | 7–8 | LHS + kurva kerapuhan + indeks ketahanan |
| 13–14 | 9 | Cek awal SNI, tiap rule bertanda pasal |
| 15–16 | 13 | Laporan PDF Indonesia dengan guardrail LLM |
| opsional | 10, 12 | Surrogate MLP mini / prototipe rekomendasi |

**Dibuang:** 11 (IFC), 14 (visual puing), 15 (produksi penuh — auth dasar saja).

### Jalur B — "Skripsi Ringkas" (8–10 minggu)

Fase 0 → 1 → 2 → **3 GATE** → 5 (ringkas) → 6 (ringkas) → 13.
Tanpa 3D, tanpa ML, tanpa probabilistik. Paling mungkin **selesai tepat waktu**
karena yang dinilai justru validasi + laporan.

### Jalur C — "Platform Lengkap" (6–9 bulan)

Semua 16 fase. Realistis hanya bila: bukan tugas akhir, atau ada tim, atau
ada server + GPU.

## Gerbang keras (tidak boleh dilewati)

```
Fase 3 (Validasi)  ──────▶  BLOCKER untuk semua fase setelahnya
```

Alasannya: seluruh fase di atasnya (3D, keruntuhan, fragility, ML) dibangun
di atas asumsi bahwa mesin fisika itu benar. Bila Fase 3 gagal, menambah fitur
hanya menumpuk kesalahan. Lihat `docs/adr/0005-testing-and-validation-strategy.md`.

## Kriteria kapan ruang lingkup harus dipangkas

Pangkas segera bila salah satu terjadi:

1. Suatu fase melebihi **2× estimasi waktu** tanpa titik terang.
2. **Fase 3 gagal** dan perbaikan butuh > 2 minggu.
3. Sisa waktu < 3 minggu sementara laporan (Fase 13) belum ada.
   → Laporan dan validasi lebih penting daripada fitur.

## Yang WAJIB ada sebelum sidang/serah terima (minimal)

- [ ] Fase 3 lulus dengan selisih terdokumentasi
- [ ] Laporan PDF Indonesia berisi disclaimer lengkap
- [ ] Setiap klaim AI ditandai "prediksi" + ketidakpastian
- [ ] `structcollapse-doctor` & audit lisensi bersih/terjelaskan
- [ ] Bagian "Keterbatasan" yang jujur di laporan
- [ ] Kode bisa dijalankan ulang dari repo bersih (README teruji)

## Biaya & sumber daya

| Item | Estimasi | Catatan |
|------|----------|---------|
| Komputasi | Rp 0 | Mesin sendiri; Colab gratis bila GPU dibutuhkan |
| Dataset gempa publik | Rp 0 | PEER NGA-West2 (perlu akun), USGS, BMKG |
| LLM (Fase 13) | Rp 0–sedang | Bisa pakai API berbayar atau model lokal kecil |
| Referensi teknis | Rp 0 | ASCE 7, FEMA, GSA/UFC ringkasan publik, buku di perpustakaan |
| Waktu | 12–16 minggu | Asumsi Jalur A |
