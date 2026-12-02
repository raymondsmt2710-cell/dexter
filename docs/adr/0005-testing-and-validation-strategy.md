# ADR-0005: Strategi pengujian & gerbang validasi

- **Status**: Accepted
- **Tanggal**: 2026-01-01

## Konteks

Aturan #5: "jangan menambah fitur kompleks sebelum fase validasi sebelumnya
lolos". Ini aturan yang paling mudah dilanggar dalam praktik, karena kode yang
"jalan tanpa error" terasa seperti kemajuan.

Masalah mendalam: **simulator yang salah tetap menghasilkan angka yang terlihat
masuk akal.** Grafik mulus, CSV penuh, laporan rapi — semuanya bisa salah
total. Untuk bidang yang menyangkut keselamatan bangunan, ini tidak bisa
dibiarkan.

## Keputusan

Empat lapis pengujian, dengan **gerbang keras** di antaranya:

### Lapis 1 — Unit test (setiap commit)

Menguji fungsi murni: geometri, material, konversi beban, rumus gempa,
pasca-proses. **Tidak memakai solver.** Cepat (< 2 detik).

### Lapis 2 — Test integrasi solver (setiap commit, bila solver ada)

Membandingkan hasil OpenSees dengan **solusi analitik yang bisa dihitung
tangan**:

| Yang diuji | Rumus acuan |
|-----------|-------------|
| Deformasi aksial kolom | δ = PL/(AE) |
| Reaksi balok sederhana | R = qL/2 |
| Momen tengah balok | M = qL²/8 |
| Lendutan balok | δ = 5qL⁴/(384EI) |
| Keseimbangan global | ΣR = ΣW |
| Geser dasar gempa | V = Cs·W |
| Matriks transformasi | T·Tᵀ = I |

Tes ini ditandai `@pytest.mark.solver` dan **dilewati** (bukan gagal) bila
OpenSeesPy tidak terpasang, agar kontributor tanpa solver tetap bisa bekerja.

### Lapis 3 — Gerbang validasi (Fase 3) — **HARD GATE**

Membandingkan hasil dengan benchmark literatur publik yang nilai acuannya
diketahui. **Fase 4 dan seterusnya TIDAK BOLEH dimulai sebelum gerbang ini
lolos.** Kriteria lolos harus ditetapkan **sebelum** menjalankan tes (agar
tidak "menyesuaikan ambang sampai lulus"), dan disimpan di
`docs/VALIDATION_REPORT.md` beserta selisih aktualnya.

Bila hasil tidak cocok: **laporkan jujur**, selidiki penyebabnya, dan jangan
lanjut. Ini bukan kegagalan proyek — ini justru nilai ilmiahnya.

### Lapis 4 — Audit lisensi & lingkungan (setiap commit, CI)

`structcollapse-licenses` dan `structcollapse-doctor` dijalankan di CI.
Audit lisensi gagal (exit 1) bila ada paket GPL/AGPL baru masuk.

## Prinsip yang dipegang

1. **Tes harus bisa GAGAL.** Tes yang tidak pernah gagal tidak menguji apa pun.
   Setiap tes baru diperiksa: "kalau saya rusak kodenya, apakah tes ini gagal?"
2. **Uji tanda, bukan hanya besaran.** Kesalahan tanda (tarik vs tekan,
   positif vs negatif) adalah bug paling umum di analisis struktur dan
   paling berbahaya karena hasilnya terlihat wajar. Ada tes khusus kalibrasi
   tanda.
3. **Jangan menguji implementasi, uji perilaku.** Tes memeriksa *hasil fisika*,
   bukan apakah fungsi internal dipanggil.
4. **Data sintetis ≠ validasi.** Melatih dan menguji model ML pada simulator
   yang sama hanya membuktikan model cocok dengan simulator. Ini dicatat
   sebagai keterbatasan Fase 10, bukan sebagai bukti kebenaran.

## Alternatif yang ditolak

| Alternatif | Alasan ditolak |
|-----------|----------------|
| Hanya unit test, tanpa perbandingan analitik | Tidak menangkap kesalahan satuan dan tanda |
| Hanya test "kode tidak error" | Tidak membuktikan angka benar |
| Validasi hanya di akhir proyek | Terlambat; seluruh fase di atas fondasi salah |
| Menetapkan ambang toleransi setelah melihat hasil | Menyesuaikan bukti dengan kesimpulan (tidak ilmiah) |

## Konsekuensi

**Positif**
- Setiap fase punya bukti kebenaran yang bisa ditunjukkan ke pembimbing.
- Bug tanda & satuan tertangkap lebih awal.

**Negatif / harus dijaga**
- Menulis tes validasi memakan waktu — sering lebih lama daripada menulis
  fiturnya. Ini investasi yang disengaja.
- Sebagian perilaku (mis. konvergensi nonlinear pada softening) sulit
  diverifikasi dengan rumus tangan; butuh benchmark literatur (Fase 3).
- **Keterbatasan yang diakui**: solusi analitik hanya tersedia untuk kasus
  linier/sederhana. Perilaku nonlinear dan keruntuhan **harus** diverifikasi
  terhadap benchmark publik di Fase 3, dan idealnya terhadap pengujian
  laboratorium atau software tervalidasi yang dipakai pembimbing.
