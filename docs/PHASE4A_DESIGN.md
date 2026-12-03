# Design Doc — Fase 4A: Rangka 3D Elastis

- **Status:** Draft, menunggu persetujuan
- **Tanggal:** 2026-12-03
- **Terkait:** ADR-0002 (abstraksi mesin), ADR-0005 (validasi), ADR-0009
  (strategi nonlinear), ADR-0011 (validasi berlapis)
- **Bukan bagian dari fase ini:** fiber section, nonlinearitas, P-Delta,
  analisis dinamis, diafragma pelat, kolom hilang 3D, UI, API, ML

> **DISCLAIMER:** Alat bantu analisis awal. Tidak menggantikan perhitungan dan
> pengesahan insinyur sipil bersertifikat.

---

## 1. Tujuan

Fase 4A menjawab satu pertanyaan saja:

> **Apakah program bisa menghitung rangka 3D elastis dengan benar?**

Belum ada klaim tentang bangunan nyata. Belum ada fiber. Belum ada
keruntuhan. Yang dibangun adalah fondasi geometri dan solver 3D yang nanti
dipakai oleh Fase 4B (fiber) dan fase-fase berikutnya.

Kaitan dengan visi akhir:

- Fase 1–3: model 2D yang sudah divalidasi.
- **Fase 4A: fondasi 3D elastis yang divalidasi.**
- Fase 4B: fiber section di atas fondasi 3D.
- Fase 5+: API, viewer, skenario, laporan.

---

## 2. Ruang lingkup

### 2.1 Termasuk

| Hal | Keputusan |
|-----|-----------|
| Geometri | Node 3D `(x, y, z)`, sumbu Y vertikal ke atas |
| Derajat kebebasan | 6 per node: `UX, UY, UZ, RX, RY, RZ` |
| Elemen | Rangka 3D Euler–Bernoulli, elastis linier |
| Beban | Beban nodal 6 komponen `(Fx, Fy, Fz, Mx, My, Mz)` |
| Tumpuan | 6 boolean per node |
| Material | Satu material elastis isotropik per model |
| Penampang | Persegi panjang, satu penampang per model |
| Analisis | Statik elastis, kecil perpindahan |
| Solver | OpenSeesPy (`ndm=3`, `ndf=6`) + solver referensi NumPy independen |
| Validasi | Analitik + pembanding independen + ekuivalensi 2D |

### 2.2 Tidak termasuk

- Fiber section dan hukum material beton/baja.
- Sendi plastis 3D, pushover 3D, P-Delta.
- Beban terbagi, beban pelat, diafragma kaku.
- Analisis modal, respons spektrum, time history.
- Kolom hilang / keruntuhan progresif 3D.
- Penampang non-persegi, penampang komposit, tulangan.
- Impor IFC, GUI, API, database, ML.

Kalau salah satu dari daftar "tidak termasuk" dibutuhkan, itu fase lain.
Menambahkannya sekarang akan melanggar prinsip "validasi dulu, fitur kemudian".

---

## 3. Keputusan arsitektur

**Model 3D dibuat sebagai modul baru dan terpisah. Kode 2D tidak diubah.**

Alasan:

1. 298 tes 2D yang sudah lulus tidak boleh ikut berisiko.
2. 3D mengubah ukuran matriks (12×12 per elemen), jumlah DOF (6 per node),
   dan orientasi sumbu lokal. Ini bukan sekadar "tambah satu koordinat".
3. Dengan modul terpisah, hasil 3D bisa dibandingkan dengan 2D sebagai
   pemeriksaan silang.
4. Kalau ada bug, jelas letaknya di modul 3D, bukan di jalur 2D yang sudah
   dipakai Fase 1–2.

Konsekuensi yang diterima: ada duplikasi pola kode. Itu sengaja. Untuk proyek
belajar, kejelasan dan risiko rendah lebih penting daripada DRY yang prematur.

---

## 4. Konvensi geometri dan tanda

### 4.1 Sumbu global

```
X : horizontal
Y : vertikal ke atas
Z : horizontal, tegak lurus X
```

Sistem tangan kanan: `X × Y = Z`.

### 4.2 Derajat kebebasan

Urutan per node:

```
[UX, UY, UZ, RX, RY, RZ]
```

Rotasi positif mengikuti aturan tangan kanan terhadap sumbu global.

### 4.3 Sumbu lokal elemen

Untuk elemen dari node i ke node j:

