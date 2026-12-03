# Desain — GUI Vertical Slice Fase 5–6

- **Tanggal**: 2026-12-03
- **Status**: Disetujui (pemilik proyek memberi kebebasan penuh)
- **Terkait**: ADR-0002 (abstraksi mesin), ADR-0012 (modul 3D), Fase 4A

## 1. Intent

Memberi antarmuka browser pertama untuk StructCollapse AI: pengguna dapat
melihat model rangka 3D, menjalankan analisis elastis, dan memeriksa
perpindahan serta reaksi tanpa mengetik perintah Python.

Ini adalah **vertical slice** dari Fase 5 (API) dan Fase 6 (frontend):
jalur ujung-ke-ujung yang benar-benar berjalan, bukan prototipe sekali pakai.
Database, antrian, autentikasi, dan editor penuh menyusul.

## 2. Goals

1. Satu perintah menjalankan backend dan UI di `http://127.0.0.1:8000`.
2. Model demo 3D dapat dijalankan dan dilihat dari browser.
3. Parameter utama dapat diubah: jumlah bentang X/Z, jumlah lantai, lebar
   bentang, tinggi lantai, penampang, beban gravitasi, beban lateral.
4. Viewer 3D menampilkan rangka asli dan bentuk terdeformasi, bisa diputar
   dan di-zoom.
5. Panel hasil menampilkan perpindahan atap, perpindahan maksimum, dan
   total reaksi dasar.
6. Disclaimer wajib terlihat di UI dan di response API.
7. Ada tes backend dan build frontend yang dapat diulang.

## 3. Non-goals

- Database, antrian pekerjaan, WebSocket progres, autentikasi.
- Impor IFC/BIM.
- Editor node/element bebas (hanya generator grid).
- Analisis nonlinear, fiber, P-Delta, beban terbagi, diafragma pelat.
- Analisis kolom hilang/keruntuhan progresif 3D.
- Prediksi AI/ML.
- Deployment produksi (Docker, reverse proxy, TLS).

## 4. Anti-goals

- Menampilkan angka sebagai "aman" atau "desain final".
- Menyembunyikan ketidakpastian atau batasan di balik UI yang rapi.
- Menambah fitur sebelum jalur dasar terbukti berjalan.

## 5. Constraints

- Windows 11, PowerShell, Python 3.12, Node.js 26, npm 11.
- OpenSeesPy opsional; API harus tetap bisa start tanpa solver dan
  mengembalikan pesan yang jelas.
- Tidak menyalin kode/antarmuka dari software komersial.
- Lisensi baru: FastAPI (MIT), Uvicorn (BSD-3), React (MIT), Three.js (MIT),
  Vite (MIT), TypeScript (Apache-2.0). Semua permissive.
- Tidak ada parameter teknik bawaan yang diklaim benar; nilai demo ditandai
  `PERLU VERIFIKASI`.

## 6. Pendekatan yang dipertimbangkan

| Pendekatan | Isi | Alasan |
|---|---|---|
| Full Fase 5+6 | DB, antrian, auth, editor penuh | Terlalu besar untuk slice pertama; menunda umpan balik visual |
| **Vertical slice** | FastAPI + React/Three.js, model demo, run, viewer | **Dipilih**: jalur nyata, cepat terlihat, fondasi benar |
| Static Three.js | HTML + JSON, tanpa backend | Ditolak: bukan arsitektur roadmap, sulit dikembangkan |

## 7. Arsitektur

```text
web/ (Vite + React + TypeScript)
  ├── ControlPanel   form parameter model
  ├── FrameViewer    Three.js: batang, grid, deformasi
  └── ResultsPanel   ringkasan + disclaimer
        │  HTTP JSON
        ▼
src/structcollapse/api/
  ├── schemas.py     Pydantic request/response
  ├── service.py     generate_frame3d + Frame3DSolver + serialisasi
  ├── app.py         endpoint + static serving
  └── __main__.py    uvicorn runner
        │
        ▼
model/generator3d.py → engine/frame3d_solver.py → OpenSeesPy
```

Aturan:

- `api` boleh mengimpor `model`, `engine`, `core`.
- `engine`/`model` tidak boleh mengimpor `api`.
- Frontend tidak tahu OpenSees; hanya bicara JSON.
- Bila `web/dist` ada, FastAPI menyajikan UI. Bila tidak, API tetap jalan.

## 8. API

### `GET /api/health`

```json
{"status": "ok", "solver_available": true, "version": "0.1.0"}
```

### `GET /api/demo`

Mengembalikan `AnalyzeRequest` contoh: 2 bentang X, 1 bentang Z, 2 lantai,
baja E=200 GPa, penampang 0,30×0,50 m, gravitasi 20 kN/node, lateral 15 kN.

### `POST /api/analyze`

Request:

