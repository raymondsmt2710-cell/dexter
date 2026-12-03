# LAPORAN VALIDASI — StructCollapse AI

> **DISCLAIMER:** StructCollapse AI adalah alat bantu analisis awal untuk edukasi dan penelitian. Hasil simulasi TIDAK menggantikan analisis oleh insinyur sipil struktural bersertifikat. Jangan gunakan hasil ini sebagai satu-satunya dasar keputusan desain atau keselamatan bangunan.

**Status keseluruhan:** ✅ LULUS
**Kasus lulus:** 5 dari 5
**Kasus gagal:** 0
**Dibuat:** 2026-12-03 09:44

Dokumen ini dihasilkan otomatis oleh `python -m structcollapse.validation`. Angka di bawah berasal dari eksekusi nyata, bukan perkiraan.

---

## Ringkasan

| # | Kasus | Jenis | Status | Selisih maks | Referensi |
|---|-------|-------|--------|-------------:|-----------|
| 1 | Kantilever lateral | analitik | ✅ LULUS | 0.00% | Gere & Goodno, Mechanics of Materials: delta = P L^3 / (3 E I), theta = P L^2 / (2 E I), M = P L |
| 2 | Kantilever aksial | analitik | ✅ LULUS | 0.00% | Gere & Goodno, Mechanics of Materials: delta = P L / (E A); gaya aksial tekan = -P |
| 3 | Balok sederhana beban titik tengah | analitik | ✅ LULUS | 0.00% | Gere & Goodno, Mechanics of Materials: delta = P L^3 / (48 E I), M_tengah = P L / 4 |
| 4 | Portal satu bentang: pembanding independen | pembanding | ✅ LULUS | 0.00% | McGuire, Gallagher & Ziemian, Matrix Structural Analysis; solver referensi internal (direct stiffness, NumPy) |
| 5 | Pushover kantilever: kekakuan awal & beban leleh | nonlinear | ✅ LULUS | 1.45% | Gere & Goodno (kekakuan awal); Scott & Fenves (2006) untuk integrasi sendi plastis; FEMA 356/ASCE 41 (konsep sendi) |

## Rincian

### 1. Kantilever lateral (`kantilever_lateral`)

- **Jenis:** analitik
- **Referensi:** Gere & Goodno, Mechanics of Materials: delta = P L^3 / (3 E I), theta = P L^2 / (2 E I), M = P L
- **Status:** ✅ LULUS

| Pemeriksaan | Nilai acuan | Hasil | Selisih | Toleransi | Status |
|-------------|------------:|------:|--------:|----------:|--------|
| perpindahan lateral ujung (m) | 0.000144 | 0.000144 | 0.00% | 0.0001% | lulus |
| rotasi ujung (rad) | -7.2e-05 | -7.2e-05 | 0.00% | 0.0001% | lulus |
| momen dasar (N*m) | 30000 | 30000 | 0.00% | 0.0001% | lulus |
| reaksi horizontal (N) | -10000 | -10000 | 0.00% | 0.0001% | lulus |
| reaksi momen (N*m) | 30000 | 30000 | 0.00% | 0.0001% | lulus |

### 2. Kantilever aksial (`kantilever_aksial`)

- **Jenis:** analitik
- **Referensi:** Gere & Goodno, Mechanics of Materials: delta = P L / (E A); gaya aksial tekan = -P
- **Status:** ✅ LULUS

| Pemeriksaan | Nilai acuan | Hasil | Selisih | Toleransi | Status |
|-------------|------------:|------:|--------:|----------:|--------|
| perpindahan aksial ujung (m) | -0.0001 | -0.0001 | 0.00% | 0.0001% | lulus |
| gaya aksial (tarik positif) (N) | -1e+06 | -1e+06 | 0.00% | 0.0001% | lulus |
| reaksi vertikal (N) | 1e+06 | 1e+06 | 0.00% | 0.0001% | lulus |

### 3. Balok sederhana beban titik tengah (`balok_sederhana`)

