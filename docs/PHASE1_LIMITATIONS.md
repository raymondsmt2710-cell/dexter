# Batasan Fase 1 — Baca Sebelum Mempercayai Hasil

> **DISCLAIMER**: Alat bantu analisis awal. Tidak menggantikan perhitungan dan
> pengesahan insinyur sipil bersertifikat.

Fase 1 menghasilkan: analisis gravitasi, gempa statik ekuivalen, pushover
dengan kurva kapasitas, simpangan antar lantai, dan gaya dalam elemen.

Keterbatasan di bawah ini **diketahui, disengaja, dan sebagian akan
diperbaiki di fase berikutnya**. Jangan mengambil keputusan teknik dari
hasil Fase 1.

---

## 1. Tidak ada interaksi Momen–Aksial (M–P) — RISIKO KONSERVATIF

Momen leleh dihitung murni dari lentur:

```
My = S * fy = (b*h^2/6) * fy
```

Gaya aksial **tidak** memperhitungkan pengaruhnya. Kenyataannya, untuk
kolom dengan aksial tekan besar, momen leleh efektif **lebih rendah**
(diagram interaksi M–P). Akibatnya:

> Untuk kolom dengan N > 0,2 · fy · A, hasil Fase 1 **kurang konservatif**
> (kekuatan terlalu tinggi, daktilitas terlalu optimistis).

**Kapan ini penting:** kolom bawah bangunan tinggi, atau kolom dengan
beban gravitasi besar. **Perbaikan:** Fase 4 (fiber section dengan diagram
interaksi).

**PERLU VERIFIKASI:** untuk proyek Anda, bandingkan My dari Fase 1 dengan
diagram interaksi penampang yang sebenarnya.

---

## 2. Beban merata dikonversi ke beban nodal ekivalen

Beban merata `q` pada elemen panjang `L` menjadi `q·L/2` di tiap ujungnya.

| Besaran | Ketelitian |
|---------|-----------|
| Reaksi tumpuan | **Tepat** (konservasi gaya) |
| Gaya aksial kolom | **Tepat** |
| Momen ujung balok sederhana | **Tepat** |
| Momen tengah bentang | **Kurang teliti** |
| Lendutan lokal | **Kurang teliti** |

**Perbaikan:** pakai `eleLoad -type -beamUniform` (Fase 2).

---

## 3. Gempa hanya statik ekuivalen

- Belum ada analisis spektrum respons, belum ada riwayat waktu (time history).
- Belum ada IDA (incremental dynamic analysis) — Fase 8.
- **Semua parameter gempa adalah masukan pengguna.** Tidak ada nilai peta
  gempa bawaan (aturan anti-halusinasi). Angka di `examples/` adalah angka uji.
- Faktor pembesaran simpangan `Cd` untuk batas drift **belum diterapkan**.

---

## 4. Model 2D, satu bidang, denah dianggap simetris

- Belum ada torsi, belum ada diaphragm.
- Gaya lateral dibagi rata ke node satu elevasi. Sah hanya untuk denah
  beraturan & simetris.
- Satu penampang untuk semua elemen (tidak ada variasi kolom/balok).

---

## 5. Sendi plastis: model, bukan kenyataan

Lihat [ADR-0009](adr/0009-nonlinear-modeling-strategy.md) untuk detail penuh.

| Aspek | Nilai / metode | Status |
|-------|----------------|--------|
| Momen leleh `My = S·fy` | teori lentur murni | terverifikasi (4% vs teori) |
| Kekakuan awal | `3EI/H³` | terverifikasi (0,4%) |
| Panjang sendi plastis `lp` | `min(0,5h; 0,1L)` | **heuristik**, PERLU VERIFIKASI |
| Hardening | `1e-4 × E·I` | dikalibrasi terhadap teori |
| Batas rotasi plastis | `6 × theta_y` | **asumsi**, PERLU VERIFIKASI |

**PERLU VERIFIKASI:** batas rotasi plastis untuk penilaian kinerja
(Immediate Occupancy / Life Safety / Collapse Prevention) harus diambil
dari **FEMA 356 Tabel 5-1** atau standar yang berlaku, bukan dari angka
asumsi 6,0.

---

## 6. Daktilitas bergantung metode leleh

