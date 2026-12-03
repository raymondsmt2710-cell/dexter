# LAPORAN VALIDASI 3D — StructCollapse AI

> **DISCLAIMER:** StructCollapse AI adalah alat bantu analisis awal untuk edukasi dan penelitian. Hasil simulasi TIDAK menggantikan analisis oleh insinyur sipil struktural bersertifikat. Jangan gunakan hasil ini sebagai satu-satunya dasar keputusan desain atau keselamatan bangunan.

**Status keseluruhan:** ✅ LULUS
**Kasus lulus:** 6 dari 6
**Kasus gagal:** 0
**Dibuat:** 2026-12-03 09:43

Dokumen ini dihasilkan otomatis oleh `python -m structcollapse.validation --suite 3d`. Angka di bawah berasal dari eksekusi nyata, bukan perkiraan.

---

## Ringkasan

| # | Kasus | Jenis | Status | Selisih maks | Referensi |
|---|-------|-------|--------|-------------:|-----------|
| 1 | Kantilever 3D aksial | analitik | ✅ LULUS | 0.00% | Gere & Goodno, Mechanics of Materials: delta = P L / (E A) |
| 2 | Kantilever 3D lentur bidang X-Y | analitik | ✅ LULUS | 0.00% | Gere & Goodno, Mechanics of Materials: delta = P L^3 / (3 E Iz), theta = P L^2 / (2 E Iz) |
| 3 | Kantilever 3D lentur bidang X-Z | analitik | ✅ LULUS | 0.00% | Gere & Goodno, Mechanics of Materials: delta = P L^3 / (3 E Iy), theta = -P L^2 / (2 E Iy) |
| 4 | Kantilever 3D torsi | analitik | ✅ LULUS | 0.00% | Timoshenko & Goodier, Theory of Elasticity: phi = T L / (G J), G = E / (2(1+nu)) |
| 5 | Portal 3D vs solver referensi | pembanding | ✅ LULUS | 0.00% | Solver referensi direct stiffness 3D (NumPy) yang tidak memakai OpenSees; McGuire et al., Matrix Structural Analysis. |
| 6 | Ekuivalensi rangka planar 2D vs 3D | pembanding | ✅ LULUS | 0.00% | Solver referensi 2D Fase 3 (NumPy); kasus identik secara matematis bila DOF luar bidang ditahan. |

## Rincian

### 1. Kantilever 3D aksial (`kantilever3d_aksial`)

- **Jenis:** analitik
- **Referensi:** Gere & Goodno, Mechanics of Materials: delta = P L / (E A)
- **Status:** ✅ LULUS

| Pemeriksaan | Nilai acuan | Hasil | Selisih | Toleransi | Status |
|-------------|------------:|------:|--------:|----------:|--------|
| perpindahan aksial ujung (m) | 1e-06 | 1e-06 | 0.00% | 0.0001% | lulus |
| reaksi aksial dasar (N) | -10000 | -10000 | 0.00% | 0.0001% | lulus |
| gaya ujung lokal N_i (N) | -10000 | -10000 | 0.00% | 0.0001% | lulus |

### 2. Kantilever 3D lentur bidang X-Y (`kantilever3d_lentur_xy`)

- **Jenis:** analitik
- **Referensi:** Gere & Goodno, Mechanics of Materials: delta = P L^3 / (3 E Iz), theta = P L^2 / (2 E Iz)
- **Status:** ✅ LULUS

| Pemeriksaan | Nilai acuan | Hasil | Selisih | Toleransi | Status |
|-------------|------------:|------:|--------:|----------:|--------|
| perpindahan vertikal ujung (m) | 0.000144 | 0.000144 | 0.00% | 0.0001% | lulus |
| rotasi RZ ujung (rad) | 7.2e-05 | 7.2e-05 | 0.00% | 0.0001% | lulus |
| reaksi vertikal dasar (N) | -10000 | -10000 | 0.00% | 0.0001% | lulus |
| reaksi momen dasar (N*m) | -30000 | -30000 | 0.00% | 0.0001% | lulus |

### 3. Kantilever 3D lentur bidang X-Z (`kantilever3d_lentur_xz`)

- **Jenis:** analitik
- **Referensi:** Gere & Goodno, Mechanics of Materials: delta = P L^3 / (3 E Iy), theta = -P L^2 / (2 E Iy)
- **Status:** ✅ LULUS