- `x_local` = vektor satuan i → j.
- Vektor referensi default `ref = (0, 0, 1)`.
- Bila `x_local` hampir sejajar `ref`, pakai fallback `ref = (-1, 0, 0)`.
- `y_local = normalize(ref × x_local)`.
- `z_local = x_local × y_local`.

Hasil yang diinginkan:

| Elemen | `x_local` | `y_local` | `z_local` |
|--------|-----------|-----------|-----------|
| Balok arah X | X | Y | Z |
| Balok arah Z | Z | Y | -X |
| Kolom arah Y | Y | -X | Z |

Dengan konvensi ini:

- `y_local` adalah arah kedalaman penampang (`depth`).
- `z_local` adalah arah lebar penampang (`width`).
- Untuk balok, beban vertikal bekerja di `y_local`, sehingga lentur terjadi
  terhadap `z_local` (sumbu kuat bila `depth > width`).
- Untuk kolom, beban lateral dalam bidang X–Y bekerja di `y_local`, sehingga
  lentur terjadi terhadap `z_local` (sumbu kuat dalam bidang).

**PERLU VERIFIKASI:** konvensi `vecxz` OpenSees untuk elemen 3D harus
diverifikasi dengan tes elemen tunggal sebelum dipakai. Jangan menganggap
orientasi ini benar hanya karena matriksnya terlihat benar.

### 4.4 Gaya dalam

Gaya ujung lokal disimpan dalam urutan 12 nilai:

```
[N_i, Vy_i, Vz_i, T_i, My_i, Mz_i,
 N_j, Vy_j, Vz_j, T_j, My_j, Mz_j]
```

- `N` positif = tarik.
- `T` = torsi terhadap `x_local`.
- `My`, `Mz` = momen terhadap `y_local`, `z_local`.

Konvensi tanda harus diuji dengan kasus kantilever, bukan hanya ditulis di
dokumentasi.

---

## 5. Penampang dan torsi

`RectangularSection` yang ada tetap dipakai, dengan tambahan properti:

| Properti | Rumus | Catatan |
|----------|-------|---------|
| `area` | `b * h` | sudah ada |
| `inertia_z` | `b * h^3 / 12` | sumbu kuat, sama dengan `inertia` lama |
| `inertia_y` | `h * b^3 / 12` | sumbu lemah |
| `torsion_constant` | rumus St. Venant persegi | lihat di bawah |

Untuk torsi persegi panjang dengan sisi `A >= B`:

```
J = (A * B^3 / 3) * [1 - (192 B / (pi^5 A)) *
      sum_{n = 1, 3, 5, ...} (1/n^5) * tanh(n*pi*A / (2B))]
```

Referensi: Timoshenko & Goodier, *Theory of Elasticity*; Roark's *Formulas
for Stress and Strain* (tabel torsi persegi panjang). **PERLU VERIFIKASI**
edisi dan notasi yang dipakai. Sebagai pemeriksaan, untuk persegi `A = B = s`,
nilai baku `J ≈ 0.1406 s^4`.

Modulus geser:

```
G = E / (2 * (1 + nu))
```

Referensi: teori elastisitas isotropik standar (Gere & Goodno; Timoshenko &
Goodier).

---

## 6. Kekakuan elemen 3D

Matriks lokal 12×12, urutan DOF:

```
[u_i, v_i, w_i, rx_i, ry_i, rz_i,
 u_j, v_j, w_j, rx_j, ry_j, rz_j]
```

Suku-suku utama:

| Efek | Suku |
|------|------|
| Aksial | `EA/L` |
| Torsi | `GJ/L` |
| Lentur terhadap `z_local` (v, rz) | `12EIz/L^3`, `6EIz/L^2`, `4EIz/L`, `2EIz/L` |
| Lentur terhadap `y_local` (w, ry) | `12EIy/L^3`, `-6EIy/L^2`, `4EIy/L`, `2EIy/L` |

Tanda dan posisi suku mengikuti matriks standar elemen rangka 3D. Referensi:

- McGuire, Gallagher & Ziemian, *Matrix Structural Analysis*, bab elemen
  rangka 3D.
- Cook, Malkus, Plesha & Witt, *Concepts and Applications of Finite Element
  Analysis*, bab elemen balok.
- Gere & Goodno, *Mechanics of Materials*, untuk hubungan lendutan–beban.

Matriks transformasi 12×12 adalah blok diagonal dari matriks rotasi 3×3 yang
barisnya adalah `x_local`, `y_local`, `z_local`. Transformasi global:

```
K_global = T^T * K_local * T
```

