# Log Kinerja

> Tujuan file ini: mencegah **perkiraan optimistis berulang**. Setiap klaim
> waktu eksekusi di roadmap harus punya angka terukur di sini.
> Lihat [ADR-0006](adr/0006-compute-budget.md).
>
> Format: tanggal | fase | pekerjaan | model | waktu | catatan

## Lingkungan acuan

| Item | Nilai |
|------|-------|
| OS | Windows 11 |
| CPU | Intel Core i5-10210U, 4 core / 8 thread, 1,6 GHz base |
| RAM | 7,8 GB |
| GPU | NVIDIA GeForce MX250, 2 GB VRAM |
| Python | 3.12.10 |
| OpenSeesPy | 3.8.0.0 |
| Docker | tidak terpasang |

## Catatan pengukuran

| Tanggal | Fase | Pekerjaan | Model | Waktu | Catatan |
|---------|------|-----------|-------|-------|---------|
| 2026-01-01 | 0 | `pytest` (163 tes, termasuk 11 tes solver) | — | 0,5–5,5 s | Sangat cepat; solver dipakai pada beberapa tes |
| 2026-01-01 | 0 | `structcollapse-doctor` | — | ~1 s | Termasuk deteksi RAM via ctypes |
| 2026-01-01 | 0 | audit lisensi (31 paket) | — | ~8 s | Subprocess `pip-licenses` |
| 2026-01-01 | 1 | analisis gravitasi + gempa, rangka 2D 2×3 | 2 bentang, 3 lantai, 12 node, 17 elemen | < 0,5 s | Statik linier, sangat cepat |

## Ruang untuk diisi pada fase berikutnya

| Fase | Yang harus diukur | Target awal (belum terverifikasi) |
|------|-------------------|-----------------------------------|
| 1 | Pushover 200 langkah, 2D 5 lantai | 1–5 s |
| 2 | Satu skenario kolom hilang, 2D | 5–30 s |
| 4 | Nonlinear 2D + fiber, 5 lantai | 5–30 s |
| 4 | Nonlinear 3D sederhana | 30–120 s |
| 7 | 100 skenario, 4 worker | ? |
| 10 | Training MLP, 1000 sampel | ? |

**Aturan**: jangan mengisi kolom "waktu" dengan perkiraan. Hanya angka
terukur, atau tanda `?` bila belum diukur.
