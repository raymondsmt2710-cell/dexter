# GUI Vertical Slice (Fase 5–6) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Memberi GUI browser pertama: FastAPI + React/Three.js untuk menjalankan analisis rangka 3D elastis dan melihat deformasi, perpindahan, serta reaksi.

**Architecture:** Backend FastAPI memakai `generate_frame3d` dan `Frame3DSolver` yang sudah tervalidasi, lalu mengembalikan JSON. Frontend Vite + React + TypeScript merender rangka dengan Three.js dan memanggil API. FastAPI menyajikan `web/dist` bila sudah dibangun.

**Tech Stack:** Python 3.12, FastAPI, Uvicorn, Pydantic v2, OpenSeesPy (opsional), React 19, TypeScript, Vite, Three.js.

**Spec:** `docs/superpowers/specs/2026-12-03-gui-vertical-slice-design.md`

## Global Constraints

- Windows 11, PowerShell, Python 3.12, Node.js 26, npm 11.
- OpenSeesPy tetap opsional; API harus start tanpa solver dan mengembalikan 503 yang jelas.
- Jangan mengubah jalur produksi 2D atau modul 3D yang sudah tervalidasi.
- Semua response analisis memuat `DISCLAIMER_ID`.
- Parameter contoh ditandai `PERLU VERIFIKASI` di dokumentasi/UI.
- Lisensi baru harus permissive: FastAPI (MIT), Uvicorn (BSD-3), React (MIT), Three.js (MIT), Vite (MIT), TypeScript (Apache-2.0).
- Tidak ada database, antrian, auth, IFC, atau nonlinear di slice ini.
- Gaya kode: type hints, docstring, `ruff check src tests`, `ruff format --check src tests`, `mypy src` bersih.
- Perintah Python memakai `$env:PYTHONPATH = (Join-Path (Get-Location) "src")` dan `D:\dexter\.venv\Scripts\python.exe`.
- Frontend memakai TypeScript strict; `npm run build` harus sukses.

## Review Focus

1. **OpenSees tidak terpasang** — API harus mengembalikan 503 dengan pesan instalasi, bukan 500.
2. **Input tidak masuk akal** — jumlah bentang/lantai, penampang, dan Poisson harus ditolak 422 sebelum menyentuh solver.
3. **Deformasi sangat kecil** — viewer harus tetap menunjukkan bentuk terdeformasi dengan faktor skala yang jelas.
4. **Angka menyesatkan** — UI harus menampilkan satuan, status "elastis linier", dan disclaimer permanen.
5. **Frontend belum dibangun** — API tetap harus start dan endpoint `/api/*` tetap berfungsi.

---

### Task 1: Skema request/response dan model demo

**Files:**
- Create: `src/structcollapse/api/__init__.py`
- Create: `src/structcollapse/api/schemas.py`
- Test: `tests/test_api_schemas.py`

**Interfaces:**
- Produces: `AnalyzeRequest`, `FrameConfigIn`, `MaterialIn`, `SectionIn`, `LoadsIn`, `AnalysisOut`, `SummaryOut`, `demo_request() -> AnalyzeRequest`.

- [ ] **Step 1: Write the failing test**