Tidak ada P-Delta, tidak ada deformasi geser, tidak ada beban terbagi.

---

## 7. Model data 3D

### 7.1 `Frame3DModel`

```text
nodes       : Sequence[Node3D]
elements    : Sequence[FrameElement]   # tag node i/j, tipe column/beam/brace
material    : ElasticMaterial
section     : RectangularSection
supports    : Mapping[int, tuple[bool, bool, bool, bool, bool, bool]]
name        : str
story_height: float
```

Validasi minimal:

1. Ada node dan elemen.
2. Tag node/elem unik.
3. Semua node yang dirujuk elemen ada.
4. Tidak ada dua node pada koordinat `(x, y, z)` yang sama.
5. Tidak ada node yatim.
6. Ada tumpuan; setiap tumpuan berisi 6 boolean.
7. Minimal satu tumpuan menahan `UX`, satu menahan `UY`, satu menahan `UZ`.

Pemeriksaan stabilitas torsional yang lebih rumit diserahkan ke solver
(singular matrix), dengan pesan error yang jelas.

### 7.2 Generator grid 3D

`Frame3DGeneratorConfig`:

```text
n_bays_x, n_bays_z : jumlah bentang arah X dan Z (>= 1)
n_stories          : jumlah lantai (1..10)
bay_width_x        : lebar bentang X (m)
bay_width_z        : lebar bentang Z (m)
story_height       : tinggi lantai (m)
support_type       : "fixed" atau "pinned"
name               : nama model
```

Penomoran deterministik:

1. Semua node, urut lantai → grid Z → grid X.
2. Semua kolom.
3. Semua balok arah X.
4. Semua balok arah Z.

Tumpuan di semua node dasar:

- `fixed` = 6 DOF ditahan.
- `pinned` = `UX, UY, UZ` ditahan; rotasi bebas.

Tidak ada diafragma pelat. Balok dan kolom saja.

---

## 8. Solver OpenSees 3D

Modul baru `engine/opensees_bridge3d.py`:

```python
ops.model("basic", "-ndm", 3, "-ndf", 6)
ops.node(tag, x, y, z)
ops.fix(tag, *six_restraints)
ops.geomTransf("Linear", transf_tag, *z_local)
ops.element(
    "elasticBeamColumn",
    tag, i, j,
    area, E, G, J, Iy, Iz,
    transf_tag,
)
```

**PERLU VERIFIKASI:** signature `elasticBeamColumn` 3D dan arti `vecxz`
OpenSees harus dicek langsung dengan probe sebelum dikunci di tes. Bila
signature berbeda, sesuaikan bridge, bukan tes.

Hasil yang diambil:

- `nodeDisp` 6 komponen.
- `nodeReaction` 6 komponen.
- gaya ujung elemen lokal 12 komponen (atau respons ekuivalen yang
  terdokumentasi).

Modul baru `engine/frame3d_solver.py` menyediakan:

```python
run_gravity(loads_6dof) -> Frame3DResult
run_lateral(loads_6dof) -> Frame3DResult
```

Belum ada pushover, belum ada nonlinear.

---

## 9. Solver referensi independen 3D

Modul baru `validation/reference3d.py`:

- Metode kekakuan langsung, NumPy, dense.
- 12×12 lokal, transformasi 12×12.
- Urutan DOF dan konvensi tanda sama dengan solver utama.
- Menyelesaikan DOF bebas, menghitung reaksi dan gaya ujung elemen.

Ini **bukan** mesin produksi. Tujuannya pembanding kedua yang tidak memakai
OpenSees.

Batasan solver referensi:

- Elastis linier, kecil perpindahan.
- Euler–Bernoulli, tanpa deformasi geser.
- Hanya beban nodal.
- Satu material dan satu penampang.
- Dense solver; hanya untuk model kecil.

---

## 10. Validasi Fase 4A

### 10.1 Kasus wajib

| # | Kasus | Pembanding | Yang diuji |
|---|-------|-----------|------------|
| 1 | Kantilever aksial 3D | `delta = P L / (E A)` | aksial, tanda |
| 2 | Kantilever lentur bidang X–Y | `delta = P L^3 / (3 E Iz)` | lentur sumbu kuat |
| 3 | Kantilever lentur bidang X–Z | `delta = P L^3 / (3 E Iy)` | lentur sumbu lemah |
| 4 | Kantilever torsi | `phi = T L / (G J)` | torsi dan `J` |
| 5 | Portal 3D vs solver referensi | solver NumPy | assembling, 6 DOF, reaksi |
| 6 | Ekuivalensi 2D | solver 2D Fase 3 | 3D dengan DOF luar bidang ditahan harus sama dengan 2D |

