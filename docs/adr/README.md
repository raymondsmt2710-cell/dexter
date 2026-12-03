# Architecture Decision Records (ADR)

Dokumen di folder ini mencatat **keputusan arsitektur penting** beserta
alasan, alternatif yang ditolak, dan konsekuensinya.

## Mengapa ADR?

Proyek ini akan berjalan 16 fase. Enam bulan dari sekarang Anda (atau
pembimbing, atau kolaborator) akan bertanya: *"kenapa dulu kita pilih fiber
section, bukan plastic hinge?"* ADR menjawab itu tanpa harus menggali riwayat
commit.

ADR juga alat **kejujuran ilmiah**: dengan mencatat keterbatasan dan
keputusan yang sadar, kita tidak bisa mengklaim fitur yang belum ada.

## Format

Setiap ADR memakai struktur ringkas:

```markdown
# ADR-NNNN: Judul keputusan

- **Status**: Proposed | Accepted | Deprecated | Superseded by ADR-XXXX
- **Tanggal**: YYYY-MM-DD
- **Konteks**: situasi & kendala
- **Keputusan**: apa yang diputuskan
- **Alternatif yang ditolak**: apa & kenapa ditolak
- **Konsekuensi**: dampak positif & negatif, hal yang harus dijaga
```

## Aturan

1. **Satu ADR = satu keputusan.** Jangan gabungkan tiga keputusan sekaligus.
2. **ADR tidak dihapus.** Bila keputusan berubah, buat ADR baru dan tandai
   yang lama `Superseded by ADR-XXXX`.
3. **Nomor tidak didaur ulang.** Nomor berikutnya = nomor tertinggi + 1.
4. **Catat yang tidak nyaman.** Keterbatasan, utang teknis, dan kompromi
   harus tercatat — bukan disembunyikan.

## Indeks

| Nomor | Judul | Status | Tanggal |
|-------|-------|--------|---------|
| [0001](0001-monorepo-layout.md) | Tata letak monorepo | Accepted | 2026-01-01 |
| [0002](0002-solver-abstraction.md) | Abstraksi mesin simulasi | Accepted | 2026-01-01 |
| [0003](0003-licensing-strategy.md) | Strategi lisensi & penggunaan OpenSees | Accepted | 2026-01-01 |
| [0004](0004-config-and-validation.md) | Konfigurasi YAML + Pydantic, anti-halusinasi | Accepted | 2026-01-01 |
| [0005](0005-testing-and-validation-strategy.md) | Strategi pengujian & gerbang validasi | Accepted | 2026-01-01 |
| [0006](0006-compute-budget.md) | Anggaran komputasi & batas perangkat keras | Accepted | 2026-01-01 |
| [0007](0007-defer-job-queue.md) | Menunda antrian kerja sampai Fase 5 | Accepted | 2026-01-01 |
| [0008](0008-docker-optional.md) | Docker opsional, pengembangan native Windows | Accepted | 2026-01-01 |
| [0009](0009-nonlinear-modeling-strategy.md) | Sendi plastis terkonsentrasi vs fiber section | Accepted | 2026-01-01 |
| [0010](0010-progressive-collapse-analysis.md) | Analisis kolom hilang: statik iteratif dengan DCR | Accepted | 2026-01-02 |
| [0011](0011-validation-strategy.md) | Validasi berlapis dengan solver referensi independen | Accepted | 2026-01-03 |
| [0012](0012-3d-elastic-model.md) | Modul 3D terpisah untuk rangka elastis | Accepted | 2026-12-03 |
| [0013](0013-gui-vertical-slice.md) | GUI vertical slice FastAPI + React/Three.js | Accepted | 2026-12-03 |