```python
import pytest
from pydantic import ValidationError

from structcollapse.api.schemas import AnalyzeRequest, demo_request


def test_demo_request_nilai_contoh() -> None:
    req = demo_request()
    assert req.config.n_bays_x == 2
    assert req.config.n_stories == 2
    assert req.section.width == 0.30
    assert req.loads.lateral_top == 15_000.0


def test_input_tidak_valid_ditolak() -> None:
    req = demo_request().model_dump()
    req["config"]["n_bays_x"] = 0
    with pytest.raises(ValidationError):
        AnalyzeRequest.model_validate(req)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `& "D:\dexter\.venv\Scripts\python.exe" -m pytest tests/test_api_schemas.py -q`
Expected: FAIL `ModuleNotFoundError: structcollapse.api`.

- [ ] **Step 3: Implement schemas**

`src/structcollapse/api/schemas.py` berisi model Pydantic v2:
- `MaterialIn(name, elastic_modulus, poisson_ratio, density)`
- `SectionIn(width, depth)`
- `FrameConfigIn(n_bays_x, n_bays_z, n_stories, bay_width_x, bay_width_z, story_height, support_type)`
- `LoadsIn(gravity_per_floor_node, lateral_top, lateral_direction)`
- `AnalyzeRequest(config, material, section, loads)`
- `NodeOut`, `ElementOut`, `ModelOut`, `DisplacementOut`, `ReactionOut`, `SummaryOut`, `AnalysisOut`, `HealthOut`
- `demo_request()` mengembalikan nilai contoh dari `examples/phase4a_3d_frame.py` (2×1 bentang, 2 lantai, 0,30×0,50 m, 20 kN/node, 15 kN lateral X).

Batasan: `n_bays_x/z` 1..10, `n_stories` 1..10, dimensi > 0, `poisson_ratio` -1..<0,5, `support_type` literal `fixed|pinned`, `lateral_direction` literal `X|Z`.

- [ ] **Step 4: Run test to verify it passes**

Run: `& "D:\dexter\.venv\Scripts\python.exe" -m pytest tests/test_api_schemas.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add src/structcollapse/api/__init__.py src/structcollapse/api/schemas.py tests/test_api_schemas.py
git commit -m "feat(api): skema request/response dan model demo"
```

---

### Task 2: Service analisis 3D

**Files:**
- Create: `src/structcollapse/api/service.py`
- Test: `tests/test_api_service.py`

**Interfaces:**
- Consumes: `AnalyzeRequest`, `AnalysisOut` dari Task 1; `generate_frame3d`, `Frame3DSolver`, `DISCLAIMER_ID`.
- Produces: `analyze_request(request: AnalyzeRequest) -> AnalysisOut`.

- [ ] **Step 1: Write the failing test**

```python
import pytest

from structcollapse import DISCLAIMER_ID
from structcollapse.api.schemas import demo_request
from structcollapse.api.service import analyze_request


def test_analisis_demo_seimbang() -> None:
    out = analyze_request(demo_request())
    assert len(out.model.nodes) == 18
    assert len(out.model.elements) == 33
    assert out.summary.total_fx == pytest.approx(-15_000.0, rel=1e-6)
    assert out.summary.total_fy == pytest.approx(240_000.0, rel=1e-6)
    assert out.summary.max_displacement > 0
    assert out.disclaimer == DISCLAIMER_ID
    assert out.solver == "OpenSeesPy"


def test_lateral_arah_z() -> None:
    req = demo_request()
    req.loads.lateral_direction = "Z"
    out = analyze_request(req)
    assert out.summary.total_fz == pytest.approx(-15_000.0, rel=1e-6)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `& "D:\dexter\.venv\Scripts\python.exe" -m pytest tests/test_api_service.py -q`
Expected: FAIL `ModuleNotFoundError: structcollapse.api.service`.

- [ ] **Step 3: Implement service**

Bangun `ElasticMaterial`, `RectangularSection`, `Frame3DGeneratorConfig`, lalu `generate_frame3d`.
Beban gravitasi: semua node di atas dasar, `(0, -gravity, 0, 0, 0, 0)`.
Beban lateral: node atap pertama, arah X atau Z.
Jalankan `Frame3DSolver(model).run_lateral(gravity, lateral)`.
Hitung ringkasan:
- `max_displacement` = norma translasi terbesar dan node-nya,
- `top_node_tag` = node atap dengan norma perpindahan terbesar,
- total reaksi = penjumlahan semua tumpuan,
- `height`, `story_count`, `node_count`, `element_count`.
Kembalikan `AnalysisOut` dengan `elapsed_ms` dari `perf_counter`, `notes` dari hasil solver + catatan elastis linier, `solver="OpenSeesPy"`, `disclaimer=DISCLAIMER_ID`.

- [ ] **Step 4: Run test to verify it passes**

