# Batasan Fase 1 — Baca Sebelum Mempercayai Hasil

Fase 1 sengaja dibuat sesederhana mungkin agar mudah diverifikasi. Semua
keterbatasan di bawah ini **diketahui, disengaja, dan akan diperbaiki di
fase berikutnya**. Jangan mengambil keputusan teknik dari hasil Fase 1.

## 1. Material elastis linier saja

Model memakai elemen `elasticBeamColumn` (Euler-Bernoulli). Artinya:

- **Tidak ada leleh, tidak ada retak, tidak ada keruntuhan.** Struktur bisa
  menunjukkan tegangan tak terhingga dan tetap "konvergen".
- Tidak ada perilaku plastis, tidak ada sendi plastis.
- Tidak ada tekuk (buckling).

Akibat: angka gaya dalam di Fase 1 berguna untuk **melihat distribusi gaya**,
bukan untuk memeriksa keamanan.

## 2. Beban merata dikonversi ke beban nodal ekivalen

Beban merata `q` pada elemen panjang `L` dikonversi menjadi `q*L/2` di tiap
ujungnya (lihat `loads/gravity.py::distributed_to_nodal`).

- **Reaksi dan gaya aksial: tepat.**
- **Momen ujung balok sederhana: tepat.**
- **Lendutan dan momen di tengah bentang: kurang teliti**, karena beban tidak
  membebani elemen di antara dua node.

Perbaikan: pakai `eleLoad -type -beamUniform` di OpenSees pada Fase 2.

## 3. Gempa hanya statik ekuivalen

- Belum ada analisis spektrum respons, belum ada riwayat waktu (time history).
- Gempa diterapkan sebagai gaya lateral statik sesuai prosedur ASCE 7 /
  SNI 1726 kerangka umum.
- **Semua parameter gempa (Sds, Sd1, R, Ie, Ct, x, TL) adalah masukan
  pengguna dan belum ada nilai bawaan yang benar.** Nilai di `examples/`
  adalah angka mainan untuk uji program.
- Faktor pembesaran simpangan (Cd) untuk batas drift **belum diterapkan**.

## 4. Model 2D, satu bidang, denah dianggap simetris

- Belum ada torsi, belum ada diaphragm yang dimodelkan.
- Gaya lateral dibagi rata ke node-node satu elevasi. Ini hanya sah untuk
  denah beraturan dan simetris.
- Belum ada kolom/balok yang berbeda penampang antar elemen: satu penampang
  untuk semua elemen.

## 5. Belum ada penilaian kapasitas

- Tidak ada perbandingan momen/aksial terhadap kapasitas penampang.
- Tidak ada pemeriksaan batas simpangan bawaan (nilai batas wajib diberikan
  pengguna beserta sumbernya, lihat `analysis/results.py::DriftLimit`).

## 6. Gaya geser elemen belum dilaporkan

`basicForce` OpenSees tidak menyimpan gaya geser, jadi gaya geser diisi 0.0
pada Fase 1. Momen ujung dan aksial tersedia dan sudah diverifikasi.

## 7. Konvensi tanda hasil (penting)

- **Aksial**: positif = TARIK, negatif = TEKAN. Diambil dari respons
  `basicForce` (respons `localForce` memakai tanda sebaliknya — sudah
  diverifikasi lewat tes).
- **Momen ujung**: mengikuti sistem "basic" elemen. Untuk perbandingan
  relatif antar elemen ini aman; untuk desain, kalibrasi tanda terhadap
  kasus uji sebelum dipakai.
- **Perpindahan**: koordinat global, X ke kanan, Y ke atas, rotasi CCW positif.

## 8. Keseimbangan sudah diperiksa otomatis

Setiap analisis memeriksa bahwa jumlah reaksi vertikal = total beban
gravitasi. Bila gagal, ada bug. Ini pengaman dasar, bukan jaminan kebenaran
seluruh hasil.

## Yang SUDAH terverifikasi di Fase 1

| Yang diperiksa | Cara verifikasi |
|----------------|-----------------|
| Deformasi aksial kolom | delta = P*L/(A*E) |
| Tanda aksial tekan | Kalibrasi kolom tekan |
| Reaksi balok sederhana | R = qL/2 |
| Keseimbangan global | Sum reaksi = sum beban |
| Momen ujung balok sendi-rol | Harus nol |
| Geser dasar gempa | Sum Rx = total gaya lateral |
| Matriks transformasi | Ortogonalitas T*T^T = I |
| Pembagian beban lantai | w*h^k / sum(w*h^k) |

Lihat `tests/` untuk detailnya.
