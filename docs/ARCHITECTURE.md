# Arsitektur StructCollapse AI

> **DISCLAIMER**: Alat bantu analisis awal. Tidak menggantikan perhitungan dan
> pengesahan insinyur sipil bersertifikat.

Dokumen ini menjelaskan **bagaimana sistem disusun** dan **mengapa**.
Keputusan individual dicatat di `docs/adr/`.

## 1. Visi dalam satu paragraf

Pengguna memberi model bangunan. Sistem membangkitkan banyak skenario bahaya
(gempa, overload, kolom hilang, korosi, kebakaran, dan kombinasinya),
menjalankannya pada mesin fisika nonlinear sampai keruntuhan, mencari
kombinasi paling merusak dengan AI, lalu melaporkan titik lemah, urutan
kegagalan, dan rekomendasi perkuatan dalam bahasa Indonesia.

## 2. Alur data (target akhir)

```
 [Input model]          [Skenario]          [Simulasi]         [Analisis]        [Keluaran]
 ┌───────────┐         ┌──────────┐        ┌──────────┐       ┌──────────┐      ┌──────────┐
 │ Editor 3D │         │ LHS/MC   │        │ OpenSees │       │ Fragility│      │ Laporan  │
 │ IFC/BIM   │────────▶│ Kombinasi│───────▶│ Pushover │──────▶│ DCR      │─────▶│ PDF (ID) │
 │ JSON/API  │         │ Worst-case│       │ Time-hist│       │ Robustness│     │ Viewer 3D│
 └───────────┘         └──────────┘        └──────────┘       └──────────┘      └──────────┘
                              ▲                                       │
                              │              ┌──────────┐             │
                              └──────────────│ Surrogate│◀────────────┘
                                             │ (verifikasi wajib)     │
                                             └──────────┘
```

## 3. Lapisan kode (dijaga ketat)

```
┌─────────────────────────────────────────────────────────────────┐
│  Antarmuka    cli/  api/ (Fase 5A)  web/ (Fase 6A)              │
├─────────────────────────────────────────────────────────────────┤
│  Orkestrasi   scenarios/ (Fase 7)   reporting/ (Fase 13)        │
├─────────────────────────────────────────────────────────────────┤
│  Analisis     analysis/   → drift, DCR, keruntuhan, fragility   │
├─────────────────────────────────────────────────────────────────┤
│  Mesin        engine/     → abstraksi + implementasi OpenSees   │
├─────────────────────────────────────────────────────────────────┤
│  Domain       model/  loads/  → bangunan, beban, skenario       │
├─────────────────────────────────────────────────────────────────┤
│  Fondasi      core/   config.py  → geometri, material, satuan   │
└─────────────────────────────────────────────────────────────────┘
```

**Aturan ketergantungan:** panah hanya boleh mengarah ke bawah. `core` tidak
boleh mengimpor `engine`; `analysis` tidak boleh mengimpor `cli`.

Konsekuensi penting: **`core`, `model`, `loads`, `analysis` dapat diuji tanpa
OpenSees terpasang.** Ini yang membuat CI cepat dan mesin bisa diganti.

## 4. Mengapa ada abstraksi mesin simulasi

Lihat [ADR-0002](adr/0002-solver-abstraction.md). Ringkas: OpenSeesPy
lisensinya membatasi komersial ([ADR-0003](adr/0003-licensing-strategy.md)),
dan untuk unit test memuat OpenSees itu lambat.

```python
# engine/base.py (Fase 1)
class SimulationEngine(Protocol):
    def run_gravity(self, loads) -> AnalysisResult: ...
    def run_pushover(self, target) -> PushoverResult: ...
    def run_seismic(self, gravity, lateral) -> AnalysisResult: ...
```

`AnalysisResult` adalah dataclass netral — tidak tahu solver mana yang
menghasilkannya. Normalisasi (mis. konvensi tanda) terjadi **di dalam** engine.

## 5. Pemisahan parameter: operasional vs teknik

Ini prinsip yang paling sering dilanggar di proyek semacam ini.

| Jenis | Contoh | Tempat | Default? |
|-------|--------|--------|----------|
| Operasional | toleransi konvergensi, iterasi maks, path, port | `config/default.yaml` | Boleh |
| Teknik | Sds, R, Ie, fy, fc', batas drift, faktor beban | Input pengguna per proyek | **Tidak boleh** |

Alasan: memberi default `Sds = 0.6` berarti sistem **mengarang parameter gempa**
untuk lokasi yang tidak diketahuinya. Ini berbahaya dan melanggar aturan #4.
Lihat [ADR-0004](adr/0004-config-and-validation.md).

## 6. Rencana komponen per fase

