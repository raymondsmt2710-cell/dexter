# Batasan Fase 2 — Baca Sebelum Mempercayai Hasil

> **DISCLAIMER**: Alat bantu analisis awal. Tidak menggantikan perhitungan dan
> pengesahan insinyur sipil bersertifikat.

Fase 2 menambahkan **skenario kolom hilang** dan **deteksi keruntuhan
progresif**. Setiap skenario menjawab: "jika kolom ini hilang, elemen mana
yang kelebihan beban, dan apakah kegagalan menjalar?"

Keterbatasan di bawah ini **diketahui, disengaja, dan sebagian akan
diperbaiki di fase berikutnya**. Jangan mengambil keputusan teknik dari
hasil Fase 2.

---

## 1. Analisis statik, BUKAN dinamis

Penghapusan kolom seketika menimbulkan efek dinamis (inersia). Di sini efek
itu diganti dengan **faktor pembebanan dinamis (DLF)** pada beban gravitasi.

| Aspek | Fase 2 | Analisis dinamis |
|-------|--------|------------------|
| Waktu | tidak ada | ada |
| Inersia | tidak dihitung | dihitung |
| Redaman | tidak ada | perlu data |
| Biaya | rendah | 10-100x lebih mahal |

**DLF default 2.0** adalah konvensi yang banyak dikutip, tetapi **PERLU
VERIFIKASI** terhadap GSA (2003/2016) atau UFC 4-023-03 edisi yang berlaku.
Nilai DLF dapat diubah lewat `ColumnLossConfig.dynamic_load_factor` atau
opsi CLI `--dlf`.

---

## 2. DCR hanya lentur

```
DCR = max(|M_i|, |M_j|) / Mp
```

Yang **tidak** dinilai:

- kapasitas aksial kolom (termasuk tekuk),
- kapasitas geser,
- tekuk lokal penampang,
- kapasitas sambungan (las, baut, angkur),
- interaksi M–P (lihat batasan Fase 1).

Akibatnya, elemen bisa dinyatakan "stabil" padahal gagal aksial/geser, atau
sebaliknya. **PERLU VERIFIKASI** dengan diagram interaksi dan cek kapasitas
penampang yang sebenarnya.

---

## 3. Elemen gagal = fraktur sempurna

Elemen yang melewati kriteria langsung dihapus dari model. Ini tidak
menangkap:

- kontak antar-elemen setelah runtuh,
- penumpukan puing,
- aksi catenary/tarik membran,
- lantai yang masih menahan beban,
- kegagalan bertahap (retak, buckling, fraktur).

Model ini menjawab "apakah ada jalur beban alternatif", bukan "bagaimana
bangunan benar-benar runtuh".

---

## 4. Model 2D, satu bidang, penampang seragam

- Tidak ada torsi, diafragma, atau distribusi beban 3D.
- Satu penampang untuk semua kolom dan balok.
- Kolom yang dihapus hanya satu per skenario (default lantai dasar).
- Denah dianggap simetris dan beraturan.

---

## 5. Batas perpindahan 10% tinggi adalah pengaman, bukan kriteria kinerja

Ditemukan saat pengujian: pada struktur yang sudah menjadi mekanisme,
solver bisa **tetap konvergen** pada solusi jauh (sway 14 m, aksial
17.000 kN). Angka DCR dari kondisi itu tidak fisik.

Karena itu, bila perpindahan nodal maksimum > 10% tinggi bangunan, skenario
langsung dinyatakan runtuh dan DCR tidak dipakai. Batas 10% **sangat
longgar**; ini hanya penangkap hasil tidak masuk akal.

**PERLU VERIFIKASI**: kriteria kinerja (IO/LS/CP) harus memakai batas drift
dari FEMA 356 atau standar proyek, bukan 10%.

---

## 6. Ambang kegagalan adalah asumsi

| Parameter | Default | Status |
|-----------|---------|--------|
| `dcr_threshold` | 1.0 | masuk akal, tetapi kapasitas `Mp` perlu diverifikasi |
| Batas rotasi plastis | 6 x theta_y | **asumsi**, PERLU VERIFIKASI (FEMA 356 Tabel 5-1) |
| `collapse_fraction` | 20% elemen tambahan | **asumsi**, tidak ada nilai baku universal |
| `max_displacement_ratio` | 10% tinggi | pengaman numerik, bukan kinerja |
| `dynamic_load_factor` | 2.0 | konvensi GSA, PERLU VERIFIKASI |

---

## 7. Iterasi dan definisi "keruntuhan progresif"

- Maksimum 10 iterasi. Bila kegagalan masih berlanjut saat batas tercapai,
  status = runtuh progresif "belum stabil".
- Fraksi kegagalan dihitung dari **kegagalan tambahan**, bukan kolom yang
  sengaja dihapus. Pada model sangat kecil, satu kegagalan tambahan bisa
  melebihi 20%; gunakan ambang yang sesuai ukuran model.
- Tidak ada pembedaan keruntuhan lokal (satu lantai) vs global (seluruh
  bangunan) selain fraksi elemen.

---

## 8. Tidak ada validasi eksperimen/software komersial

Sama seperti Fase 1:

1. Tidak ada perbandingan dengan uji laboratorium.
2. Tidak ada perbandingan dengan SAP2000/ETABS/OpenSees tervalidasi.
3. Model 3D belum ada.
4. Perilaku siklik belum diuji.

Ini pekerjaan **Fase 3 — gerbang keras**. Fase 4 tidak boleh dimulai
sebelum validasi lolos.

---

## Yang SUDAH terverifikasi otomatis

| Yang diperiksa | Cara | Toleransi |
|---|---|---|
| Elemen terhapus tidak muncul di hasil | hitung jumlah elemen | eksak |
| Keseimbangan vertikal setelah penghapusan | `ΣR_y = ΣW` | 1e-6 relatif |
| Node yatim tidak membuat solver gagal | analisis berjalan | eksak |
| Beban gravitasi bertahap = satu langkah | perpindahan nodal | 1e-9 relatif |
| DCR = max(\|M_i\|,\|M_j\|)/Mp | unit test | eksak |
| Kriteria DCR/rotasi/combined | unit test | eksak |
| Propagasi: gagal -> hapus -> analisis ulang | engine palsu | eksak |
| Nonkonvergensi -> status runtuh | engine palsu + OpenSees | eksak |
| Deformasi berlebihan -> status runtuh | engine palsu + OpenSees | eksak |
| Rangka kuat + kolom hilang -> stabil | OpenSees | kualitatif |
| Rangka lemah + kolom hilang -> runtuh | OpenSees | kualitatif |
| CLI end-to-end menghasilkan semua file | `main()` | eksak |

---

## Kapan hasil Fase 2 PALING tidak dapat dipercaya

1. **Bangunan tinggi** — interaksi M–P dan P-Delta besar; DCR lentur saja
   tidak cukup.
2. **Kolom dengan aksial besar** — kapasitas lentur turun, tetapi model
   menganggap tetap `Mp`.
3. **Sambungan lemah** — kegagalan sambungan tidak dimodelkan.
4. **Denah tidak simetris** — model 2D tidak menangkap torsi.
5. **Beban dinamik** — DLF hanyalah pengganti kasar.
6. **Struktur yang sudah rusak** — model tidak memperbarui kapasitas
   (korosi, kebakaran) sampai Fase 4.

Gunakan hasil ini untuk **menyaring skenario yang perlu diperiksa lebih
teliti**, bukan untuk menyatakan bangunan aman atau runtuh.