Kasus 6 penting: ia menghubungkan fondasi baru dengan fondasi lama yang sudah
divalidasi. Bila 3D tidak bisa mereproduksi 2D untuk kasus planar, ada bug
orientasi atau tanda.

### 10.2 Toleransi

| Jenis | Toleransi | Alasan |
|-------|-----------|--------|
| Analitik elastis | `1e-6` relatif | solusi nodal eksak untuk beban titik |
| Pembanding solver | `1e-6` relatif | dua implementasi menyelesaikan sistem yang sama |
| Ekuivalensi 2D | `1e-6` relatif | kasus harus identik secara matematis |
| Properti `J` persegi | `1e-3` relatif | pemeriksaan nilai baku, bukan analisis |

Toleransi tidak boleh dilonggarkan hanya agar tes hijau. Bila gagal, cari
penyebabnya.

### 10.3 Laporan

Laporan baru: `docs/VALIDATION_3D_REPORT.md`.

Isi:

- disclaimer wajib,
- status lulus/gagal,
- tabel setiap kasus dan selisih,
- batasan yang jujur,
- pernyataan bahwa eksperimen dan software komersial belum dipakai.

CLI:

```powershell
python -m structcollapse.validation --suite 3d --out docs/VALIDATION_3D_REPORT.md
```

Default tetap suite 2D agar perilaku Fase 3 tidak berubah. `--suite all`
menjalankan keduanya.

---

## 11. File yang akan dibuat / diubah

### Baru

| File | Isi |
|------|-----|
| `src/structcollapse/core/geometry3d.py` | `Node3D`, DOF 3D, panjang, sumbu lokal, transformasi |
| `src/structcollapse/model/frame3d.py` | `Frame3DModel` + validasi |
| `src/structcollapse/model/generator3d.py` | generator grid 3D |
| `src/structcollapse/engine/results3d.py` | hasil netral 3D |
| `src/structcollapse/engine/opensees_bridge3d.py` | model OpenSees 3D |
| `src/structcollapse/engine/frame3d_solver.py` | solver gravitasi/lateral 3D |
| `src/structcollapse/validation/reference3d.py` | solver referensi 3D |
| `src/structcollapse/validation/benchmarks3d.py` | kasus + acuan + toleransi |
| `src/structcollapse/validation/runner3d.py` | penilaian selisih |
| `examples/phase4a_3d_frame.py` | contoh rangka 3D yang bisa dijalankan |
| `tests/test_geometry3d.py` | geometri, sumbu lokal, transformasi |
| `tests/test_frame3d.py` | validasi model |
| `tests/test_generator3d.py` | penomoran dan tumpuan |
| `tests/test_reference3d.py` | solver referensi vs analitik |
| `tests/test_opensees3d.py` | OpenSees 3D vs analitik/referensi |
| `tests/test_validation3d.py` | benchmark, laporan, kegagalan jujur |
| `docs/PHASE4A_LIMITATIONS.md` | batasan 3D elastis |
| `docs/adr/0012-3d-elastic-model.md` | keputusan modul 3D terpisah |
| `docs/VALIDATION_3D_REPORT.md` | laporan otomatis (dibuat CLI) |

### Diubah

| File | Perubahan |
|------|-----------|
| `src/structcollapse/core/material.py` | `inertia_y`, `inertia_z`, `torsion_constant` |
| `src/structcollapse/validation/__main__.py` | opsi `--suite {2d,3d,all}` |
| `src/structcollapse/validation/report.py` | bila perlu, judul/label suite |
| `README.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md` | status Fase 4A |
| `docs/adr/README.md` | indeks ADR-0012 |

Kode 2D (`frame2d.py`, `frame2d_solver.py`, `opensees_bridge.py`,
`progressive_collapse.py`) **tidak diubah** pada Fase 4A.

---

## 12. Rencana TDD

Setiap fungsi produksi ditulis setelah tes yang gagal. Urutan:

1. **Geometri 3D**
   - tes panjang elemen,
   - tes sumbu lokal untuk balok X, balok Z, kolom Y,
   - tes ortogonalitas dan determinan,
   - tes fallback vektor referensi.

2. **Model 3D**
   - tes validasi tumpuan 6 boolean,
   - tes node duplikat/orphan,
   - tes ringkasan model.