| Fase | Komponen | Lapisan |
|------|----------|---------|
| 0 | config, tools, ADR, CI | fondasi |
| 1 | core, model, loads, engine, analysis (2D) | domain + mesin |
| 2 | analysis (keruntuhan), engine (remove element) | analisis (✅) |
| 3 | validation/ (solver referensi, benchmark), docs/VALIDATION_REPORT.md | verifikasi (✅) |
| 4A | core/geometry3d, model/frame3d, engine/frame3d_solver (elastis) | domain + mesin (✅) |
| 4B | core (material nonlinear/fiber), analisis 3D nonlinear | domain |
| 5A | api/ (FastAPI health/demo/analyze) | antarmuka (✅) |
| 5B | services/, db/, antrian, progres | infra |
| 6A | web/ (React + Three.js viewer) | antarmuka (✅) |
| 6B | editor penuh, simpan/muat model | antarmuka |
| 7 | scenarios/ | orkestrasi |
| 8 | analysis/fragility.py | analisis |
| 9 | standards/ (SNI) | domain |
| 10 | ml/ | orkestrasi |
| 11 | bim/ (IfcOpenShell) | input |
| 12 | design/ (rekomendasi) | orkestrasi |
| 13 | reporting/ (PDF + LLM) | keluaran |
| 14 | viz/ (puing) | visual |
| 15 | auth, ops | infra |

### Lapisan validasi (Fase 3)

`validation/` sengaja **tidak** bergantung pada `engine`. Ia berisi:

```
reference.py    solver elastis independen (direct stiffness, NumPy)
benchmarks.py   kasus + nilai acuan + toleransi + referensi
runner.py       jalankan OpenSees, hitung selisih, catat kegagalan
report.py       laporan Markdown jujur
__main__.py     CLI python -m structcollapse.validation
```

Aturan: `validation` boleh mengimpor `engine` (untuk menjalankan mesin
utama) dan `model`/`core`, tetapi **`engine` tidak boleh mengimpor
`validation`**. Validasi adalah pengamat, bukan bagian dari jalur produksi.

Kegagalan satu kasus dicatat dan dilaporkan; ia tidak menghentikan kasus
lain. Kode keluar CLI 1 bila ada kegagalan, sehingga bisa dipakai sebagai
gerbang CI.

Lihat [ADR-0011](adr/0011-validation-strategy.md) dan
[VALIDATION.md](VALIDATION.md).

### Modul 3D terpisah (Fase 4A)

Rangka 3D sengaja **tidak** dibuat dengan merefaktor kode 2D. Modul 3D
berdiri sendiri agar jalur 2D yang sudah divalidasi tetap utuh
([ADR-0012](adr/0012-3d-elastic-model.md)).

```
core/geometry3d.py          Node3D, sumbu lokal, transformasi 3D
model/frame3d.py            Frame3DModel + validasi 6 DOF
model/generator3d.py        generator grid 3D deterministik
engine/opensees_bridge3d.py pembangunan model OpenSees 3D
engine/frame3d_solver.py    solver elastis 3D
engine/results3d.py         Frame3DResult (6-tuple / 12-tuple)
validation/reference3d.py   solver referensi direct stiffness 3D
validation/benchmarks3d.py  enam kasus validasi 3D
validation/runner3d.py      runner + penilaian selisih
validation/report3d.py      laporan Markdown 3D
```

**Aturan ketergantungan:**

```
3D boleh mengimpor core/model/engine yang sudah ada.
2D TIDAK boleh mengimpor modul 3D.
engine tidak boleh mengimpor validation.
```

Konsekuensi: `--suite 2d` dan `--suite 3d` dijalankan terpisah; keduanya
harus lulus di CI. Fase 4A hanya elastis linier; fiber, P-Delta, diafragma,
dan kolom hilang 3D belum ada.

### GUI vertical slice (Fase 5A/6A)

Slice pertama menghubungkan solver 3D yang sudah tervalidasi ke browser tanpa
mengubah jalur fisika:

```text
web/ (Vite + React + TypeScript)
  ControlPanel   form parameter grid
  FrameViewer    Three.js: garis rangka + deformasi
  ResultsPanel   ringkasan perpindahan/reaksi + disclaimer
        │ HTTP JSON
        ▼
src/structcollapse/api/
  schemas.py     kontrak Pydantic request/response
  service.py     generate_frame3d → Frame3DSolver → serialisasi
  app.py         endpoint + static serving web/dist
  __main__.py    runner uvicorn (structcollapse-api)
        │
        ▼
model/generator3d.py → engine/frame3d_solver.py → OpenSeesPy
```

**Aturan ketergantungan:**

```text
api boleh mengimpor model/engine/core.
engine dan model TIDAK boleh mengimpor api.
web hanya bicara JSON; tidak tahu OpenSees.
```

