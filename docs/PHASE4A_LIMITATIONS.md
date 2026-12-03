# Batasan Fase 4A — Rangka 3D Elastis

> **DISCLAIMER**: Alat bantu analisis awal. Tidak menggantikan perhitungan dan
> pengesahan insinyur sipil bersertifikat.

Fase 4A menambahkan **model rangka 3D elastis linier** dengan enam derajat
kebebasan per node. Tujuannya adalah membuktikan bahwa geometri 3D, matriks
transformasi, dan assembling 6 DOF dihitung benar **sebelum** material
nonlinear (fiber) ditambahkan di Fase 4B.

Keterbatasan di bawah ini **diketahui, disengaja, dan sebagian akan
diperbaiki di fase berikutnya**. Jangan mengambil keputusan teknik dari
hasil Fase 4A.

---

## 1. Hanya elastis linier

- Tidak ada leleh, sendi plastis, atau keruntuhan.
- Tidak ada fiber section; penampang tetap persegi panjang homogen.
- Tidak ada P-Delta (efek orde kedua).
- Tidak ada tekuk (buckling) batang.
- Tidak ada perilaku siklik, degradasi kekakuan, atau histeresis.

Akibatnya, hasil hanya berlaku selama material masih elastis dan deformasi
masih kecil. Bila tegangan melewati kapasitas, angka tetap keluar tetapi
**tidak berarti**.

---

## 2. Belum ada pelat, diafragma, atau beban terbagi

- Lantai **tidak dimodelkan sebagai diafragma kaku**. Setiap node bergerak
  sendiri; tidak ada constraint lantai.
- Beban hanya **nodal enam komponen** `(FX, FY, FZ, MX, MY, MZ)`.
- Tidak ada beban terbagi pada balok, beban pelat, atau beban garis.
- Berat sendiri elemen tidak dihitung otomatis.

Beban gravitasi harus dikonversi manual menjadi beban nodal. Cara
konversinya (luas tributari, kombinasi SNI 1727) **PERLU VERIFIKASI** dan
belum disediakan oleh program.

---

## 3. Belum ada validasi eksperimen atau software komersial

Yang sudah dilakukan:

| Pembanding | Status |
|-----------|--------|
| Rumus analitik (aksial, lentur dua bidang, torsi) | ✅ lulus |
| Solver referensi independen NumPy (3D) | ✅ lulus |
| Ekuivalensi model planar 2D vs 3D | ✅ lulus |
| Eksperimen laboratorium | ❌ belum |
| SAP2000 / ETABS / ABAQUS / ANSYS | ❌ belum |

Dua implementasi bisa sama-sama salah bila asumsinya salah. Validasi ini
membuktikan **konsistensi internal**, bukan kebenaran terhadap kenyataan.
Baca [`VALIDATION_3D_REPORT.md`](VALIDATION_3D_REPORT.md).

---

## 4. Belum ada kolom hilang atau keruntuhan progresif 3D

Fase 2 (kolom hilang + DCR + propagasi) masih **khusus 2D**. Fase 4A tidak
menyediakan:

- penghapusan elemen 3D,
- analisis ulang iteratif 3D,
- DCR atau rotasi plastis 3D,
- skenario keruntuhan 3D.

Jangan menganggap modul 3D dapat dipakai untuk analisis ketahanan progresif
sampai fitur itu ditambahkan dan divalidasi.

---

## 5. Solver referensi memakai matriks dense

Solver pembanding 3D (`validation/reference3d.py`) membangun matriks
kekakuan penuh dan menyelesaikannya dengan NumPy. Untuk model kecil ini
cepat dan transparan, tetapi:

- memori tumbuh kuadratik terhadap jumlah DOF,
- tidak cocok untuk bangunan besar,
- bukan pengganti solver produksi.

Solver produksi memakai OpenSees (`BandGeneral`), tetapi validasinya tetap
dibatasi oleh kasus kecil di atas.

---

## 6. Konvensi dan asumsi yang perlu dijaga

| Aspek | Nilai | Catatan |
|-------|-------|---------|
| Sumbu vertikal | `Y` ke atas | Berbeda dari kebiasaan 2D `X–Y`; konsisten di seluruh modul 3D |
| Urutan DOF | `UX, UY, UZ, RX, RY, RZ` | Sama di model, hasil, dan solver referensi |
| Sumbu lokal | `ref=(0,0,1)`, fallback `(-1,0,0)` | Bila batang sejajar sumbu referensi |
| `inertia_z` | `width * depth^3 / 12` | Lentur terhadap sumbu kuat (bidang X–Y) |
| `inertia_y` | `depth * width^3 / 12` | Lentur terhadap sumbu lemah (bidang X–Z) |
| `torsion_constant` | deret St. Venant persegi | **PERLU VERIFIKASI** terhadap Roark/Timoshenko untuk kasus ekstrem |
| Tumpuan | enam boolean per node | Tidak ada tumpuan elastis atau sendi parsial |

Nilai properti penampang adalah **input pengguna**. Program tidak mengarang
dimensi, mutu material, atau faktor beban.

---

## 7. Hasil tidak membuktikan bangunan aman

Analisis elastis 3D hanya menjawab: "berapa perpindahan dan gaya dalam bila
struktur tetap elastis?" Ia **tidak** menjawab:

- apakah elemen leleh atau gagal,
- apakah bangunan stabil terhadap kolom hilang,
- apakah drift memenuhi standar,
- apakah sambungan kuat,
- apakah pondasi mampu.

Gunakan hasil ini untuk **memeriksa geometri dan jalur beban**, bukan untuk
menyatakan bangunan aman atau runtuh.

---

## Yang SUDAH terverifikasi otomatis

| Yang diperiksa | Cara | Toleransi |
|---|---|---|
| Transformasi 3D dan sumbu lokal | unit test + kasus analitik | 1e-6 relatif |
| Kekakuan aksial 3D | `PL/EA` | 1e-6 relatif |
| Lentur bidang X–Y | `PL^3/3EIz`, `PL^2/2EIz` | 1e-6 relatif |
| Lentur bidang X-Z | `PL^3/3EIy`, `PL^2/2EIy` | 1e-6 relatif |
| Torsi St. Venant | `TL/GJ` | 1e-6 relatif |
| Portal 3D vs solver referensi | perpindahan + reaksi | 1e-6 relatif |
| Ekuivalensi 2D–3D | model planar dengan DOF luar bidang ditahan | 1e-6 relatif |
| Jumlah reaksi = jumlah beban | penjumlahan global | 1e-6 relatif |

---

## Kapan hasil Fase 4A PALING tidak dapat dipercaya

1. **Deformasi besar** — teori elastis linier dan kecil-regangan tidak berlaku.
2. **Elemen mendekati leleh** — tidak ada cek kapasitas.
3. **Bangunan tinggi** — P-Delta dan interaksi M–P signifikan.
4. **Lantai tanpa diafragma** — distribusi lateral bisa berbeda jauh dari
   model pelat nyata.
5. **Beban terbagi** — konversi manual ke nodal bisa salah.
6. **Torsi penampang non-persegi** — konstanta torsi persegi adalah
   pendekatan; profil I/H atau berongga butuh rumus lain.
7. **Sambungan dan pondasi** — tidak dimodelkan.

Gunakan hasil ini untuk **menyaring dan memahami perilaku awal**, bukan
sebagai dasar keputusan desain.