3. **Generator 3D**
   - tes jumlah node/elemen,
   - tes tag deterministik,
   - tes tumpuan fixed/pinned.

4. **Solver referensi 3D**
   - tes kantilever aksial,
   - tes lentur dua arah,
   - tes torsi,
   - tes matriks singular,
   - tes ekuivalensi 2D.

5. **OpenSees 3D**
   - probe signature dan orientasi,
   - tes kantilever aksial/lentur/torsi,
   - tes portal vs solver referensi,
   - tes ekuivalensi 2D.

6. **Validasi 3D**
   - tes definisi kasus,
   - tes semua kasus lulus,
   - tes laporan memuat disclaimer,
   - tes kegagalan tidak disembunyikan.

7. **Contoh dan dokumentasi**
   - jalankan contoh,
   - buat laporan validasi,
   - perbarui README/ARSITEKTUR/ROADMAP/ADR.

Setelah setiap tes hijau: jalankan seluruh suite. Jangan menumpuk perubahan
besar tanpa menjalankan tes.

---

## 13. Definition of Done Fase 4A

- [ ] `Frame3DModel` dan generator 3D tervalidasi.
- [ ] Solver OpenSees 3D berjalan untuk gravitasi dan lateral.
- [ ] Solver referensi 3D independen berjalan.
- [ ] Minimal 6 kasus validasi lulus dengan selisih terdokumentasi.
- [ ] Ekuivalensi 2D vs 3D lulus.
- [ ] Laporan `VALIDATION_3D_REPORT.md` memuat disclaimer dan batasan.
- [ ] Contoh `examples/phase4a_3d_frame.py` bisa dijalankan.
- [ ] 298 tes lama tetap lulus; tes baru lulus.
- [ ] `ruff check`, `ruff format --check`, `mypy src` bersih.
- [ ] ADR-0012 dan `PHASE4A_LIMITATIONS.md` ada.
- [ ] Tidak ada perubahan perilaku pada jalur 2D.

---

## 14. Risiko dan mitigasi

| Risiko | Dampak | Mitigasi |
|--------|--------|----------|
| Orientasi sumbu lokal salah | hasil 3D kacau, sulit dideteksi | tes sumbu lokal + probe OpenSees + ekuivalensi 2D |
| Tanda momen/rotasi salah | reaksi dan gaya dalam salah | tes kantilever dua arah dengan tanda eksplisit |
| Rumus `J` salah | torsi dan kekakuan 3D salah | rumus publik + tes nilai persegi baku |
| Duplikasi 2D/3D | perawatan ganda | diterima untuk 4A; evaluasi di 4B |
| Model 3D tanpa diafragma | perilaku bangunan tidak realistis | tulis jelas di batasan |
| Solver dense | lambat untuk model besar | batasi model kecil; sparse nanti |
| OpenSees lisensi | tidak untuk produk komersial | tetap opsional; baca `docs/LICENSES.md` |
| Tidak ada eksperimen/komersial | validasi belum lengkap | nyatakan jujur; jangan klaim keselamatan |

---

## 15. Keputusan default yang saya ambil

Karena ini mode belajar dan kamu tidak perlu menjawab pertanyaan teknis, saya
memilih default berikut. Semua bisa diubah nanti.

| Hal | Default | Alasan |
|-----|---------|--------|
| Urutan fase | 3D elastis dulu, fiber kemudian | fondasi dulu, hindari rombak |
| Arsitektur | modul 3D terpisah | risiko regresi rendah |
| Sumbu Y | vertikal ke atas | konsisten dengan 2D |
| Sumbu lokal | `ref = Z`, fallback `-X` | menghasilkan sumbu kuat/lemah yang masuk akal |
| Penampang | persegi panjang, satu section | cukup untuk validasi 4A |
| Beban | nodal 6 komponen | cukup untuk benchmark |
| Tumpuan | 6 boolean | eksplisit, tidak ada asumsi tersembunyi |
| Toleransi elastis | `1e-6` relatif | solusi nodal eksak |
| Laporan | Markdown otomatis | bisa diperiksa ulang |
| Nonlinear | tidak ada di 4A | fiber masuk 4B |

---

## 16. Yang diminta dari kamu

Cukup satu keputusan: **setujui design ini, atau minta saya mengubah arahnya.**

Setelah disetujui, saya akan memakai skill `writing-plans` untuk memecah
pekerjaan menjadi langkah-langkah kecil, lalu mulai dari tes yang gagal
(TDD). Belum ada kode produksi yang ditulis sampai design ini disetujui.