Run: `& "D:\dexter\.venv\Scripts\python.exe" -m pytest tests/test_api_service.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add src/structcollapse/api/service.py tests/test_api_service.py
git commit -m "feat(api): service analisis 3D"
```

---

### Task 3: FastAPI app, runner, dan dependensi

**Files:**
- Create: `src/structcollapse/api/app.py`
- Create: `src/structcollapse/api/__main__.py`
- Modify: `pyproject.toml`
- Test: `tests/test_api_app.py`

**Interfaces:**
- Consumes: `demo_request`, `analyze_request`, `is_solver_available`.
- Produces: `create_app() -> FastAPI`, `app`, `main(argv: list[str] | None = None) -> int`.

- [ ] **Step 1: Add dependencies and install**

Modify `pyproject.toml`:
- `[project.optional-dependencies] web = ["fastapi>=0.110", "uvicorn[standard]>=0.27"]`
- `dev` tambah `"httpx>=0.27"`.
- `[project.scripts]` tambah `structcollapse-api = "structcollapse.api.__main__:main"`.

Install: `& "D:\dexter\.venv\Scripts\pip.exe" install -e ".[solver,web,dev]"`

- [ ] **Step 2: Write the failing test**

```python
import pytest
from fastapi.testclient import TestClient

from structcollapse.api.app import app
from structcollapse.engine.opensees_bridge import is_solver_available

client = TestClient(app)
requires_solver = pytest.mark.skipif(not is_solver_available(), reason="OpenSeesPy tidak terpasang")


def test_health() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_demo() -> None:
    response = client.get("/api/demo")
    assert response.status_code == 200
    assert response.json()["config"]["n_bays_x"] == 2


@requires_solver
def test_analyze() -> None:
    response = client.post("/api/analyze", json=client.get("/api/demo").json())
    assert response.status_code == 200
    body = response.json()
    assert body["summary"]["total_fx"] == pytest.approx(-15_000.0, rel=1e-6)
    assert body["disclaimer"]


def test_input_tidak_valid_422() -> None:
    payload = client.get("/api/demo").json()
    payload["config"]["n_bays_x"] = 0
    assert client.post("/api/analyze", json=payload).status_code == 422


def test_solver_tidak_ada_503(monkeypatch: pytest.MonkeyPatch) -> None:
    import structcollapse.api.app as api_app
    monkeypatch.setattr(api_app, "is_solver_available", lambda: False)
    response = client.post("/api/analyze", json=client.get("/api/demo").json())
    assert response.status_code == 503
```

- [ ] **Step 3: Run test to verify it fails**

Run: `& "D:\dexter\.venv\Scripts\python.exe" -m pytest tests/test_api_app.py -q`
Expected: FAIL `ModuleNotFoundError: structcollapse.api.app`.

- [ ] **Step 4: Implement app and runner**

`app.py`:
- `create_app()` membuat `FastAPI(title="StructCollapse AI API", version=__version__)`.
- CORS untuk `http://localhost:5173` dan `http://127.0.0.1:5173`.
- `GET /api/health` → `HealthOut`.
- `GET /api/demo` → `demo_request()`.
- `POST /api/analyze` → cek `is_solver_available()`, lalu `analyze_request`.
- Tangkap `Model3DValidationError`, `ValueError`, `Frame3DAnalysisError` → HTTP 400 dengan pesan Indonesia.
- Handler `RequestValidationError` → 422 dengan pesan "Input tidak valid".
- Bila `web/dist` ada, `app.mount("/", StaticFiles(directory=dist, html=True))` setelah route API.
- `app = create_app()`.

`__main__.py`: argparse `--host` (default `127.0.0.1`), `--port` (default `8000`), `--reload`; panggil `uvicorn.run("structcollapse.api.app:app", ...)`.

- [ ] **Step 5: Run tests to verify they pass**

Run: `& "D:\dexter\.venv\Scripts\python.exe" -m pytest tests/test_api_app.py -q`
Expected: PASS (atau skip tes solver bila OpenSees tidak ada).

- [ ] **Step 6: Commit**

