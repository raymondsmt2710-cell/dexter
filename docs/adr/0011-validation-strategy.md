# ADR-0011: Validasi berlapis dengan solver referensi independen

- **Status**: Accepted
- **Tanggal**: 2026-01-03
- **Terkait**: ADR-0005 (strategi validasi), ADR-0009 (sendi plastis)

## Konteks

Fase 3 adalah gerbang keras: fitur baru tidak boleh ditambah sebelum hasil
simulasi bisa dipercaya. Pertanyaannya: **dipercaya terhadap apa?**

Pilihan pembanding:

1. **Rumus analitik** (balok/kantilever). Murah, transparan, tetapi hanya
   untuk kasus sederhana.
2. **Software komersial** (SAP2000/ETABS/ABAQUS/ANSYS). Mendekati praktik,
   tetapi berbayar, tidak tersedia di lingkungan proyek, dan hasilnya sendiri
   perlu diverifikasi.
3. **Eksperimen laboratorium**. Paling kuat, tetapi butuh data dan biaya.
4. **Implementasi independen** (direct stiffness NumPy). Bisa menguji rangka
   kompleks, murah, tetapi berbagi asumsi teori yang sama.
5. **Tidak memvalidasi**, hanya percaya pada OpenSees. Paling murah, paling
   berbahaya.

Kendala: proyek belajar mandiri, tanpa lisensi komersial, tanpa lab, dan
tanpa deadline ketat. Perangkat keras terbatas (ADR-0006).

## Keputusan

**Pakai validasi berlapis: analitik + implementasi independen sekarang;
eksperimen/komersial dicatat sebagai pekerjaan yang belum dilakukan.**

Isi paket `src/structcollapse/validation/`:

| Modul | Peran |
|-------|-------|
| `reference.py` | Solver elastis independen (direct stiffness, NumPy) |
| `benchmarks.py` | Definisi kasus + nilai acuan + toleransi + referensi |
| `runner.py` | Menjalankan kasus, menghitung selisih, mencatat kegagalan |
| `report.py` | Laporan Markdown jujur |
| `__main__.py` | CLI `python -m structcollapse.validation` |

Kasus yang dipakai:

| Kasus | Jenis | Alasan |
|-------|-------|--------|
| Kantilever lateral | analitik | Menguji lentur, rotasi, momen, reaksi |
| Kantilever aksial | analitik | Menguji aksial dan konvensi tanda |
| Balok sederhana | analitik | Menguji assembling multi-elemen |
| Portal 1 bentang | pembanding | Menguji rangka kompleks vs solver kedua |
| Pushover kantilever | nonlinear | Menguji kekakuan awal & beban leleh |

Keputusan rinci:

| Aspek | Nilai | Alasan |
|-------|-------|--------|
| Toleransi elastis | 1e-6 relatif | Solusi nodal eksak; selisih besar = bug |
| Toleransi pushover kekakuan | 5% | Diskretisasi integrasi sendi |
| Toleransi pushover kekuatan | 10% | Definisi leleh & lokalisasi plastisitas |
| Kode keluar CLI | 0 lulus / 1 gagal | Bisa dipakai sebagai gerbang CI |
| Kegagalan satu kasus | dicatat, lanjut | Laporan harus lengkap, bukan berhenti di kasus pertama |

## Alternatif yang ditolak

| Alternatif | Alasan ditolak |
|-----------|----------------|
| Hanya percaya OpenSees | Tidak membuktikan implementasi kita benar |
| Hanya software komersial | Tidak tersedia; hasilnya juga perlu diverifikasi |
| Hanya eksperimen | Tidak ada data/lab; menunda seluruh proyek |
| Hanya analitik | Tidak menguji rangka kompleks |
| Toleransi longgar agar selalu lulus | Menghapus nilai validasi |

## Konsekuensi

**Positif**
- Ada pembanding independen yang bisa dijalankan ulang kapan saja.
- Selisih terlihat sebagai angka, bukan klaim "sudah dicek".
- Kegagalan tercatat otomatis dan tidak bisa disembunyikan.
- Bisa dijadikan gerbang CI (`structcollapse-validate`).

**Negatif / harus dijaga**
- **Bukan validasi terhadap kenyataan.** Dua implementasi bisa sama-sama
  salah bila teorinya salah.
- **Belum ada eksperimen/software komersial.** Ini pekerjaan lanjutan.
- **Kasus masih sedikit** (5). Belum mencakup rangka banyak lantai, beban
  terbagi, atau perilaku siklik.
- **Pushover hanya dicek di kekakuan awal & beban leleh**, bukan seluruh
  kurva.
- **Keruntuhan progresif belum dibenchmark** terhadap GSA/UFC/eksperimen.

## Referensi

- Gere & Goodno, *Mechanics of Materials*.
- McGuire, Gallagher & Ziemian, *Matrix Structural Analysis*.
- Cook et al., *Concepts and Applications of Finite Element Analysis*.
- Scott & Fenves (2006), *J. Struct. Eng.* 132(2):244–252.
- ASME V&V 10-2019, *Standard for Verification and Validation in
  Computational Solid Mechanics* (konsep verifikasi vs validasi).
- GSA (2016), *Progressive Collapse Analysis and Design Guidelines*.
- UFC 4-023-03, *Design of Buildings to Resist Progressive Collapse*.