Dua metode dilaporkan karena hasilnya berbeda:

| Metode | Deskripsi |
|--------|-----------|
| `secant_75` | kekakuan sekant di 0,75·V_max |
| `equal_energy` | bilinear dengan luas sama |

Pada bangunan contoh, keduanya memberi `d_y` 2,61 mm vs 2,20 mm (~19%
beda). Ini **ketidakpastian definisi**, bukan bug. Laporan menampilkan
keduanya agar terlihat.

**PERLU VERIFIKASI:** standar yang dipakai proyek Anda mungkin
mewajibkan metode tertentu.

---

## 7. Kurva kapasitas butuh resolusi langkah yang memadai

Titik leleh kantilever uji hanya ~0,58 mm. Bila langkah pushover pertama
1 mm, langkah pertama **sudah melewati leleh**, dan kekakuan awal yang
terukur menjadi kekakuan pasca-leleh.

**Panduan:** `initial_step` ≤ 1/10 dari perkiraan perpindahan leleh.
Bila kurva terlihat "patah" atau `V_y = V_max`, kemungkinan langkah
terlalu besar.

---

## 8. Gaya geser elemen tidak dilaporkan

`basicForce` OpenSees tidak menyimpan gaya geser → diisi 0. Momen ujung
dan aksial tersedia dan terverifikasi.

---

## 9. Konvensi tanda hasil

| Besaran | Konvensi |
|---------|----------|
| Aksial | positif = **TARIK**, negatif = **TEKAN** (dari `basicForce`) |
| Momen ujung | sistem "basic" elemen; aman untuk perbandingan relatif |
| Perpindahan | global: X ke kanan, Y ke atas, rotasi CCW positif |
| Rotasi sendi | **plastis** (sudah dikurangi rotasi leleh), rad |

> Catatan: `localForce` memakai tanda **terbalik** untuk aksial (positif =
> tekan). Ini sudah diverifikasi lewat pengujian dan menjadi alasan memakai
> `basicForce`.

---

## 10. Keseimbangan diperiksa otomatis, kebenaran tidak dijamin

Setiap analisis gravitasi memeriksa `ΣR_y = ΣW`. Bila gagal → ada bug.
Ini pengaman dasar, **bukan** jaminan hasil benar.

---

## Yang SUDAH terverifikasi otomatis (205 tes)

| Yang diperiksa | Cara | Toleransi |
|---|---|---|
| Deformasi aksial kolom | `δ = PL/(AE)` | 1e-6 relatif |
| Reaksi balok sederhana | `R = qL/2` | 1e-9 relatif |
| Keseimbangan global | `ΣR = ΣW` | 1e-6 relatif |
| Momen ujung balok sendi-rol | harus nol | 1e-6 absolut |
| Geser dasar gempa | `ΣR_x = ΣV` | 1e-9 relatif |
| Matriks transformasi | `T·Tᵀ = I` | 1e-12 |
| Distribusi gaya lantai | `w·h^k / Σ(w·h^k)` | 1e-12 |
| **Kekakuan kantilever (sendi plastis)** | `3EI/H³` | **5%** |
| **Kekuatan leleh kantilever** | `My/H` | **10%** |
| **Invarians skala gaya referensi** | dua skala → kurva sama | 2% |
| Properti penampang | `S=bh²/6`, `Z=bh²/4`, `Mp/My=1,5` | 1e-12 |
| Titik leleh kurva bilinear | dua metode → `(d_y, V_y)` eksak | 10-15% |

---

## Yang BELUM terverifikasi (jujur)

1. **Tidak ada perbandingan dengan eksperimen laboratorium.** Fase 3
   direncanakan untuk itu, tetapi benchmark literatur bukan pengujian nyata.
2. **Tidak ada perbandingan dengan software komersial tervalidasi.** Bila
   pembimbing Anda punya akses, ini verifikasi paling bernilai.
3. **Model 3D belum ada sama sekali.**
4. **Perilaku siklik (gempa berulang) belum diuji.** Model `Hardening`
   dengan `H_kin = 0` tidak menangkap efek Bauschinger. Untuk analisis
   siklik, set `hardening_ratio_kin > 0` — tetapi belum divalidasi.
5. **Keruntuhan progresif belum ada** (Fase 2).