| Pemeriksaan | Nilai acuan | Hasil | Selisih | Toleransi | Status |
|-------------|------------:|------:|--------:|----------:|--------|
| perpindahan Z ujung (m) | 0.0004 | 0.0004 | 0.00% | 0.0001% | lulus |
| rotasi RY ujung (rad) | -0.0002 | -0.0002 | 0.00% | 0.0001% | lulus |
| reaksi Z dasar (N) | -10000 | -10000 | 0.00% | 0.0001% | lulus |
| reaksi momen RY dasar (N*m) | 30000 | 30000 | 0.00% | 0.0001% | lulus |

### 4. Kantilever 3D torsi (`kantilever3d_torsi`)

- **Jenis:** analitik
- **Referensi:** Timoshenko & Goodier, Theory of Elasticity: phi = T L / (G J), G = E / (2(1+nu))
- **Status:** ✅ LULUS

| Pemeriksaan | Nilai acuan | Hasil | Selisih | Toleransi | Status |
|-------------|------------:|------:|--------:|----------:|--------|
| rotasi torsi ujung (rad) | 1.38481e-05 | 1.38481e-05 | 0.00% | 0.0001% | lulus |
| reaksi torsi dasar (N*m) | -1000 | -1000 | 0.00% | 0.0001% | lulus |

### 5. Portal 3D vs solver referensi (`portal3d_pembanding`)

- **Jenis:** pembanding
- **Referensi:** Solver referensi direct stiffness 3D (NumPy) yang tidak memakai OpenSees; McGuire et al., Matrix Structural Analysis.
- **Status:** ✅ LULUS

| Pemeriksaan | Nilai acuan | Hasil | Selisih | Toleransi | Status |
|-------------|------------:|------:|--------:|----------:|--------|
| perpindahan UX node 5 (m) | 8.7776e-05 | 8.7776e-05 | 0.00% | 0.0001% | lulus |
| perpindahan UY node 6 (m) | -3.93614e-06 | -3.93614e-06 | 0.00% | 0.0001% | lulus |
| rotasi RZ node 5 (rad) | -1.96755e-05 | -1.96755e-05 | 0.00% | 0.0001% | lulus |
| reaksi UY dasar node 1 (N) | 26261.7 | 26261.7 | 0.00% | 0.0001% | lulus |

### 6. Ekuivalensi rangka planar 2D vs 3D (`ekuivalensi_2d`)

- **Jenis:** pembanding
- **Referensi:** Solver referensi 2D Fase 3 (NumPy); kasus identik secara matematis bila DOF luar bidang ditahan.
- **Status:** ✅ LULUS

| Pemeriksaan | Nilai acuan | Hasil | Selisih | Toleransi | Status |
|-------------|------------:|------:|--------:|----------:|--------|
| perpindahan UX atap (m) | 9.55175e-05 | 9.55175e-05 | 0.00% | 0.0001% | lulus |
| perpindahan UY atap (m) | -2.97163e-06 | -2.97163e-06 | 0.00% | 0.0001% | lulus |
| rotasi RZ atap (rad) | -2.19148e-05 | -2.19148e-05 | 0.00% | 0.0001% | lulus |
| reaksi UX dasar (N) | -10000 | -10000 | 0.00% | 0.0001% | lulus |

---

## Batasan validasi ini

- **Belum** ada perbandingan dengan eksperimen laboratorium.
- **Belum** ada perbandingan dengan software komersial (SAP2000, ETABS, ABAQUS, ANSYS).
- Model 3D **elastis linier**; belum ada fiber section, nonlinearitas, atau P-Delta.
- **Belum** ada diafragma pelat atau beban terbagi; hanya balok, kolom, dan beban nodal.
- **Belum** ada analisis kolom hilang atau keruntuhan progresif 3D.
- Solver referensi memakai matriks dense; hanya cocok untuk model kecil.
- Validasi ini **tidak** membuktikan bangunan aman. Ini hanya memeriksa apakah program menghitung kasus yang jawabannya diketahui.

Validasi terhadap eksperimen dan software komersial adalah pekerjaan lanjutan yang belum diselesaikan. Jangan menyatakan hasil ini sebagai bukti keselamatan struktur.

---

**DISCLAIMER:** StructCollapse AI adalah alat bantu analisis awal untuk edukasi dan penelitian. Hasil simulasi TIDAK menggantikan analisis oleh insinyur sipil struktural bersertifikat. Jangan gunakan hasil ini sebagai satu-satunya dasar keputusan desain atau keselamatan bangunan.