```powershell
git add src/structcollapse/api/app.py src/structcollapse/api/__main__.py pyproject.toml tests/test_api_app.py
git commit -m "feat(api): endpoint health/demo/analyze dan runner"
```

---

### Task 4: Scaffold frontend, tipe, dan API client

**Files:**
- Create: `web/package.json`
- Create: `web/tsconfig.json`
- Create: `web/vite.config.ts`
- Create: `web/index.html`
- Create: `web/.gitignore`
- Create: `web/src/main.tsx`
- Create: `web/src/vite-env.d.ts`
- Create: `web/src/types.ts`
- Create: `web/src/api.ts`
- Create: `web/src/App.tsx` (placeholder)
- Create: `web/src/styles.css` (placeholder)

**Interfaces:**
- Produces: `AnalyzeRequest`, `AnalysisOut`, `HealthOut` (TypeScript), `getHealth()`, `getDemo()`, `runAnalysis(req)`.

- [ ] **Step 1: Create package and config**

`package.json` dependencies: `react ^19`, `react-dom ^19`, `three ^0.170`.
Dev: `@types/react ^19`, `@types/react-dom ^19`, `@types/three ^0.170`, `@vitejs/plugin-react ^4.3`, `typescript ^5.6`, `vite ^6`.
Scripts: `dev`, `build` (`tsc --noEmit && vite build`), `preview`.

`vite.config.ts` memakai plugin React, port 5173, proxy `/api` ke `http://127.0.0.1:8000`.

- [ ] **Step 2: Create types and API client**

`types.ts` memakai bentuk JSON dari `AnalysisOut`/`AnalyzeRequest`/`HealthOut`.
`api.ts`:
- `API_BASE = import.meta.env.VITE_API_BASE ?? ""`
- `requestJson<T>(path, init)` membaca `detail` dari error dan melempar `Error`.
- `getHealth`, `getDemo`, `runAnalysis`.

- [ ] **Step 3: Create placeholder App**

Tampilkan judul dan teks "Memuat…" agar build pertama sukses.

- [ ] **Step 4: Install and build**

```powershell
cd web
npm install
npm run build
```

Expected: folder `web/dist` terbentuk, tidak ada error TypeScript.

- [ ] **Step 5: Commit**

```powershell
git add web/package.json web/package-lock.json web/tsconfig.json web/vite.config.ts web/index.html web/.gitignore web/src
git commit -m "feat(web): scaffold Vite React TypeScript dan API client"
```

---

### Task 5: Viewer Three.js dan panel UI

**Files:**
- Create: `web/src/components/FrameViewer.tsx`
- Create: `web/src/components/ControlPanel.tsx`
- Create: `web/src/components/ResultsPanel.tsx`
- Modify: `web/src/App.tsx`
- Modify: `web/src/styles.css`

**Interfaces:**
- Consumes: tipe dan API client Task 4.
- Produces: UI lengkap yang memanggil `runAnalysis`.

- [ ] **Step 1: Implement `FrameViewer`**

Props: `model`, `displacements`, `showDeformed`, `scaleFactor`.
- `useRef` untuk container, `useEffect` membangun scene Three.js.
- `LineSegments` untuk rangka asli (kolom biru, balok teal, opasitas 0,35).
- `LineSegments` oranye untuk bentuk terdeformasi.
- `Points` untuk node.
- `GridHelper`, `AxesHelper`, `OrbitControls`, kamera fit ke bounding box.
- Resize observer + animation loop; dispose semua geometry/material saat cleanup.
- Bila model kosong, tampilkan placeholder.

- [ ] **Step 2: Implement `ControlPanel`**

Form terkontrol untuk:
- jumlah bentang X/Z, lantai, lebar bentang X/Z, tinggi lantai,
- `width`, `depth`,
- `gravity_per_floor_node`, `lateral_top`, arah lateral,
- tipe tumpuan.
Tombol "Jalankan analisis", "Muat contoh", toggle "Tampilkan deformasi".
Label satuan (m, N, Pa) dan catatan `PERLU VERIFIKASI` untuk nilai contoh.

