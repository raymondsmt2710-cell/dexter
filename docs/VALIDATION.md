# Validasi Fase 3 — Apa yang Sudah dan Belum Dibuktikan

> **DISCLAIMER:** Alat bantu analisis awal. Tidak menggantikan perhitungan dan
> pengesahan insinyur sipil bersertifikat.

Dokumen ini menjelaskan **cara** program diuji, bukan hanya hasilnya.
Laporan angka mentah ada di [`VALIDATION_REPORT.md`](VALIDATION_REPORT.md),
yang dibuat otomatis setiap kali benchmark dijalankan.

---

## 1. Verifikasi vs validasi

Dua istilah ini sering tertukar:

| Istilah | Pertanyaan | Contoh |
|---------|-----------|--------|
| **Verifikasi** | "Apakah program menghitung persamaan yang kita maksud dengan benar?" | Membandingkan hasil dengan rumus balok yang sudah diketahui |
| **Validasi** | "Apakah persamaan/model itu mewakili kenyataan?" | Membandingkan dengan uji laboratorium atau bangunan nyata |

Fase 3 mengerjakan **verifikasi** secara serius, dan **validasi** baru
sebagian kecil. Ini penting supaya tidak ada klaim berlebihan.

---

## 2. Tiga tingkat pembanding

| Tingkat | Pembanding | Kekuatan | Kelemahan |
|---------|-----------|----------|-----------|
| 1 | Rumus analitik | Tidak bisa "ikut salah" bersama program | Hanya untuk kasus sederhana |
| 2 | Implementasi independen | Bisa menguji rangka kompleks | Bisa berbagi asumsi teori yang sama |
| 3 | Eksperimen / software komersial | Mendekati kenyataan | Mahal, butuh data, tidak selalu tersedia |

Fase 3 menyelesaikan **tingkat 1 dan 2**. Tingkat 3 **belum**.

---

## 3. Yang sudah dikerjakan

### 3.1 Solver referensi independen

`src/structcollapse/validation/reference.py` adalah implementasi kedua
metode kekakuan langsung (direct stiffness method) memakai NumPy. Ia tidak
memakai OpenSees dan tidak berbagi kode numerik dengan mesin utama.

Tujuannya: jika dua implementasi independen memberi jawaban sama, besar
kemungkinan implementasinya benar.

### 3.2 Kasus benchmark

| Kasus | Jenis | Yang diuji |
|-------|-------|-----------|
| Kantilever lateral | analitik | Kekakuan lentur, rotasi, momen, reaksi |
| Kantilever aksial | analitik | Kekakuan aksial, tanda gaya, reaksi |
| Balok sederhana | analitik | Assembling 2 elemen, reaksi, momen |
| Portal 1 bentang | pembanding | Rangka kompleks vs solver NumPy |
| Pushover kantilever | nonlinear | Kekakuan awal & beban leleh |

Semua definisi kasus ada di `src/structcollapse/validation/benchmarks.py`.

### 3.3 Hasil

| Kasus | Selisih maks | Toleransi | Status |
|-------|-------------:|----------:|--------|
| Kantilever lateral | 0.00% | 0.0001% | LULUS |
| Kantilever aksial | 0.00% | 0.0001% | LULUS |
| Balok sederhana | 0.00% | 0.0001% | LULUS |
| Portal pembanding | 0.00% | 0.0001% | LULUS |
| Pushover kantilever | 1.45% | 5–10% | LULUS |

Angka di atas berasal dari eksekusi nyata pada 2026-12-03, bukan perkiraan.

---

## 4. Mengapa selisih 0,00% bukan keajaiban

Untuk beban titik pada nodal, elemen Euler-Bernoulli memberi **solusi
eksak di titik nodal**. OpenSees dan solver referensi menyelesaikan sistem
persamaan diskrit yang sama. Jadi selisih mesin mendekati nol adalah hasil
yang diharapkan.

