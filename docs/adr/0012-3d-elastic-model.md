# ADR-0012: Modul 3D terpisah untuk rangka elastis

- **Status**: Accepted
- **Tanggal**: 2026-12-03
- **Terkait**: ADR-0009 (sendi plastis vs fiber), ADR-0011 (strategi validasi)

## Konteks

Fase 4 memperluas platform dari rangka 2D ke 3D. Ada dua keputusan yang
saling terkait:

1. Apakah kode 2D yang sudah divalidasi **direfaktor** menjadi satu kode
   generik untuk 2D dan 3D?
2. Apakah 3D langsung memakai fiber/nonlinear, atau elastis dulu?

Kendala:

- Kode 2D adalah **gerbang validasi yang sudah lulus** (Fase 3). Ia dipakai
  analisis kolom hilang dan laporan Fase 2. Regresi di sini mahal.
- Waktu dan perangkat keras terbatas (ADR-0006). Debugging 3D nonlinear
  sekaligus akan mencampur dua sumber kesalahan: geometri dan material.
- Pengguna memilih **3D dulu, fiber kemudian** (Fase 4A lalu 4B).

## Keputusan

**Buat modul 3D terpisah; jangan menyentuh jalur produksi 2D.**

Modul baru:

| Modul | Peran |
|-------|-------|
| `core/geometry3d.py` | `Node3D`, sumbu lokal, matriks transformasi 3D |
| `model/frame3d.py` | `Frame3DModel` + validasi 6 DOF |
| `model/generator3d.py` | Generator grid 3D deterministik |
| `engine/opensees_bridge3d.py` | Pembangunan model OpenSees 3D |
| `engine/frame3d_solver.py` | Solver elastis 3D |
| `engine/results3d.py` | `Frame3DResult` (6-tuple / 12-tuple) |
| `validation/reference3d.py` | Solver referensi direct stiffness 3D |
| `validation/benchmarks3d.py` | Enam kasus validasi 3D |
| `validation/runner3d.py` | Runner + penilaian selisih |
| `validation/report3d.py` | Laporan Markdown 3D |

Aturan ketergantungan:

```
3D boleh mengimpor core/model/engine yang sudah ada.
2D TIDAK boleh mengimpor modul 3D.
engine tidak boleh mengimpor validation.
```

Fase 4A dibatasi pada **elastis linier**. Fiber section, nonlinearitas,
P-Delta, diafragma, dan kolom hilang 3D ditunda ke Fase 4B atau setelahnya.

## Alternatif yang ditolak

| Alternatif | Alasan ditolak |
|-----------|----------------|
| Refaktor 2D menjadi generik 2D/3D | Risiko regresi pada jalur yang sudah divalidasi; waktu debugging lebih besar |
| Hanya OpenSees, tanpa solver referensi 3D | Tidak membuktikan implementasi kita benar; melanggar ADR-0011 |
| Langsung 3D nonlinear/fiber | Mencampur error geometri dan material; sulit dilokalisasi |
| Menyalin kode 2D lalu mengubah indeks | Duplikasi besar dan rawan salah; lebih baik modul 3D yang jelas batasnya |
| Memakai library eksternal untuk transformasi 3D | Menambah dependensi dan lisensi; transformasi sederhana bisa ditulis sendiri dengan referensi |

## Konsekuensi

**Positif**

- Jalur 2D tetap utuh dan dapat diuji ulang kapan saja.
- Batas modul jelas: mudah mengetahui mana kode 2D dan mana 3D.
- Validasi 3D bisa memakai solver referensi independen tanpa mengganggu
  produksi.
- Fase 4B dapat menambahkan fiber pada modul 3D tanpa menyentuh 2D.

**Negatif / harus dijaga**

- **Duplikasi disengaja**: beberapa konsep (validasi model, pola beban,
  pengumpulan hasil) mirip antara 2D dan 3D. Perbaikan bug generik harus
  diterapkan di dua tempat.
- **Dua jalur validasi**: `--suite 2d` dan `--suite 3d` harus sama-sama
  dijalankan di CI.
- **Belum ada 3D nonlinear**: hasil 3D hanya elastis sampai Fase 4B.
- **Beban nodal saja**: belum ada diafragma atau beban terbagi; pengguna
  harus mengonversi beban sendiri.
- **Risiko divergensi API** antara model 2D dan 3D bila tidak disiplin.

## Referensi

- McGuire, Gallagher & Ziemian, *Matrix Structural Analysis* (elemen rangka
  3D, matriks transformasi).
- Cook et al., *Concepts and Applications of Finite Element Analysis*.
- Gere & Goodno, *Mechanics of Materials* (aksial, lentur, torsi).
- Timoshenko & Goodier, *Theory of Elasticity* (torsi St. Venant).
- Roark's *Formulas for Stress and Strain* (konstanta torsi persegi).
- ADR-0005, ADR-0009, ADR-0011.