- [ ] **Step 3: Implement `ResultsPanel`**

Kartu ringkasan: perpindahan maksimum (mm), UX/UY/UZ atap (mm), total FX/FY/FZ (kN), waktu analisis (ms), jumlah node/element.
Tabel perpindahan node atap dan reaksi tumpuan.
Daftar catatan dan disclaimer.

- [ ] **Step 4: Implement `App`**

- Saat mount: `getHealth()` dan `getDemo()`, lalu otomatis jalankan analisis demo.
- State `request`, `result`, `health`, `loading`, `error`, `showDeformed`.
- Hitung `scaleFactor` otomatis: `0.08 * diagonal / maxDisplacement`, clamp 1..1e6.
- Layout: header, sidebar, viewer, results, footer disclaimer.
- Tampilkan error API dengan pesan yang bisa dibaca.

- [ ] **Step 5: Build**

```powershell
cd web
npm run build
```

Expected: sukses tanpa error TypeScript.

- [ ] **Step 6: Commit**

```powershell
git add web/src
git commit -m "feat(web): viewer 3D, panel kontrol, dan hasil"
```

---

### Task 6: Integrasi static, dokumentasi, dan verifikasi akhir

**Files:**
- Modify: `src/structcollapse/api/app.py` (bila static belum di Task 3)
- Create: `docs/adr/0013-gui-vertical-slice.md`
- Create: `docs/PHASE5_6_LIMITATIONS.md`
- Modify: `README.md`
- Modify: `docs/ARCHITECTURE.md`
- Modify: `docs/ROADMAP.md`
- Modify: `docs/LICENSES.md`
- Modify: `docs/adr/README.md`

- [ ] **Step 1: Verifikasi static serving**

Pastikan `web/dist` ada, lalu:
```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) "src")
& "D:\dexter\.venv\Scripts\python.exe" -c "from fastapi.testclient import TestClient; from structcollapse.api.app import app; c=TestClient(app); r=c.get('/'); print(r.status_code, r.headers.get('content-type'))"
```
Expected: `200 text/html`.

- [ ] **Step 2: Tulis ADR dan batasan**

ADR-0013 mencatat: vertical slice, FastAPI + React/Three.js, Three.js langsung, static serving, DB/queue/auth ditunda.
`PHASE5_6_LIMITATIONS.md`: elastis linier, model grid, tanpa DB/auth, tanpa nonlinear, bukan bukti keselamatan.

- [ ] **Step 3: Update README/ARCHITECTURE/ROADMAP/LICENSES/ADR index**

README: status Fase 5A/6A, perintah `structcollapse-api`, `npm run build`, tautan batasan.
ARCHITECTURE: tambah lapisan `api/` dan `web/`.
ROADMAP: tandai 5A/6A selesai, 4B/5B/6B berikutnya.
LICENSES: tambah Vite, TypeScript, @types.
ADR index: tambah 0013.

- [ ] **Step 4: Full verification**

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) "src")
& "D:\dexter\.venv\Scripts\python.exe" -m pytest
& "D:\dexter\.venv\Scripts\ruff.exe" check src tests
& "D:\dexter\.venv\Scripts\ruff.exe" format --check src tests
& "D:\dexter\.venv\Scripts\mypy.exe" src
cd web; npm run build; cd ..
```

Expected: semua tes lulus, lint/format/mypy bersih, build sukses.

- [ ] **Step 5: Smoke test API + UI**

Jalankan server di background:
```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) "src")
& "D:\dexter\.venv\Scripts\python.exe" -m structcollapse.api --port 8000
```
Lalu:
```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/health
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/analyze -ContentType "application/json" -Body (Invoke-RestMethod http://127.0.0.1:8000/api/demo | ConvertTo-Json -Depth 10)
```
Expected: health `ok`, analyze mengembalikan ringkasan dengan `total_fx ≈ -15000`.

- [ ] **Step 6: Commit**

```powershell
git add src/structcollapse/api docs README.md web
git commit -m "docs(gui): ADR, batasan, dan verifikasi vertical slice"
```
