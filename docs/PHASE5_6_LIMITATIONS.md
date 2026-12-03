# Batasan GUI Vertical Slice (Fase 5A/6A)

> **DISCLAIMER**: Alat bantu analisis awal. Tidak menggantikan perhitungan dan
> pengesahan insinyur sipil bersertifikat.

Dokumen ini wajib dibaca sebelum memakai GUI. GUI adalah **vertical slice**
pertama, bukan produk akhir.

## 1. Fisika yang dipakai

- Rangka 3D **elastis linier**, 6 DOF per node (`UX, UY, UZ, RX, RY, RZ`).
- Elemen Euler–Bernoulli, penampang persegi panjang seragam.
- Beban nodal: gravitasi vertikal dan satu beban lateral di node atap.
- Tumpuan dasar: jepit (`fixed`) atau sendi (`pinned`).
- Hasil adalah **total gravitasi + lateral** dari satu analisis statik.

## 2. Yang BELUM ada

- Nonlinearitas material, fiber section, sendi plastis 3D, dan kurva pasca-leleh.
- Efek P-Delta dan analisis orde kedua.
- Diafragma pelat, aksi komposit, dan distribusi beban ke pelat.
- Beban terbagi, beban gempa dinamis, time history, dan respons spektrum.
- Analisis kolom hilang/keruntuhan progresif 3D.
- Impor IFC/BIM dan editor node/element bebas.
- Database, antrian pekerjaan, autentikasi, dan deployment produksi.
- Prediksi AI/ML. Tidak ada angka AI di GUI ini.
- Validasi eksperimen laboratorium atau perbandingan software komersial.

## 3. Batasan antarmuka

- Model hanya dibangkitkan dari grid: jumlah bentang X/Z, jumlah lantai, lebar
  bentang, tinggi lantai, penampang, dan material.
- Viewer menampilkan garis rangka asli dan bentuk terdeformasi dengan faktor
  skala otomatis. Faktor skala adalah alat bantu visual, **bukan** deformasi
  sebenarnya.
- Warna dan label membantu membaca hasil, bukan menyatakan status aman/tidak
  aman.
- `web/dist` harus dibangun dengan `npm run build`; tanpa itu API tetap jalan
  tetapi UI belum tersedia.
- Docker belum diuji untuk GUI dan belum memuat tahap build frontend. Jalur
  utama saat ini adalah native Windows.

## 4. Batasan interpretasi

1. Perpindahan kecil bukan bukti bangunan aman; yang belum diperiksa meliputi
   kekuatan, stabilitas, daktilitas, dan detail sambungan.
2. Reaksi dasar yang seimbang hanya menunjukkan konsistensi statik model,
   bukan validasi desain.
3. Nilai contoh (E baja nominal, penampang 0,30×0,50 m, beban 20 kN/node,
   lateral 15 kN) adalah **angka demonstrasi**. Hitung beban dari SNI 1727/
   SNI 1726 dan material dari sertifikat proyek nyata.
4. Hasil tidak boleh dipakai sebagai satu-satunya dasar keputusan desain atau
   keselamatan bangunan.

## 5. Lisensi solver

OpenSeesPy memakai lisensi UC Berkeley yang membatasi penggunaan komersial.
Lihat [`LICENSES.md`](LICENSES.md). Untuk produk komersial, urus izin atau
ganti mesin simulasi.