- **Jenis:** analitik
- **Referensi:** Gere & Goodno, Mechanics of Materials: delta = P L^3 / (48 E I), M_tengah = P L / 4
- **Status:** ✅ LULUS

| Pemeriksaan | Nilai acuan | Hasil | Selisih | Toleransi | Status |
|-------------|------------:|------:|--------:|----------:|--------|
| perpindahan vertikal tengah (m) | -7.2e-05 | -7.2e-05 | 0.00% | 0.0001% | lulus |
| reaksi kiri (N) | 5000 | 5000 | 0.00% | 0.0001% | lulus |
| reaksi kanan (N) | 5000 | 5000 | 0.00% | 0.0001% | lulus |
| momen ujung elemen kiri (N*m) | 15000 | 15000 | 0.00% | 0.0001% | lulus |
| momen ujung elemen kanan (N*m) | -15000 | -15000 | 0.00% | 0.0001% | lulus |

### 4. Portal satu bentang: pembanding independen (`portal_pembanding`)

- **Jenis:** pembanding
- **Referensi:** McGuire, Gallagher & Ziemian, Matrix Structural Analysis; solver referensi internal (direct stiffness, NumPy)
- **Status:** ✅ LULUS

| Pemeriksaan | Nilai acuan | Hasil | Selisih | Toleransi | Status |
|-------------|------------:|------:|--------:|----------:|--------|
| perpindahan horizontal node 3 (m) | 9.73028e-05 | 9.73028e-05 | 0.00% | 0.0001% | lulus |
| perpindahan vertikal node 4 (m) | -4.02522e-06 | -4.02522e-06 | 0.00% | 0.0001% | lulus |
| rotasi node 3 (rad) | -2.2697e-05 | -2.2697e-05 | 0.00% | 0.0001% | lulus |
| reaksi horizontal node 1 (N) | -10072.8 | -10072.8 | 0.00% | 0.0001% | lulus |
| momen dasar kolom 1 (N*m) | 21680.5 | 21680.5 | 0.00% | 0.0001% | lulus |

### 5. Pushover kantilever: kekakuan awal & beban leleh (`pushover_kantilever`)

- **Jenis:** nonlinear
- **Referensi:** Gere & Goodno (kekakuan awal); Scott & Fenves (2006) untuk integrasi sendi plastis; FEMA 356/ASCE 41 (konsep sendi)
- **Status:** ✅ LULUS
- **Catatan:** Alasan berhenti: target_reached

| Pemeriksaan | Nilai acuan | Hasil | Selisih | Toleransi | Status |
|-------------|------------:|------:|--------:|----------:|--------|
| kekakuan awal (N/m) | 6.94444e+07 | 6.91942e+07 | 0.36% | 5% | lulus |
| geser dasar maksimum (N) | 40000 | 40578.3 | 1.45% | 10% | lulus |

---

## Batasan validasi ini

- **Belum** ada perbandingan dengan eksperimen laboratorium.
- **Belum** ada perbandingan dengan software komersial (SAP2000, ETABS, ABAQUS, ANSYS).
- Kasus elastis menguji implementasi dan assembling elemen, bukan teori nonlinear.
- Kasus pushover hanya memeriksa kekakuan awal dan beban leleh; bentuk kurva pasca-leleh belum divalidasi.
- Model 2D, penampang seragam. Solver referensi tidak memakai P-Delta.
- Validasi ini **tidak** membuktikan bangunan aman. Ini hanya memeriksa apakah program menghitung kasus yang jawabannya diketahui.

Validasi terhadap eksperimen dan software komersial adalah pekerjaan lanjutan yang belum diselesaikan. Jangan menyatakan hasil ini sebagai bukti keselamatan struktur.

---

**DISCLAIMER:** StructCollapse AI adalah alat bantu analisis awal untuk edukasi dan penelitian. Hasil simulasi TIDAK menggantikan analisis oleh insinyur sipil struktural bersertifikat. Jangan gunakan hasil ini sebagai satu-satunya dasar keputusan desain atau keselamatan bangunan.
