# ADR-0010: Analisis kolom hilang — statik iteratif dengan DCR

- **Status**: Accepted
- **Tanggal**: 2026-01-02
- **Terkait**: ADR-0009 (sendi plastis), ADR-0005 (validasi)

## Konteks

Fase 2 harus menjawab pertanyaan: **"Jika satu kolom hilang, apakah
kegagalan menjalar menjadi keruntuhan progresif?"**

Ada beberapa cara menjawabnya:

1. **Analisis dinamis riwayat waktu**: hapus kolom dalam waktu singkat,
   hitung respons inersia. Paling mendekati kenyataan, tetapi mahal dan
   membutuhkan data redaman, massa, dan riwayat waktu yang tidak tersedia.
2. **Analisis statik dengan faktor dinamis (DLF)**: hapus kolom, kalikan
   beban gravitasi dengan faktor, analisis statik. Ini prosedur GSA/UFC.
3. **Analisis elastis + cek DCR sekali jalan**: cepat, tetapi tidak
   menangkap propagasi karena elemen yang gagal tidak dihapus.
4. **Pushdown / beban vertikal bertahap sampai gagal**: memberi kurva
   kapasitas vertikal, tetapi bukan prosedur standar untuk kolom hilang.

Kendala: mesin 4 core / 7,8 GB (ADR-0006), dan Fase 7 akan menjalankan
banyak skenario. Model 2D dengan sendi plastis sudah tersedia dari Fase 1.

## Keputusan

**Pakai opsi 2: analisis statik iteratif dengan DLF, DCR lentur, dan
penghapusan elemen yang gagal.**

Alur satu skenario:

```
1. beban gravitasi x DLF
2. bangun model tanpa kolom skenario
3. analisis gravitasi nonlinear (LoadControl bertahap)
4. cek perpindahan nodal; bila > 10% tinggi -> runtuh (hasil tidak valid)
5. hitung DCR = max(|M_i|, |M_j|) / Mp dan rotasi plastis setiap elemen
6. elemen dengan DCR > 1 atau rotasi > 6*theta_y dihapus
7. ulangi 2-6 sampai stabil / runtuh / batas iterasi
```

Keputusan rinci:

| Aspek | Nilai default | Alasan |
|-------|---------------|--------|
| Metode penghapusan | seketika | Prosedur GSA/UFC *alternate load path* |
| DLF | 2.0 | Konvensi GSA untuk analisis statik nonlinear; **PERLU VERIFIKASI** |
| Kriteria elemen | DCR > 1 atau rotasi > 6 theta_y | DCR mudah dijelaskan; rotasi menangkap daktilitas lokal |
| Kapasitas lentur | `Mp = Z*fy` | Batas atas kapasitas penampang; `My` terlalu dini |
| Ambang keruntuhan | 20% elemen tambahan gagal | Pilihan konservatif; **PERLU VERIFIKASI** |
| Batas perpindahan | 10% tinggi | Pengaman hasil tidak fisik, bukan kriteria kinerja |
| Iterasi maksimum | 10 | Cukup untuk bangunan MVP; mencegah loop tak berujung |

## Temuan pengujian yang mengubah implementasi

| # | Gejala | Penyebab | Perbaikan |
|---|--------|----------|-----------|
| 1 | Node yatim membuat matriks singular | Node tanpa elemen aktif tetap dibuat di OpenSees | Node aktif = node terhubung elemen aktif + tumpuan |
| 2 | `eleResponse` elemen terhapus error | `_collect` masih meloop semua elemen model | Iterasi hanya elemen aktif |
| 3 | Beban pada node yatim menghilang tanpa catatan | `run_gravity` memfilter beban | Catatan eksplisit di hasil |
| 4 | Solver "konvergen" dengan sway 14 m dan aksial 17.000 kN | Newton menemukan solusi jauh pada struktur yang sudah menjadi mekanisme | Batas perpindahan 10% tinggi -> status runtuh, DCR tidak dipercaya |
| 5 | DLF 2.0 gagal di increment 0.2 | Pembebanan satu langkah terlalu kasar | `gravity_load_steps` (default 10) + `LoadControl` bertahap |
| 6 | Skenario kecil (4 elemen) langsung "runtuh" karena 1/4 > 20% | Ambang fraksi dihitung dari seluruh elemen | Fraksi memakai **kegagalan tambahan**, bukan kolom skenario; model uji memakai ambang lebih longgar |

## Alternatif yang ditolak

| Alternatif | Alasan ditolak |
|-----------|----------------|
| Dinamis riwayat waktu | Butuh massa, redaman, dan durasi penghapusan yang tidak diketahui; 10-100x lebih mahal; ditunda ke Fase 8. |
| Elastis + DCR sekali | Tidak menangkap propagasi; bertentangan dengan tujuan Fase 2. |
| Hapus elemen tanpa analisis ulang | Hanya menghitung kegagalan lokal, bukan progresif. |
| Pushdown vertikal | Bukan prosedur standar kolom hilang; sulit dibandingkan dengan GSA/UFC. |
| Elemen gagal langsung dihapus tanpa cek perpindahan | Menghasilkan angka DCR dari solusi tidak fisik (temuan #4). |

## Konsekuensi

**Positif**
- Cepat: satu skenario bangunan 3 lantai selesai dalam hitungan detik.
- Menangkap propagasi: elemen yang gagal benar-benar dihapus dan dianalisis ulang.
- Transparan: setiap iterasi, DCR, dan alasan kegagalan diekspor ke CSV.
- Menolak hasil tidak fisik lewat batas perpindahan.

**Negatif / harus dijaga**
- **Bukan dinamis.** DLF 2.0 adalah pengganti kasar efek inersia.
- **DCR hanya lentur.** Aksial, geser, tekuk lokal, dan sambungan tidak dinilai.
- **Fraktur sempurna.** Tidak ada kontak, runtuhan, atau catenary.
- **Model 2D.** Torsi dan diafragma tidak ada.
- **Ambang 20% dan 6 theta_y adalah asumsi.** Harus diverifikasi terhadap
  GSA/UFC, FEMA 356, atau standar proyek.
- **Belum divalidasi terhadap eksperimen/software komersial.** Ini gerbang
  Fase 3; Fase 4 tidak boleh dimulai sebelum validasi lolos.

## Referensi

- GSA (2003/2016), *Progressive Collapse Analysis and Design Guidelines*.
- UFC 4-023-03, *Design of Buildings to Resist Progressive Collapse*.
- Starossek, U. (2009), *Progressive Collapse of Structures*.
- Ellingwood, B.R. & Dusenberry, D.O. (2005), "Building design for abnormal
  loads and progressive collapse", *Computer-Aided Civil and Infrastructure
  Engineering* 20(3):194-205.
- Scott, M.H. & Fenves, G.L. (2006), "Plastic Hinge Integration Methods for
  Force-Based Beam-Column Elements", *J. Struct. Eng.* 132(2):244-252.
