# ADR-0009: Strategi pemodelan nonlinear — sendi plastis terkonsentrasi

- **Status**: Accepted
- **Tanggal**: 2026-01-01
- **Menggantikan**: (tidak ada)

## Konteks

Fase 1 membutuhkan analisis pushover untuk menghasilkan **kurva kapasitas**
(kekuatan, kekakuan, daktilitas, mode kegagalan). Analisis elastis linier
tidak bisa memberi itu: pada model elastis, struktur tidak pernah gagal,
kekuatan tidak pernah dibatasi, dan kurva kapasitas tidak punya puncak.

Kita perlu model inelastis. Kandidat yang realistis:

1. **Sendi plastis terkonsentrasi** — `forceBeamColumn` + `HingeRadau`,
   section di ujung = agregat elastis + material momen-plastis.
2. **Fiber section terdistribusi** — `nonlinearBeamColumn` + `fiber`,
   integrasi Legendre/Lobatto sepanjang elemen.
3. **Plastic hinge pegas diskrit** — elemen elastis + rotasi spring di ujung.

Kendala nyata: mesin 4 core / 7,8 GB (ADR-0006), dan Fase 7-10 akan
membutuhkan ribuan run. Waktu per run menentukan apakah fitur itu mungkin.

## Keputusan

**Pakai strategi 1: sendi plastis terkonsentrasi.**

Rincian teknis (semuanya diverifikasi lewat pengujian):

```
Section ujung (hinge)  = Aggregator(P, Vy, Mz)
    P  -> uniaxialMaterial Elastic(EA)
    Vy -> uniaxialMaterial Elastic(GA_eff),  GA_eff = G*(5/6)*A
    Mz -> uniaxialMaterial Hardening(EI, My, H_iso, H_kin)

Section interior        = Elastic(E, A, I)

Integrasi elemen        = HingeRadau(secI=hinge, lpI, secJ=hinge, lpJ, secE=interior)

Momen leleh             = My = S * fy = (b*h^2/6) * fy
Panjang sendi plastis   = lp = min(0.5*h, 0.1*L)
Hardening               = H_iso = 1.0e-4 * E*I   (dikalibrasi, lihat bawah)
```

## Temuan pengujian yang MENGUBAH implementasi

Ini bagian penting dari ADR: keputusan di atas bukan hasil teori saja,
tetapi hasil beberapa kegagalan yang ditemukan lewat pengujian.

| # | Gejala | Penyebab sebenarnya | Perbaikan |
|---|--------|---------------------|-----------|
| 1 | `Aggregator` gagal di semua varian | `Aggregator` TIDAK menerima objek section lain, hanya pasangan `(matTag, dof)`. Kekakuan aksial & geser HARUS lewat `uniaxialMaterial`. | Ubah ke tiga uniaxialMaterial |
| 2 | K0 = 92.59 vs teori 69.44 | `secE` (interior) salah ditunjuk ke section hinge | Pisahkan `secI/secJ` (hinge) dari `secE` (interior) |
| 3 | Hinge langsung leleh di langkah pertama, V terkunci di My | `H_iso`/`H_kin` adalah **modulus absolut**, bukan rasio terhadap E. Nilai 0.01 berarti 0.01 Pa → praktis perfectly plastic | Kalikan rasio dengan `E*I` |
| 4 | Rasio rotasi sendi ~0.04 (tidak pernah leleh) | Indeks deformasi section salah. `deformation = [eps, gamma_y, kappa_z]`, kurvatur di indeks **2**, bukan 1 | Perbaiki indeks |
| 5 | Rasio daktilitas ~1050 (tampak tak terbatas) | Melaporkan rotasi **total**, bukan **plastis**. `theta_p = (kappa - kappa_y)*lp` | Kurangi dengan rotasi leleh |
| 6 | Pushover gagal konvergen dini, hasil bergantung skala gaya referensi | Faktor beban harus naik ~10⁵ karena gaya referensi = 1 N → conditioning buruk | Normalkan pola ke ~10% berat bangunan |
| 7 | Perfectly plastic → `singular section stiffness` | Matriks fleksibilitas singular pada kondisi perfectly plastic | Beri hardening kecil (1e-4 × EI) |

Hasil kalibrasi hardening (kantilever uji, teori V_y = My/H = 40 kN):

| `hardening_ratio_iso` | `V_max` |
|---|---|
| 1e-2 | 199 kN (5,0× teori) — terlalu keras |
| 1e-3 | 56 kN (1,41×) |
| **1e-4** | **41,7 kN (1,04×)** ← dipakai |
| 1e-5 | 40,2 kN (1,005×) — lebih akurat, lebih rawan numerik |

## Alternatif yang ditolak

| Alternatif | Alasan ditolak |
|-----------|----------------|
| **Fiber section** (opsi 2) | 10–50× lebih lambat per run. Ribuan run di Fase 7 tidak realistis di mesin 4 core. Juga tidak butuh distribusi regangan serat di Fase 1. **Direncanakan untuk Fase 4** ketika interaksi M–P, beton bertulang, korosi, dan kebakaran dibutuhkan. |
| **Plastic hinge pegas** (opsi 3) | Lebih sederhana, tetapi tidak menangkap momen di sepanjang elemen dan lebih rawan masalah pada elemen dengan beban merata. |
| **Elastis + kriteria gaya** | "Kegagalan" menjadi heuristik, bukan mekanika. Melanggar semangat aturan #5 (validasi dulu). |
| **Tetap perfectly plastic** | Numerik tidak stabil (diverifikasi: singular). |
| **Hardening 1%** | Kekuatan terlalu tinggi (5× teori). |

## Konsekuensi

**Positif**
- Cepat: pushover bangunan 3 lantai selesai < 1 detik.
- Kurva kapasitas dengan puncak dan softening yang fisik.
- Kekuatan leleh **cocok dengan teori dalam 4%** (diverifikasi otomatis).
- Kekakuan awal cocok dalam 0,4%.

**Negatif / harus dijaga**
- **Tidak ada interaksi M–P.** `My` dihitung tanpa gaya aksial. Untuk kolom
  dengan aksial besar (mis. N > 0,2·fy·A), momen leleh sebenarnya lebih
  rendah → hasil Fase 1 **kurang konservatif**. Ini keterbatasan nyata yang
  dicatat di `docs/PHASE1_LIMITATIONS.md` dan harus diperbaiki di Fase 4.
- **Rotasi leleh `theta_y = phi_y * lp` sangat kecil**, sehingga rasio
  rotasi plastis tampak besar (ratusan). Ini bukan bug (sudah diverifikasi
  terhadap hitungan tangan), tetapi membuat "kapasitas rotasi" sulit
  dibandingkan langsung dengan tabel standar. Daktilitas **global**
  (d_u/d_y) lebih berguna dan dilaporkan terpisah.
- `lp = min(0,5h; 0,1L)` hanyalah heuristik. Rumus empiris yang lebih baik
  (Priestley & Park 1987; Paulay & Priestley 1992) membutuhkan parameter
  material. **PERLU VERIFIKASI** terhadap sumber yang akan dikutip.
- Batas `max_plastic_rotation_ratio = 6,0` adalah **asumsi awal**, bukan
  nilai standar. Untuk penilaian kinerja (IO/LS/CP) harus memakai tabel
  FEMA 356 atau standar yang berlaku.
- Satu material untuk semua elemen. Variasi penampang per elemen belum ada.