```json
{
  "config": {
    "n_bays_x": 2, "n_bays_z": 1, "n_stories": 2,
    "bay_width_x": 6.0, "bay_width_z": 5.0,
    "story_height": 3.5, "support_type": "fixed"
  },
  "material": {
    "name": "Baja contoh", "elastic_modulus": 200000000000.0,
    "poisson_ratio": 0.3, "density": 7850.0
  },
  "section": {"width": 0.3, "depth": 0.5},
  "loads": {
    "gravity_per_floor_node": 20000.0,
    "lateral_top": 15000.0,
    "lateral_direction": "X"
  }
}
```

Response ringkas:

```json
{
  "model": {"nodes": [...], "elements": [...]},
  "displacements": [{"tag": 1, "ux": 0, "uy": 0, "uz": 0, "rx": 0, "ry": 0, "rz": 0}],
  "reactions": [{"tag": 1, "fx": 0, "fy": 0, "fz": 0, "mx": 0, "my": 0, "mz": 0}],
  "summary": {
    "max_displacement": 0.000114,
    "max_displacement_node": 13,
    "top_ux": 0.000114, "top_uy": -0.000006, "top_uz": -0.000024,
    "total_fx": -15000.0, "total_fy": 240000.0, "total_fz": 0.0,
    "total_mx": 0.0, "total_my": 1693.9, "total_mz": 35480.7,
    "node_count": 18, "element_count": 33,
    "story_count": 2, "height": 7.0
  },
  "notes": ["Hasil total gravitasi + lateral, elastis linier."],
  "elapsed_ms": 12.3,
  "solver": "OpenSeesPy",
  "disclaimer": "..."
}
```

Error:

- `400` untuk model/beban tidak sah (mis. tumpuan singular).
- `422` untuk validasi skema Pydantic.
- `503` bila OpenSees tidak terpasang, dengan pesan instalasi.

## 9. Frontend

- Vite + React + TypeScript.
- Three.js langsung (tanpa react-three-fiber) agar dependensi sedikit dan
  kontrol render jelas.
- `OrbitControls` untuk putar/zoom.
- Batang kolom biru, balok teal; bentuk terdeformasi oranye.
- Faktor skala deformasi otomatis agar terlihat (ditampilkan di UI).
- Layout: sidebar kontrol, viewer besar, panel hasil di bawah.
- State: `loading`, `error`, `request`, `result`.
- Bahasa UI: Indonesia; istilah teknik dijelaskan singkat.
- Disclaimer permanen di footer.

## 10. Penanganan error

| Kondisi | Perilaku |
|---|---|
| OpenSees tidak ada | API 503; UI menampilkan cara install |
| Input tidak valid | UI menampilkan pesan dari API |
| Model singular | API 400 dengan saran tumpuan |
| Request gagal jaringan | UI menampilkan "backend tidak berjalan" |
| Build frontend belum ada | API tetap jalan; UI hanya tersedia setelah `npm run build` |

## 11. Pengujian

Backend:

- `GET /api/health` → 200, `solver_available` boolean.
- `GET /api/demo` → field lengkap dan nilai contoh.
- `POST /api/analyze` model valid → 200, jumlah node/element benar,
  `ΣFX ≈ -lateral`, `ΣFY ≈ gravity × jumlah node lantai`.
- Input tidak valid → 422.
- Tanpa solver → 503 (diuji dengan monkeypatch).

Frontend:

- `npm run build` harus sukses (TypeScript strict).
- Tidak ada tes browser otomatis di slice ini; verifikasi manual lewat
  screenshot/angka.

## 12. Cara menjalankan

```powershell
# sekali saja
pip install -e ".[solver,web,dev]"
cd web
npm install
npm run build
cd ..

# jalankan
structcollapse-api
# buka http://127.0.0.1:8000
```

Mode pengembangan:

```powershell
structcollapse-api --reload
cd web; npm run dev
```

## 13. Risiko

| Risiko | Mitigasi |
|---|---|
| OpenSees tidak terpasang | API 503 + pesan jelas; UI tetap tampil |
| Model besar membuat browser lambat | Batasi input; viewer hanya garis |
| Deformasi sangat kecil | Faktor skala otomatis + label |
| User mengira ini desain final | Disclaimer permanen + label "elastis linier" |
| Dependensi frontend berubah | Versi dipin di `package.json`; build diuji |
| Dua bahasa (ID/EN) | UI Indonesia; kode/API Inggris |

## 14. Keputusan yang diambil

| Hal | Keputusan | Alasan |
|---|---|---|
| Frontend | Vite + React + TypeScript | Ringan, cepat, sesuai roadmap |
| Renderer | Three.js langsung | Sedikit dependensi, kontrol penuh |
| Serving | FastAPI menyajikan `web/dist` | Satu perintah, satu port |
| Model | Generator grid + parameter form | Cukup untuk slice, tidak overbuild |
| Hasil | JSON + viewer + ringkasan | Bisa diperiksa tanpa membaca CSV |
| Database | Ditunda | Belum dibutuhkan untuk satu analisis |
| Auth | Ditunda | Aplikasi lokal |