**Kontrak endpoint:**

| Endpoint | Isi |
|----------|-----|
| `GET /api/health` | `status`, `solver_available`, `version` |
| `GET /api/demo` | request contoh bertanda `PERLU VERIFIKASI` |
| `POST /api/analyze` | geometri, perpindahan, reaksi, ringkasan, disclaimer |

Bila `web/dist` ada, FastAPI memasangnya di `/` setelah route API. Bila tidak,
API tetap berjalan dan UI hanya tersedia setelah `npm run build`. Tanpa
OpenSeesPy, `/api/analyze` mengembalikan 503, bukan 500. Lihat
[ADR-0013](adr/0013-gui-vertical-slice.md) dan
[PHASE5_6_LIMITATIONS.md](PHASE5_6_LIMITATIONS.md).

## 7. Alur eksekusi satu skenario (target Fase 7)

```
1. Validasi model                  → ModelValidationError
2. Bangun skenario (parameter)     → Scenario
3. Bangun model OpenSees           → engine.build()
4. Tahap 1: gravitasi              → harus konvergen
5. Tahap 2: bahaya (pushover/gempa/kolom hilang)
6. Loop: periksa kriteria gagal    → hapus elemen, lanjut
7. Kumpulkan riwayat               → FailureSequence
8. Pasca-proses                     → DCR, drift, luas keruntuhan
9. Simpan hasil (serializable)     → ScenarioResult
```

Setiap langkah bisa gagal, dan **kegagalan adalah data**: "tidak konvergen"
pada langkah 5 adalah indikasi keruntuhan, bukan bug. Ini harus dibedakan
dengan hati-hati dari bug numerik.

### Implementasi Fase 2 (kolom hilang)

```
analysis/column_loss_config.py   konfigurasi + validasi (DLF, kriteria, ambang)
analysis/scenarios.py            skenario per kolom lantai dasar
analysis/progressive_collapse.py loop: analisis -> DCR -> hapus -> ulangi
output/collapse_report.py        laporan Indonesia + CSV
engine/opensees_bridge.py        filter elemen/node yang dihapus
engine/frame2d_solver.py         removed_element_tags + load_steps
```

Urutan satu iterasi:

```
1. bangun model tanpa elemen yang sudah gagal
2. analisis gravitasi (LoadControl bertahap, beban x DLF)
3. tolak hasil bila perpindahan nodal > 10% tinggi (tidak fisik)
4. hitung DCR = max(|M_i|,|M_j|)/Mp dan rotasi plastis
5. elemen gagal -> tambahkan ke daftar hapus -> ulangi
```

Lihat [ADR-0010](adr/0010-progressive-collapse-analysis.md) dan
[PHASE2_LIMITATIONS.md](PHASE2_LIMITATIONS.md).

## 8. Kejujuran: apa yang sistem ini BUKAN

1. **Bukan pengganti insinyur.** Semua keluaran berlabel disclaimer.
2. **Bukan alat desain.** Ia menilai ketahanan, bukan menghasilkan gambar kerja.
3. **Prediksi AI bukan hasil fisika.** Setiap keluaran surrogate wajib
   ditandai "prediksi model" + ukuran ketidakpastian, dan temuan kritis wajib
   diverifikasi simulasi penuh (aturan #6).
4. **Visual keruntuhan (Fase 14) adalah visualisasi, bukan hasil teknik.**
   Harus diberi label jelas di UI.
5. **Beban ledakan/benturan hanya tingkat ekuivalen** sesuai GSA/UFC untuk
   menilai ketahanan. Tidak ada detail yang membantu merancang serangan
   (aturan #8).

## 9. Batasan perangkat keras

Mesin pengembangan: i5-10210U (4 core), 7,8 GB RAM, MX250 2 GB, tanpa Docker.
Konsekuensi pada ruang lingkup ada di
[ADR-0006](adr/0006-compute-budget.md). Ringkas: **2D dulu, dataset kecil,
ML mulai dari MLP, paralelisasi lewat proses.**

## 10. Utang teknis yang dicatat

| Utang | Kapan dilunasi | Risiko |
|-------|----------------|--------|
| Antrian kerja + database ditunda | Fase 5B | Fase 7 bergantung padanya |
| Docker belum diuji | Sebelum deploy | Bisa gagal saat dibutuhkan |
| Aturan ketergantungan lapisan tidak dicek otomatis | Kapan saja (tambah `import-linter`) | Spaghetti code perlahan |
| Belum ada autentikasi | Fase 15 | Jangan deploy publik sebelum ini |
| Validasi nonlinear belum ada | Fase 3 (gerbang) | **Blocker** untuk fase berikutnya |
