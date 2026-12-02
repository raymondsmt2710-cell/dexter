# ADR-0006: Anggaran komputasi & batas perangkat keras

- **Status**: Accepted
- **Tanggal**: 2026-01-01

## Konteks

Perangkat keras yang terdeteksi (`structcollapse-doctor`):

- CPU: Intel Core i5-10210U, 4 core / 8 thread, 1,6 GHz (base)
- RAM: 7,8 GB
- GPU: NVIDIA GeForce MX250 (2 GB VRAM, arsitektur Pascal, CUDA lemah)
- Penyimpanan: ~330 GB bebas
- OS: Windows 11

Ini perangkat kelas laptop tipis 2019, bukan workstation. Visi akhir mencakup
IDA (Incremental Dynamic Analysis), ribuan skenario multi-bahaya, model 3D
nonlinear, dan surrogate model GNN. **Sebagian dari itu tidak realistis di
mesin ini**, dan lebih baik dinyatakan sekarang daripada menjadi kejutan di
Fase 8.

## Estimasi kasar biaya komputasi

Angka ini adalah **perkiraan orde besar**, bukan janji. Harus diukur ulang
pada model nyata dan dicatat sebelum memulai fase terkait.

| Pekerjaan | Model | Perkiraan waktu/run | Kelayakan |
|-----------|-------|---------------------|-----------|
| Analisis statik linier 2D | 3 lantai x 2 bentang | < 0,1 s | Sangat layak |
| Pushover 2D, 200 langkah | 5 lantai | 1-5 s | Layak |
| Analisis nonlinear 2D + fiber | 5 lantai | 5-30 s | Layak |
| Kolom hilang (satu skenario) | 3D sederhana | 30-120 s | Layak |
| Time history 2D (1 rekaman) | 5-10 lantai | 1-10 menit | Layak, hati-hati |
| IDA 2D (20 skala x 1 rekaman) | 5 lantai | 30 menit - 3 jam | Layak untuk studi kecil |
| Monte Carlo 1000 sampel 2D | 5 lantai | 2-8 jam | Layak semalam |
| Skenario 3D nonlinear ratusan run | 5 lantai | hari | **Tidak realistis** |
| Training GNN surrogate | dataset 10⁴ | hari di MX250 | **Tidak realistis** |

Catatan: OpenSeesPy sebagian besar single-threaded untuk satu analisis.
Paralelisasi dilakukan dengan **menjalankan banyak proses** (satu per core),
bukan dengan threading.

## Keputusan

1. **Tahap pengembangan di mesin ini difokuskan 2D.** Model 3D (Fase 4)
   dikembangkan dan divalidasi pada model kecil (2-3 lantai, 1-2 bentang).
2. **Dataset ML dibatasi**: target 1.000-5.000 sampel dari model 2D/sederhana.
   Model ML dimulai dengan **MLP tabular** (bukan GNN), karena MLP jauh lebih
   murah dan cukup untuk membangun metodologi. GNN hanya bila dataset dan
   waktu memungkinkan.
3. **Training ML di CPU** (atau Google Colab gratis bila GPU dibutuhkan).
   Arsitektur harus tetap kecil: target < 1 juta parameter.
4. **Paralelisasi lewat proses** (`multiprocessing` / `concurrent.futures`),
   jumlah worker = jumlah core fisika (4), bukan 8 (hindari thrashing).
5. **Setiap fase wajib mencatat waktu eksekusi nyata** ke
   `docs/PERFORMANCE_LOG.md`. Ini mencegah perkiraan optimistis berulang.
6. **Batasan dinyatakan di UI/laporan**: hasil yang butuh berjam-jam
   dijalankan lewat antrian (Fase 5), bukan secara sinkron di request HTTP.

## Alternatif yang ditolak

| Alternatif | Alasan ditolak |
|-----------|----------------|
| Mengandalkan GPU MX250 untuk training | 2 GB VRAM & CUDA lemah; lebih lambat dari CPU untuk model kecil |
| Menargetkan dataset 10⁵ sampel | Berhari-hari komputasi; tidak sepadan untuk skripsi |
| Menunda semua keputusan kinerja ke akhir | Risiko besar: bisa menemukan Fase 8 mustahil saat sudah terlambat |
| Sewa cloud GPU sekarang | Biaya tanpa manfaat sebelum dataset ada |
| Mengurangi jumlah fase secara diam-diam | Tidak jujur; pilihan harus eksplisit dan disetujui |

## Konsekuensi

**Positif**
- Ekspektasi realistis; tidak ada kejutan di Fase 8.
- Prioritas jelas: kebenaran fisika (2D) di atas kemegahan visual (3D).
- ML dimulai dari yang murah (MLP), bukan yang menarik (GNN).

**Negatif / harus dijaga**
- **INI BATAS NYATA.** Bila Anda membutuhkan IDA penuh, model 3D besar, atau
  surrogate GNN untuk publikasi, opsi realistisnya:
  (a) gunakan HPC kampus / server lab pembimbing,
  (b) Google Colab / Kaggle untuk training ML saja,
  (c) persempit pertanyaan penelitian ke 2D (ini sah dan sering lebih
      dihargai karena lebih fokus),
  (d) batasi dataset dan akui keterbatasannya secara eksplisit.
- Perkiraan waktu di atas **belum diukur**. Bila pengukuran nyata jauh lebih
  lambat, ruang lingkup harus dipangkas lagi.