Yang **dibuktikan** oleh angka ini:
- assembling matriks kekakuan benar,
- transformasi lokal-global benar,
- penerapan tumpuan dan beban benar,
- konvensi tanda konsisten.

Yang **tidak** dibuktikan:
- teori balok itu cocok untuk bangunan nyata,
- perilaku nonlinear benar,
- keruntuhan progresif realistis.

---

## 5. Mengapa toleransi berbeda

| Jenis | Toleransi | Alasan |
|-------|-----------|--------|
| Elastis analitik | 1e-6 (0.0001%) | Solusi nodal eksak; selisih besar berarti bug |
| Elastis pembanding | 1e-6 | Dua implementasi menyelesaikan persamaan sama |
| Pushover kekakuan | 5% | Integrasi sendi plastis numerik, ada diskretisasi |
| Pushover kekuatan | 10% | Lokalisasi plastisitas dan definisi leleh mendekati |

Toleransi **tidak boleh dilonggarkan** hanya agar tes hijau. Bila gagal,
selidiki penyebabnya dulu.

---

## 6. Yang belum divalidasi

1. **Eksperimen laboratorium.** Belum ada perbandingan dengan uji balok,
   kolom, atau subassemblage.
2. **Software komersial.** Belum ada perbandingan dengan SAP2000, ETABS,
   ABAQUS, atau ANSYS.
3. **Kurva pushover pasca-leleh.** Yang diperiksa baru kekakuan awal dan
   beban leleh.
4. **Keruntuhan progresif.** Prosedur Fase 2 belum dibandingkan dengan
   benchmark GSA/UFC atau eksperimen kolom hilang.
5. **3D, torsi, diafragma.** Belum ada.
6. **P-Delta pada solver referensi.** Solver referensi elastis linier;
   OpenSees memakai P-Delta pada model sendi plastis.

Karena itu, hasil Fase 3 **tidak boleh** dipakai untuk menyatakan bangunan
aman atau runtuh.

---

## 7. Cara menjalankan

```powershell
# dari D:\dexter, venv aktif
python -m structcollapse.validation
python -m structcollapse.validation --out docs/VALIDATION_REPORT.md

# atau setelah install editable
structcollapse-validate --out docs/VALIDATION_REPORT.md
```

Kode keluar:
- `0` = semua kasus lulus,
- `1` = ada kasus gagal.

Kegagalan adalah **temuan**, bukan crash. Laporan tetap ditulis.

---

## 8. Cara membaca laporan

1. Lihat **status keseluruhan** di atas.
2. Lihat tabel ringkasan: kasus mana yang gagal dan seberapa besar.
3. Baca **batasan** di bagian bawah sebelum memakai angka.
4. Jangan hanya melihat "LULUS"; lihat juga **apa yang tidak diuji**.

---

## 9. Kapan hasil Fase 3 tidak boleh dipakai

- Untuk menyatakan bangunan aman.
- Untuk menyetujui desain.
- Untuk menggantikan insinyur bersertifikat.
- Untuk bangunan nyata dengan denah tidak beraturan.
- Untuk bangunan tinggi dengan P-Delta besar.
- Untuk material yang sudah rusak (korosi, kebakaran).

Gunakan untuk **belajar** dan **menyaring** kasus yang perlu diperiksa lebih
teliti.

---

## 10. Referensi

- Gere, J.M. & Goodno, B.J., *Mechanics of Materials*.
- McGuire, W., Gallagher, R.H. & Ziemian, R.D., *Matrix Structural Analysis*.
- Cook, R.D. et al., *Concepts and Applications of Finite Element Analysis*.
- Scott, M.H. & Fenves, G.L. (2006), *J. Struct. Eng.* 132(2):244–252.
- FEMA 356 / ASCE 41 (konsep sendi plastis; **PERLU VERIFIKASI** edisi).
- GSA (2016), *Progressive Collapse Analysis and Design Guidelines*.
- UFC 4-023-03, *Design of Buildings to Resist Progressive Collapse*.
