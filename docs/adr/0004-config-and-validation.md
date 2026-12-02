# ADR-0004: Konfigurasi YAML + Pydantic, dan pemisahan parameter teknik

- **Status**: Accepted
- **Tanggal**: 2026-01-01

## Konteks

Aturan #9 proyek: "konfigurasi lewat file (bukan hard-code)". Aturan #4:
"jangan mengarang parameter teknik atau nilai standar".

Kedua aturan ini bisa saling bertabrakan bila tidak hati-hati. Konfigurasi
global yang berisi `sds: 0.6` akan **mengarang parameter gempa** — persis
yang dilarang.

## Keputusan

**Pisahkan dua jenis parameter secara tegas:**

| Jenis | Contoh | Tempat | Boleh punya default? |
|-------|--------|--------|---------------------|
| **Operasional / numerik** | toleransi konvergensi, jumlah iterasi, path direktori, port API, seed RNG | `config/default.yaml` | **Ya** |
| **Teknik / desain** | Sds, Sd1, R, Ie, Ct, x, TL, fy, fc', batas drift, faktor beban, fraksi massa beban hidup | Input pengguna per proyek (DB/model, Fase 5) | **TIDAK** |

Implementasi:
1. `config/default.yaml` hanya berisi parameter operasional.
2. `src/structcollapse/config.py` memvalidasi dengan Pydantic v2
   (`extra="forbid"`, `frozen=True`).
3. Ada **tes penjaga** (`tests/test_config.py::TestAntiHalusinasi`) yang
   memeriksa bahwa skema konfigurasi tidak memuat kunci terlarang seperti
   `sds`, `fy`, `fc_prime`, `drift_limit`. Tes ini akan **gagal** bila
   seseorang menambahkan parameter teknik ke konfigurasi global.

`extra="forbid"` juga mencegah typo: `max_iteration` (kurang 's') akan
menghasilkan error, bukan diam-diam memakai default.

## Alternatif yang ditolak

| Alternatif | Alasan ditolak |
|-----------|----------------|
| Semua di `.env` / env var | Tidak mendukung struktur bersarang; sulit dibaca |
| Semua di Python (`settings.py` dengan konstanta) | Mengubah konfigurasi butuh edit kode; tidak bisa beda per lingkungan |
| Argumen CLI untuk semuanya | Tidak praktis untuk puluhan parameter |
| Dataclass biasa tanpa validasi | Tidak ada validasi; typo dan nilai salah lolos |
| Satu file konfigurasi berisi parameter teknik dengan default | Melanggar aturan #4 |

## Konsekuensi

**Positif**
- Aturan #4 ditegakkan **oleh mesin**, bukan oleh ingatan.
- Editor memberi autocomplete karena tipe lengkap.
- Konfigurasi salah ditolak lebih awal dengan pesan jelas.

**Negatif / harus dijaga**
- Menambah parameter operasional baru butuh dua edit (YAML + skema) — ini
  disengaja agar tidak ada parameter "liar".
- Pydantic menambah dependensi (~2 MB). Dapat diterima.
- Parameter teknik kini tersebar di input pengguna; Fase 5 harus mendesain
  skema database yang rapi untuk itu.
