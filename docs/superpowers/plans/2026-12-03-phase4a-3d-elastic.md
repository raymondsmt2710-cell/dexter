# Fase 4A — Rangka 3D Elastis Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Membangun dan memvalidasi rangka 3D elastis (6 DOF per node) sebagai modul baru, tanpa mengubah jalur 2D yang sudah lulus Fase 3.

**Architecture:** Modul 3D terpisah: geometri 3D, model, generator, solver OpenSees 3D, solver referensi NumPy independen, lalu benchmark dan laporan validasi 3D. Kode 2D tidak disentuh; 3D dibandingkan dengan analitik, solver referensi, dan ekuivalensi 2D.

**Tech Stack:** Python 3.12, NumPy, OpenSeesPy (opsional, lazy import), pytest, ruff, mypy.

**Spec:** `docs/PHASE4A_DESIGN.md`

## Global Constraints

- Semua satuan SI: meter, newton, pascal, kg, detik.
- Jangan mengubah file produksi 2D: `model/frame2d.py`, `engine/frame2d_solver.py`, `engine/opensees_bridge.py`, `analysis/progressive_collapse.py`.
- Setiap fungsi produksi ditulis setelah tes yang gagal terlihat gagal.
- Tes OpenSees wajib `pytest.mark.skipif(not is_solver_available(), ...)`.
- Jangan mengarang nilai material/standar. Nilai yang belum dipastikan diberi komentar `PERLU VERIFIKASI` dan sumber yang harus dicek.
- Semua laporan wajib memuat `DISCLAIMER_ID` dari `structcollapse`.
- Toleransi elastis analitik/pembanding: `1e-6` relatif. Jangan melonggarkan tanpa investigasi.
- Setelah setiap tes hijau, jalankan seluruh suite. Jangan menumpuk perubahan besar.
- `ruff check src tests`, `ruff format --check src tests`, `mypy src` harus bersih.
- Commit setelah setiap task selesai.
- Windows PowerShell: jalankan Python lewat `& ".venv\Scripts\python.exe"` dari `D:\dexter`.

## Review Focus

1. **Elemen sejajar vektor referensi** (balok arah Z, kolom vertikal): `local_axes` tidak boleh menghasilkan NaN atau sumbu tidak ortogonal. Tes ada di Task 1.
2. **Penampang tidak persegi** (`width != depth`): `inertia_y` dan `inertia_z` tidak boleh tertukar; `torsion_constant` harus simetris terhadap pertukaran width/depth. Tes ada di Task 2.
3. **Tumpuan pinned dengan rotasi bebas**: tuple 6 boolean harus diterima, dan solver harus memberi error jelas bila struktur singular. Tes ada di Task 3 dan Task 5.
4. **Beban dengan momen dan komponen negatif**: tanda reaksi, rotasi, dan torsi harus benar. Tes ada di Task 5 dan Task 6.
5. **Node duplikat/yatim**: model harus menolak dengan pesan jelas, bukan matriks singular di solver. Tes ada di Task 3.

---

### Task 1: Geometri 3D

**Files:**
- Create: `src/structcollapse/core/geometry3d.py`
- Test: `tests/test_geometry3d.py`

**Interfaces:**
- Consumes: tidak ada.
- Produces:
  - `Node3D(tag: int, x: float, y: float, z: float)`
  - `DOF3D` (`UX=0, UY=1, UZ=2, RX=3, RY=4, RZ=5`)
  - `DOF_PER_NODE_3D: int = 6`
  - `element_length_3d(node_i: Node3D, node_j: Node3D) -> float`
  - `unit_vector_3d(node_i: Node3D, node_j: Node3D) -> tuple[float, float, float]`
  - `local_axes(node_i: Node3D, node_j: Node3D, reference_vector: tuple[float, float, float] = (0.0, 0.0, 1.0)) -> tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]`
  - `transformation_matrix_3d(node_i: Node3D, node_j: Node3D, reference_vector: tuple[float, float, float] = (0.0, 0.0, 1.0)) -> tuple[tuple[float, ...], ...]` (12×12)

- [ ] **Step 1: Write the failing tests**

```python
import numpy as np
import pytest

from structcollapse.core.geometry3d import (
    Node3D,
    element_length_3d,
    local_axes,
    transformation_matrix_3d,
    unit_vector_3d,
)


def test_panjang_elemen_3d() -> None:
    a = Node3D(1, 0.0, 0.0, 0.0)
    b = Node3D(2, 3.0, 4.0, 12.0)
    assert element_length_3d(a, b) == pytest.approx(13.0)


def test_sumbu_lokal_balok_x() -> None:
    x, y, z = local_axes(Node3D(1, 0, 0, 0), Node3D(2, 3, 0, 0))
    assert x == pytest.approx((1.0, 0.0, 0.0))
    assert y == pytest.approx((0.0, 1.0, 0.0))
    assert z == pytest.approx((0.0, 0.0, 1.0))


def test_sumbu_lokal_balok_z() -> None:
    x, y, z = local_axes(Node3D(1, 0, 0, 0), Node3D(2, 0, 0, 3))
    assert x == pytest.approx((0.0, 0.0, 1.0))
    assert y == pytest.approx((0.0, 1.0, 0.0))
    assert z == pytest.approx((-1.0, 0.0, 0.0))


def test_sumbu_lokal_kolom_y() -> None:
    x, y, z = local_axes(Node3D(1, 0, 0, 0), Node3D(2, 0, 3, 0))
    assert x == pytest.approx((0.0, 1.0, 0.0))
    assert y == pytest.approx((-1.0, 0.0, 0.0))
    assert z == pytest.approx((0.0, 0.0, 1.0))


def test_matriks_transformasi_ortogonal() -> None:
    a = Node3D(1, 0, 0, 0)
    b = Node3D(2, 2, 3, 6)
    t = np.array(transformation_matrix_3d(a, b))
    assert t.shape == (12, 12)
    assert np.allclose(t @ t.T, np.eye(12), atol=1e-12)


def test_vektor_referensi_sejajar_tidak_menghasilkan_nan() -> None:
    a = Node3D(1, 0, 0, 0)
    b = Node3D(2, 3, 0, 0)
    x, y, z = local_axes(a, b, reference_vector=(1.0, 0.0, 0.0))
    assert np.isfinite([*x, *y, *z]).all()
    assert np.dot(x, y) == pytest.approx(0.0, abs=1e-12)
    assert np.dot(x, z) == pytest.approx(0.0, abs=1e-12)
    assert np.dot(y, z) == pytest.approx(0.0, abs=1e-12)


def test_vektor_referensi_nol_ditolak() -> None:
    with pytest.raises(ValueError, match="referensi"):
        local_axes(Node3D(1, 0, 0, 0), Node3D(2, 3, 0, 0), (0.0, 0.0, 0.0))
```

- [ ] **Step 2: Run test to verify it fails**

Run: `& ".venv\Scripts\python.exe" -m pytest tests/test_geometry3d.py -q`

Expected: FAIL with `ModuleNotFoundError: No module named 'structcollapse.core.geometry3d'`.

- [ ] **Step 3: Implement geometry3d.py**

Implement `Node3D` with `tag > 0` validation and `as_tuple() -> tuple[float, float, float]`.

Implement `local_axes`:

1. `x = unit_vector_3d(node_i, node_j)`.
2. Normalize `reference_vector`; raise `ValueError` containing `"referensi"` if its length is zero.
3. If `abs(dot(x, ref)) > 0.999`, try candidates in order `(-1, 0, 0)`, `(0, 1, 0)`, `(0, 0, 1)` and use the first with `abs(dot(x, candidate)) <= 0.999`.
4. `y = normalize(cross(ref, x))`.
5. `z = cross(x, y)`.

Implement `transformation_matrix_3d` as a 12×12 block-diagonal matrix. Each 3×3 block has rows `x`, `y`, `z`; there are four blocks (translation i, rotation i, translation j, rotation j).

Use only `math` (no NumPy) in this core module.

- [ ] **Step 4: Run test to verify it passes**

Run: `& ".venv\Scripts\python.exe" -m pytest tests/test_geometry3d.py -q`

Expected: PASS.

- [ ] **Step 5: Run full suite and commit**

Run: `& ".venv\Scripts\python.exe" -m pytest -q`

Expected: all existing tests plus new geometry tests pass.

```powershell
git add src/structcollapse/core/geometry3d.py tests/test_geometry3d.py
git commit -m "feat(3d): geometri dan transformasi rangka 3D"
```

---

### Task 2: Properti penampang 3D (Iy, Iz, J)

**Files:**
- Modify: `src/structcollapse/core/material.py`
- Test: `tests/test_material3d.py`

**Interfaces:**
- Consumes: `RectangularSection(width, depth)` yang sudah ada.
- Produces:
  - `RectangularSection.inertia_z -> float` (`width * depth**3 / 12`)
  - `RectangularSection.inertia_y -> float` (`depth * width**3 / 12`)
  - `RectangularSection.inertia -> float` (alias `inertia_z`)
  - `RectangularSection.torsion_constant -> float`

- [ ] **Step 1: Write the failing tests**

```python
import pytest

from structcollapse.core.material import RectangularSection


def test_inersia_dua_sumbu() -> None:
    section = RectangularSection(0.3, 0.5)
    assert section.inertia_z == pytest.approx(0.3 * 0.5**3 / 12.0)
    assert section.inertia_y == pytest.approx(0.5 * 0.3**3 / 12.0)
    assert section.inertia == pytest.approx(section.inertia_z)


def test_torsi_persegi_mendekati_nilai_baku() -> None:
    side = 0.4
    section = RectangularSection(side, side)
    assert section.torsion_constant == pytest.approx(0.1406 * side**4, rel=1e-3)


def test_torsi_simetris_terhadap_pertukaran_sisi() -> None:
    a = RectangularSection(0.3, 0.5)
    b = RectangularSection(0.5, 0.3)
    assert a.torsion_constant == pytest.approx(b.torsion_constant)


def test_torsi_selalu_positif() -> None:
    assert RectangularSection(0.2, 0.8).torsion_constant > 0.0
```

- [ ] **Step 2: Run test to verify it fails**

Run: `& ".venv\Scripts\python.exe" -m pytest tests/test_material3d.py -q`

Expected: FAIL with `AttributeError: 'RectangularSection' object has no attribute 'inertia_z'`.

- [ ] **Step 3: Implement properties**

Add `inertia_z`, `inertia_y`, and change `inertia` to return `inertia_z`. Add `torsion_constant` using the St. Venant rectangle series from `docs/PHASE4A_DESIGN.md` section 5:

- `A = max(width, depth)`, `B = min(width, depth)`.
- Sum odd `n` from 1 to 99: `tanh(n * pi * A / (2B)) / n**5`.
- `J = (A * B**3 / 3) * (1 - 192 * B / (pi**5 * A) * series)`.

Add a comment citing Timoshenko & Goodier, *Theory of Elasticity*, and Roark's *Formulas for Stress and Strain*, with `PERLU VERIFIKASI` for edition/notation.

- [ ] **Step 4: Run tests to verify they pass**

Run: `& ".venv\Scripts\python.exe" -m pytest tests/test_material3d.py -q`

Expected: PASS.

- [ ] **Step 5: Run full suite and commit**

Run: `& ".venv\Scripts\python.exe" -m pytest -q`

Expected: all tests pass, including 2D material tests.

```powershell
git add src/structcollapse/core/material.py tests/test_material3d.py
git commit -m "feat(3d): properti inersia dan torsi penampang persegi"
```

---

### Task 3: Model data `Frame3DModel`

**Files:**
- Create: `src/structcollapse/model/frame3d.py`
- Test: `tests/test_frame3d.py`

**Interfaces:**
- Consumes: `Node3D`, `FrameElement`, `ElasticMaterial`, `RectangularSection`.
- Produces:
  - `Model3DValidationError(ValueError)`
  - `Frame3DModel(nodes, elements, material, section, supports, name="Bangunan Rangka 3D", story_height=3.5)`
  - Properti: `node_by_tag`, `element_by_tag`, `sections`, `stories`, `base_level`, `base_nodes`, `top_level`
  - Metode: `get_node(tag)`, `get_element(tag)`, `nodes_at_level(y, tol=1e-6)`, `element_length(tag)`, `column_tags()`, `beam_tags()`, `story_height_at(index)`, `summary()`

- [ ] **Step 1: Write the failing tests**

```python
import pytest

from structcollapse.core.geometry import FrameElement
from structcollapse.core.geometry3d import Node3D
from structcollapse.core.material import ElasticMaterial, RectangularSection
from structcollapse.model.frame3d import Frame3DModel, Model3DValidationError


def _model() -> Frame3DModel:
    return Frame3DModel(
        nodes=[Node3D(1, 0, 0, 0), Node3D(2, 0, 3, 0)],
        elements=[FrameElement(1, 1, 2, "column")],
        material=ElasticMaterial("baja", 200e9, 0.3, 7850.0),
        section=RectangularSection(0.3, 0.5),
        supports={1: (True, True, True, True, True, True)},
        name="Uji 3D",
        story_height=3.0,
    )


def test_model_valid_dan_ringkasan() -> None:
    model = _model()
    assert model.get_node(2).y == pytest.approx(3.0)
    assert model.element_length(1) == pytest.approx(3.0)
    assert model.summary()["jumlah_node"] == 2
    assert model.summary()["jumlah_kolom"] == 1


def test_tumpuan_harus_enam_nilai() -> None:
    with pytest.raises(Model3DValidationError, match="6 nilai"):
        Frame3DModel(
            nodes=[Node3D(1, 0, 0, 0), Node3D(2, 0, 3, 0)],
            elements=[FrameElement(1, 1, 2, "column")],
            material=ElasticMaterial("baja", 200e9, 0.3, 7850.0),
            section=RectangularSection(0.3, 0.5),
            supports={1: (True, True, True)},
        )


def test_node_duplikat_ditolak() -> None:
    with pytest.raises(Model3DValidationError, match="koordinat yang sama"):
        Frame3DModel(
            nodes=[Node3D(1, 0, 0, 0), Node3D(2, 0, 0, 0)],
            elements=[FrameElement(1, 1, 2, "column")],
            material=ElasticMaterial("baja", 200e9, 0.3, 7850.0),
            section=RectangularSection(0.3, 0.5),
            supports={1: (True, True, True, True, True, True)},
        )


def test_node_yatim_ditolak() -> None:
    with pytest.raises(Model3DValidationError, match="tidak terhubung"):
        Frame3DModel(
            nodes=[Node3D(1, 0, 0, 0), Node3D(2, 0, 3, 0), Node3D(3, 5, 0, 0)],
            elements=[FrameElement(1, 1, 2, "column")],
            material=ElasticMaterial("baja", 200e9, 0.3, 7850.0),
            section=RectangularSection(0.3, 0.5),
            supports={1: (True, True, True, True, True, True)},
        )


def test_tumpuan_arah_z_wajib_ada() -> None:
    with pytest.raises(Model3DValidationError, match="UZ"):
        Frame3DModel(
            nodes=[Node3D(1, 0, 0, 0), Node3D(2, 0, 3, 0)],
            elements=[FrameElement(1, 1, 2, "column")],
            material=ElasticMaterial("baja", 200e9, 0.3, 7850.0),
            section=RectangularSection(0.3, 0.5),
            supports={1: (True, True, False, True, True, True)},
        )
```

- [ ] **Step 2: Run test to verify it fails**

Run: `& ".venv\Scripts\python.exe" -m pytest tests/test_frame3d.py -q`

Expected: FAIL with `ModuleNotFoundError: No module named 'structcollapse.model.frame3d'`.

- [ ] **Step 3: Implement `Frame3DModel`**

Follow the validation rules in `docs/PHASE4A_DESIGN.md` section 7.1. Use tuple freezing in `__post_init__` like `Frame2DModel`. Error messages must contain the substrings asserted by the tests. `summary()` returns keys: `name`, `jumlah_node`, `jumlah_elemen`, `jumlah_kolom`, `jumlah_balok`, `jumlah_lantai`, `tinggi_total_m`, `jumlah_tumpuan`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `& ".venv\Scripts\python.exe" -m pytest tests/test_frame3d.py -q`

Expected: PASS.

- [ ] **Step 5: Run full suite and commit**

Run: `& ".venv\Scripts\python.exe" -m pytest -q`

Expected: all tests pass.

```powershell
git add src/structcollapse/model/frame3d.py tests/test_frame3d.py
git commit -m "feat(3d): model data rangka 3D dan validasinya"
```

---

### Task 4: Generator grid 3D

**Files:**
- Create: `src/structcollapse/model/generator3d.py`
- Test: `tests/test_generator3d.py`

**Interfaces:**
- Consumes: `Frame3DModel`, `Node3D`, `FrameElement`, `ElasticMaterial`, `RectangularSection`.
- Produces:
  - `Frame3DGeneratorConfig(n_bays_x, n_bays_z, n_stories, bay_width_x, bay_width_z, story_height, support_type="fixed", name="Bangunan Rangka 3D")`
  - `generate_frame3d(config, material, section) -> Frame3DModel`
  - `column_tags_per_story(model) -> dict[int, list[int]]`

- [ ] **Step 1: Write the failing tests**

```python
import pytest

from structcollapse.core.material import ElasticMaterial, RectangularSection
from structcollapse.model.generator3d import (
    Frame3DGeneratorConfig,
    column_tags_per_story,
    generate_frame3d,
)


def _config(**kwargs: object) -> Frame3DGeneratorConfig:
    values = {
        "n_bays_x": 1,
        "n_bays_z": 1,
        "n_stories": 1,
        "bay_width_x": 6.0,
        "bay_width_z": 5.0,
        "story_height": 3.5,
    }
    values.update(kwargs)
    return Frame3DGeneratorConfig(**values)  # type: ignore[arg-type]


def test_jumlah_node_dan_elemen() -> None:
    model = generate_frame3d(
        _config(), ElasticMaterial("baja", 200e9, 0.3, 7850.0), RectangularSection(0.3, 0.5)
    )
    assert len(model.nodes) == 8
    assert len(model.elements) == 12
    assert len(model.column_tags()) == 4
    assert len(model.beam_tags()) == 8


def test_tumpuan_fixed_dan_pinned() -> None:
    material = ElasticMaterial("baja", 200e9, 0.3, 7850.0)
    section = RectangularSection(0.3, 0.5)
    fixed = generate_frame3d(_config(support_type="fixed"), material, section)
    pinned = generate_frame3d(_config(support_type="pinned"), material, section)
    assert fixed.supports[1] == (True, True, True, True, True, True)
    assert pinned.supports[1] == (True, True, True, False, False, False)


def test_penomoran_deterministik() -> None:
    material = ElasticMaterial("baja", 200e9, 0.3, 7850.0)
    section = RectangularSection(0.3, 0.5)
    a = generate_frame3d(_config(n_bays_x=2, n_bays_z=1, n_stories=2), material, section)
    b = generate_frame3d(_config(n_bays_x=2, n_bays_z=1, n_stories=2), material, section)
    assert [n.tag for n in a.nodes] == [n.tag for n in b.nodes]
    assert [e.tag for e in a.elements] == [e.tag for e in b.elements]


def test_kolom_per_lantai() -> None:
    model = generate_frame3d(
        _config(), ElasticMaterial("baja", 200e9, 0.3, 7850.0), RectangularSection(0.3, 0.5)
    )
    assert column_tags_per_story(model) == {0: [1, 2, 3, 4]}


@pytest.mark.parametrize(
    "kwargs",
    [
        {"n_bays_x": 0},
        {"n_bays_z": 0},
        {"n_stories": 0},
        {"n_stories": 11},
        {"bay_width_x": 0.0},
        {"bay_width_z": -1.0},
        {"story_height": 0.0},
        {"support_type": "spring"},
    ],
)
def test_konfigurasi_tidak_valid(kwargs: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        _config(**kwargs)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `& ".venv\Scripts\python.exe" -m pytest tests/test_generator3d.py -q`

Expected: FAIL with `ModuleNotFoundError: No module named 'structcollapse.model.generator3d'`.

- [ ] **Step 3: Implement generator**

Use the deterministic tag scheme in `docs/PHASE4A_DESIGN.md` section 7.2:

- Node tag: `j * nx * nz + k * nx + i + 1`, with `nx = n_bays_x + 1`, `nz = n_bays_z + 1`.
- Columns first, then X beams, then Z beams, using sequential counters in deterministic loop order.
- Supports at base nodes only: fixed = six `True`; pinned = `(True, True, True, False, False, False)`.
- Include beams at the base level (grade beams), consistent with the 2D generator.

`column_tags_per_story` groups column tags by `round((y_low - base_level) / story_height)`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `& ".venv\Scripts\python.exe" -m pytest tests/test_generator3d.py -q`

Expected: PASS.

- [ ] **Step 5: Run full suite and commit**

Run: `& ".venv\Scripts\python.exe" -m pytest -q`

Expected: all tests pass.

```powershell
git add src/structcollapse/model/generator3d.py tests/test_generator3d.py
git commit -m "feat(3d): generator grid rangka 3D"
```

---

### Task 5: Hasil 3D dan solver referensi independen

**Files:**
- Create: `src/structcollapse/engine/results3d.py`
- Create: `src/structcollapse/validation/reference3d.py`
- Test: `tests/test_reference3d.py`

**Interfaces:**
- Consumes: `Frame3DModel`, `Node3D`, `FrameElement`, `local_axes`, `element_length_3d`, `DOF_PER_NODE_3D`.
- Produces:
  - `Frame3DResult(status="ok", displacements_by_node, reactions_by_node, element_end_forces, notes)`
  - `ReferenceSolution3D(displacements, reactions, element_forces)`
  - `ReferenceSolver3DError(ValueError)`
  - `solve_linear_frame_3d(model: Frame3DModel, loads: dict[int, tuple[float, float, float, float, float, float]]) -> ReferenceSolution3D`

- [ ] **Step 1: Write the failing tests**

```python
import math

import pytest

from structcollapse.core.geometry import FrameElement
from structcollapse.core.geometry3d import Node3D
from structcollapse.core.material import ElasticMaterial, RectangularSection
from structcollapse.model.frame2d import Frame2DModel
from structcollapse.model.frame3d import Frame3DModel
from structcollapse.model.generator import FrameGeneratorConfig, generate_frame2d
from structcollapse.validation.reference import solve_linear_frame
from structcollapse.validation.reference3d import (
    ReferenceSolver3DError,
    solve_linear_frame_3d,
)

E = 200.0e9
NU = 0.3
B = 0.3
H = 0.5
L = 3.0
P = 10.0e3
T = 1.0e3
SECTION = RectangularSection(B, H)
MATERIAL = ElasticMaterial("baja uji", E, NU, 7850.0)


def _cantilever() -> Frame3DModel:
    return Frame3DModel(
        nodes=[Node3D(1, 0, 0, 0), Node3D(2, L, 0, 0)],
        elements=[FrameElement(1, 1, 2, "beam")],
        material=MATERIAL,
        section=SECTION,
        supports={1: (True, True, True, True, True, True)},
    )


def test_aksial() -> None:
    result = solve_linear_frame_3d(_cantilever(), {2: (P, 0, 0, 0, 0, 0)})
    assert result.displacements[2][0] == pytest.approx(P * L / (E * SECTION.area))
    assert result.reactions[1][0] == pytest.approx(-P)
    assert result.element_forces[1][0] == pytest.approx(-P)


def test_lentur_bidang_xy() -> None:
    result = solve_linear_frame_3d(_cantilever(), {2: (0, P, 0, 0, 0, 0)})
    assert result.displacements[2][1] == pytest.approx(P * L**3 / (3 * E * SECTION.inertia_z))
    assert result.displacements[2][5] == pytest.approx(P * L**2 / (2 * E * SECTION.inertia_z))
    assert result.reactions[1][1] == pytest.approx(-P)
    assert result.reactions[1][5] == pytest.approx(-P * L)


def test_lentur_bidang_xz() -> None:
    result = solve_linear_frame_3d(_cantilever(), {2: (0, 0, P, 0, 0, 0)})
    assert result.displacements[2][2] == pytest.approx(P * L**3 / (3 * E * SECTION.inertia_y))
    assert result.displacements[2][4] == pytest.approx(-P * L**2 / (2 * E * SECTION.inertia_y))
    assert result.reactions[1][2] == pytest.approx(-P)
    assert result.reactions[1][4] == pytest.approx(P * L)


def test_torsi() -> None:
    result = solve_linear_frame_3d(_cantilever(), {2: (0, 0, 0, T, 0, 0)})
    g = E / (2 * (1 + NU))
    assert result.displacements[2][3] == pytest.approx(T * L / (g * SECTION.torsion_constant))
    assert result.reactions[1][3] == pytest.approx(-T)


def test_beban_node_tidak_ada_ditolak() -> None:
    with pytest.raises(ValueError, match="tidak ada"):
        solve_linear_frame_3d(_cantilever(), {99: (P, 0, 0, 0, 0, 0)})


def test_beban_harus_enam_komponen() -> None:
    with pytest.raises(ValueError, match="6 nilai"):
        solve_linear_frame_3d(_cantilever(), {2: (P, 0, 0)})


def test_struktur_singular_ditolak() -> None:
    model = Frame3DModel(
        nodes=[Node3D(1, 0, 0, 0), Node3D(2, L, 0, 0)],
        elements=[FrameElement(1, 1, 2, "beam")],
        material=MATERIAL,
        section=SECTION,
        supports={1: (True, True, True, False, False, False)},
    )
    with pytest.raises(ReferenceSolver3DError, match="singular"):
        solve_linear_frame_3d(model, {2: (P, 0, 0, 0, 0, 0)})


def test_ekuivalensi_2d() -> None:
    config = FrameGeneratorConfig(
        n_bays=2, n_stories=2, bay_width=6.0, story_height=3.5, support_type="fixed"
    )
    model2d = generate_frame2d(config, MATERIAL, SECTION)
    loads2d = {tag: (10.0e3, 0.0, 0.0) for tag in model2d.nodes_at_level(model2d.top_level)}

    reference2d = solve_linear_frame(model2d, loads2d)

    nodes3d = [Node3D(n.tag, n.x, n.y, 0.0) for n in model2d.nodes]
    supports3d = {}
    for node in model2d.nodes:
        base = model2d.supports.get(node.tag, (False, False, False))
        supports3d[node.tag] = (base[0], base[1], True, True, True, base[2])
    model3d = Frame3DModel(
        nodes=nodes3d,
        elements=model2d.elements,
        material=MATERIAL,
        section=SECTION,
        supports=supports3d,
    )
    loads3d = {tag: (fx, fy, 0.0, 0.0, 0.0, mz) for tag, (fx, fy, mz) in loads2d.items()}
    reference3d = solve_linear_frame_3d(model3d, loads3d)

    for tag in model2d.node_by_tag:
        assert reference3d.displacements[tag][0] == pytest.approx(
            reference2d.displacements[tag][0], rel=1e-9, abs=1e-12
        )
        assert reference3d.displacements[tag][1] == pytest.approx(
            reference2d.displacements[tag][1], rel=1e-9, abs=1e-12
        )
        assert reference3d.displacements[tag][5] == pytest.approx(
            reference2d.displacements[tag][2], rel=1e-9, abs=1e-12
        )
```

- [ ] **Step 2: Run test to verify it fails**

Run: `& ".venv\Scripts\python.exe" -m pytest tests/test_reference3d.py -q`

Expected: FAIL with `ModuleNotFoundError: No module named 'structcollapse.engine.results3d'` or `structcollapse.validation.reference3d`.

- [ ] **Step 3: Implement `Frame3DResult`**

`Frame3DResult` stores:

- `displacements_by_node: dict[int, tuple[float, float, float, float, float, float]]`
- `reactions_by_node: dict[int, tuple[float, float, float, float, float, float]]`
- `element_end_forces: dict[int, tuple[float, ...]]` (12 values, forces on element at its ends in local coordinates)
- `notes: list[str]`
- accessors `ux`, `uy`, `uz`, `rx`, `ry`, `rz`

- [ ] **Step 4: Implement `solve_linear_frame_3d`**

Use the direct stiffness method:

1. Build global `K` of size `6 * n_nodes`.
2. For each element: `L`, `T = transformation_matrix_3d`, local 12×12 stiffness, `K_global = T.T @ k_local @ T`.
3. Assemble into global DOFs.
4. Build force vector from 6-component nodal loads.
5. Apply supports; solve free DOFs with `np.linalg.solve`.
6. Reactions `R = K @ d - F`.
7. Element end forces `f_local = k_local @ (T @ d_element)`.

Local stiffness uses `EA/L`, `GJ/L`, `EIy`, `EIz` with the DOF order and signs in `docs/PHASE4A_DESIGN.md` section 6. If the matrix is singular, raise `ReferenceSolver3DError` with `"singular"` in the message.

`element_forces` returns the raw 12 local end forces. The axial tension helper, if needed, is `-f[0]`.

- [ ] **Step 5: Run tests to verify they pass**

Run: `& ".venv\Scripts\python.exe" -m pytest tests/test_reference3d.py -q`

Expected: PASS.

- [ ] **Step 6: Run full suite and commit**

Run: `& ".venv\Scripts\python.exe" -m pytest -q`

Expected: all tests pass.

```powershell
git add src/structcollapse/engine/results3d.py src/structcollapse/validation/reference3d.py tests/test_reference3d.py
git commit -m "feat(3d): solver referensi direct stiffness 3D"
```

---

### Task 6: Bridge OpenSees 3D dan `Frame3DSolver`

**Files:**
- Create: `src/structcollapse/engine/opensees_bridge3d.py`
- Create: `src/structcollapse/engine/frame3d_solver.py`
- Test: `tests/test_opensees3d.py`

**Interfaces:**
- Consumes: `Frame3DModel`, `local_axes`, `Frame3DResult`, `import_ops`, `is_solver_available`.
- Produces:
  - `build_elastic_model_3d(ops: Any, model: Frame3DModel) -> None`
  - `Frame3DAnalysisError(RuntimeError)`
  - `Frame3DSolver(model: Frame3DModel, ops_module: Any | None = None)`
  - `Frame3DSolver.run_gravity(loads) -> Frame3DResult`
  - `Frame3DSolver.run_lateral(gravity_loads, lateral_loads) -> Frame3DResult`

- [ ] **Step 1: Write the failing tests**

```python
import pytest

from structcollapse.core.geometry import FrameElement
from structcollapse.core.geometry3d import Node3D
from structcollapse.core.material import ElasticMaterial, RectangularSection
from structcollapse.engine.frame3d_solver import Frame3DSolver
from structcollapse.engine.opensees_bridge import is_solver_available
from structcollapse.model.frame3d import Frame3DModel
from structcollapse.model.generator3d import Frame3DGeneratorConfig, generate_frame3d
from structcollapse.validation.reference3d import solve_linear_frame_3d

pytestmark = pytest.mark.skipif(not is_solver_available(), reason="OpenSeesPy tidak terpasang")

E = 200.0e9
NU = 0.3
B = 0.3
H = 0.5
L = 3.0
P = 10.0e3
T = 1.0e3
SECTION = RectangularSection(B, H)
MATERIAL = ElasticMaterial("baja uji", E, NU, 7850.0)


def _cantilever() -> Frame3DModel:
    return Frame3DModel(
        nodes=[Node3D(1, 0, 0, 0), Node3D(2, L, 0, 0)],
        elements=[FrameElement(1, 1, 2, "beam")],
        material=MATERIAL,
        section=SECTION,
        supports={1: (True, True, True, True, True, True)},
    )


def test_kantilever_lentur_xy() -> None:
    result = Frame3DSolver(_cantilever()).run_gravity({2: (0, P, 0, 0, 0, 0)})
    assert result.uy(2) == pytest.approx(P * L**3 / (3 * E * SECTION.inertia_z), rel=1e-6)
    assert result.rz(2) == pytest.approx(P * L**2 / (2 * E * SECTION.inertia_z), rel=1e-6)
    assert result.reactions_by_node[1][1] == pytest.approx(-P, rel=1e-6)
    assert result.reactions_by_node[1][5] == pytest.approx(-P * L, rel=1e-6)


def test_kantilever_lentur_xz() -> None:
    result = Frame3DSolver(_cantilever()).run_gravity({2: (0, 0, P, 0, 0, 0)})
    assert result.uz(2) == pytest.approx(P * L**3 / (3 * E * SECTION.inertia_y), rel=1e-6)
    assert result.ry(2) == pytest.approx(-P * L**2 / (2 * E * SECTION.inertia_y), rel=1e-6)


def test_kantilever_torsi() -> None:
    result = Frame3DSolver(_cantilever()).run_gravity({2: (0, 0, 0, T, 0, 0)})
    g = E / (2 * (1 + NU))
    assert result.rx(2) == pytest.approx(T * L / (g * SECTION.torsion_constant), rel=1e-6)


def test_run_lateral_menjumlahkan_gravitasi_dan_lateral() -> None:
    gravity = {2: (0.0, -P, 0.0, 0.0, 0.0, 0.0)}
    lateral = {2: (P, 0.0, 0.0, 0.0, 0.0, 0.0)}
    expected = Frame3DSolver(_cantilever()).run_gravity({2: (P, -P, 0.0, 0.0, 0.0, 0.0)})
    result = Frame3DSolver(_cantilever()).run_lateral(gravity, lateral)
    assert result.ux(2) == pytest.approx(expected.ux(2), rel=1e-6)
    assert result.uy(2) == pytest.approx(expected.uy(2), rel=1e-6)


def test_portal_3d_vs_referensi() -> None:
    model = generate_frame3d(
        Frame3DGeneratorConfig(
            n_bays_x=1,
            n_bays_z=1,
            n_stories=1,
            bay_width_x=6.0,
            bay_width_z=5.0,
            story_height=3.5,
        ),
        MATERIAL,
        SECTION,
    )
    loads = {
        5: (20.0e3, -30.0e3, 0.0, 0.0, 0.0, 0.0),
        6: (0.0, -30.0e3, 0.0, 0.0, 0.0, 0.0),
        7: (0.0, -30.0e3, 0.0, 0.0, 0.0, 0.0),
        8: (0.0, -30.0e3, 0.0, 0.0, 0.0, 0.0),
    }
    expected = solve_linear_frame_3d(model, loads)
    result = Frame3DSolver(model).run_gravity(loads)
    for tag in model.node_by_tag:
        for dof in range(6):
            assert result.displacements_by_node[tag][dof] == pytest.approx(
                expected.displacements[tag][dof], rel=1e-6, abs=1e-12
            )
```

- [ ] **Step 2: Run test to verify it fails**

Run: `& ".venv\Scripts\python.exe" -m pytest tests/test_opensees3d.py -q`

Expected: FAIL with `ModuleNotFoundError: No module named 'structcollapse.engine.opensees_bridge3d'` (or skip if OpenSees absent).

- [ ] **Step 3: Implement bridge**

`build_elastic_model_3d`:

```python
ops.wipe()
ops.model("basic", "-ndm", 3, "-ndf", 6)
for node in model.nodes:
    ops.node(node.tag, node.x, node.y, node.z)
for tag, restraints in model.supports.items():
    ops.fix(tag, *[1 if r else 0 for r in restraints])
for element in model.elements:
    x_axis, y_axis, z_axis = local_axes(model.get_node(element.node_i), model.get_node(element.node_j))
    ops.geomTransf("Linear", element.tag, *z_axis)
    ops.element(
        "elasticBeamColumn",
        element.tag,
        element.node_i,
        element.node_j,
        model.section.area,
        model.material.elastic_modulus,
        model.material.elastic_modulus / (2.0 * (1.0 + model.material.poisson_ratio)),
        model.section.torsion_constant,
        model.section.inertia_y,
        model.section.inertia_z,
        element.tag,
    )
```

The probe already confirmed this signature and `vecxz = z_local` orientation. Add a comment documenting the probe result and the OpenSees 3D `elasticBeamColumn` signature.

- [ ] **Step 4: Implement `Frame3DSolver`**

`run_gravity`:

1. `build_elastic_model_3d`.
2. Apply one `Constant` time series and `Plain` load pattern with 6 components per node.
3. Configure `BandGeneral`, `RCM`, `Plain`, `NormDispIncr(1e-12, 10, 0)`, `Linear`, `LoadControl(1.0)`, `Static`.
4. `analyze(1)`; raise `Frame3DAnalysisError` if code != 0.
5. Collect `nodeDisp`, `nodeReaction`, `eleResponse(tag, "localForce")`.

`run_lateral` applies gravity, analyzes, then applies a second `Constant` pattern with lateral loads and analyzes again. Return total displacement/reaction, with a note that results are total gravity + lateral.

- [ ] **Step 5: Run tests to verify they pass**

Run: `& ".venv\Scripts\python.exe" -m pytest tests/test_opensees3d.py -q`

Expected: PASS.

- [ ] **Step 6: Run full suite and commit**

Run: `& ".venv\Scripts\python.exe" -m pytest -q`

Expected: all tests pass.

```powershell
git add src/structcollapse/engine/opensees_bridge3d.py src/structcollapse/engine/frame3d_solver.py tests/test_opensees3d.py
git commit -m "feat(3d): bridge OpenSees dan solver elastis 3D"
```

---

### Task 7: Benchmark, runner, dan laporan validasi 3D

**Files:**
- Create: `src/structcollapse/validation/benchmarks3d.py`
- Create: `src/structcollapse/validation/runner3d.py`
- Create: `src/structcollapse/validation/report3d.py`
- Test: `tests/test_validation3d.py`

**Interfaces:**
- Consumes: `Frame3DModel`, `Frame3DSolver`, `solve_linear_frame_3d`, `CaseResult`, `CheckResult`, `ValidationReport`.
- Produces:
  - `ElasticCheck3D(label, expected, tolerance, extract, unit="")`
  - `ElasticBenchmark3D(key, name, kind, description, reference, model, loads, checks)`
  - `build_benchmark_cases_3d() -> tuple[ElasticBenchmark3D, ...]`
  - `run_all_3d(cases: Sequence[ElasticBenchmark3D] | None = None) -> ValidationReport`
  - `format_validation_report_3d(report: ValidationReport) -> str`
  - `write_validation_report_3d(path: Path, report: ValidationReport) -> Path`

- [ ] **Step 1: Write the failing tests**

```python
from dataclasses import replace
from pathlib import Path

import pytest

from structcollapse import DISCLAIMER_ID
from structcollapse.engine.opensees_bridge import is_solver_available
from structcollapse.validation.benchmarks3d import build_benchmark_cases_3d
from structcollapse.validation.report3d import (
    format_validation_report_3d,
    write_validation_report_3d,
)
from structcollapse.validation.runner3d import run_all_3d

pytestmark = pytest.mark.skipif(not is_solver_available(), reason="OpenSeesPy tidak terpasang")


def test_kunci_unik_dan_referensi_ada() -> None:
    cases = build_benchmark_cases_3d()
    keys = [case.key for case in cases]
    assert len(keys) == len(set(keys))
    assert all(case.reference.strip() for case in cases)


def test_ada_enam_kasus() -> None:
    assert len(build_benchmark_cases_3d()) >= 6


def test_semua_kasus_lulus() -> None:
    report = run_all_3d()
    failed = [case for case in report.cases if not case.passed]
    assert not failed, "\n".join(
        f"{case.key}: " + "; ".join(
            f"{check.label} selisih {check.relative_error:.2%}"
            for check in case.checks
            if not check.passed
        )
        for case in failed
    )


def test_selisih_elastis_kecil() -> None:
    report = run_all_3d()
    for case in report.cases:
        assert case.max_relative_error < 1.0e-6, case.key


def test_laporan_memuat_disclaimer_dan_batasan() -> None:
    text = format_validation_report_3d(run_all_3d())
    assert "LAPORAN VALIDASI 3D" in text
    assert DISCLAIMER_ID in text
    assert "eksperimen" in text.lower()
    assert "belum" in text.lower()


def test_kegagalan_ditampilkan_jujur() -> None:
    case = build_benchmark_cases_3d()[0]
    bad_check = replace(case.checks[0], expected=case.checks[0].expected * 2.0)
    bad_case = replace(case, checks=(bad_check,))
    report = run_all_3d((bad_case,))
    assert report.failed_count == 1
    assert "GAGAL" in format_validation_report_3d(report)


def test_menulis_file(tmp_path: Path) -> None:
    path = write_validation_report_3d(tmp_path / "VALIDASI_3D.md", run_all_3d())
    assert path.exists()
    assert "LAPORAN VALIDASI 3D" in path.read_text(encoding="utf-8")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `& ".venv\Scripts\python.exe" -m pytest tests/test_validation3d.py -q`

Expected: FAIL with `ModuleNotFoundError: No module named 'structcollapse.validation.benchmarks3d'`.

- [ ] **Step 3: Implement benchmark cases**

Create six cases:

1. `kantilever3d_aksial` — analytical `P L / (E A)`.
2. `kantilever3d_lentur_xy` — analytical `P L^3 / (3 E Iz)`, rotation, reaction.
3. `kantilever3d_lentur_xz` — analytical `P L^3 / (3 E Iy)`, rotation, reaction.
4. `kantilever3d_torsi` — analytical `T L / (G J)`.
5. `portal3d_pembanding` — one-bay one-story 3D frame, expected values from `solve_linear_frame_3d`.
6. `ekuivalensi_2d` — planar 3D frame compared with `solve_linear_frame` 2D.

Each case must have `kind="analitik"` for cases 1–4 and `kind="pembanding"` for cases 5–6, a non-empty `reference`, and `tolerance=1e-6` for all checks.

- [ ] **Step 4: Implement runner and report**

`run_all_3d` mirrors `runner.run_all`: run `Frame3DSolver(case.model).run_gravity(case.loads)`, evaluate each check, catch exceptions into a failed `CaseResult` with `checks=()` and `note`.

`format_validation_report_3d` must include:

- title `# LAPORAN VALIDASI 3D — StructCollapse AI`,
- `DISCLAIMER_ID`,
- summary table with status and max error,
- per-case checks,
- a limitations section stating that experiments and commercial software are **belum** used, 3D is elastic only, no diaphragm, no nonlinear/fiber.

- [ ] **Step 5: Run tests to verify they pass**

Run: `& ".venv\Scripts\python.exe" -m pytest tests/test_validation3d.py -q`

Expected: PASS.

- [ ] **Step 6: Run full suite and commit**

Run: `& ".venv\Scripts\python.exe" -m pytest -q`

Expected: all tests pass.

```powershell
git add src/structcollapse/validation/benchmarks3d.py src/structcollapse/validation/runner3d.py src/structcollapse/validation/report3d.py tests/test_validation3d.py
git commit -m "feat(3d): benchmark dan laporan validasi 3D"
```

---

### Task 8: CLI `--suite 3d`

**Files:**
- Modify: `src/structcollapse/validation/__main__.py`
- Test: `tests/test_validation_cli3d.py`

**Interfaces:**
- Consumes: `run_all`, `run_all_3d`, `write_validation_report`, `write_validation_report_3d`.
- Produces: `main(argv: list[str] | None = None) -> int` with `--suite {2d,3d,all}` (default `2d`) and `--out PATH`.

- [ ] **Step 1: Write the failing test**

```python
from pathlib import Path

import pytest

from structcollapse import DISCLAIMER_ID
from structcollapse.engine.opensees_bridge import is_solver_available
from structcollapse.validation.__main__ import main

pytestmark = pytest.mark.skipif(not is_solver_available(), reason="OpenSeesPy tidak terpasang")


def test_cli_suite_3d(tmp_path: Path) -> None:
    target = tmp_path / "VALIDATION_3D_REPORT.md"
    exit_code = main(["--suite", "3d", "--out", str(target)])
    assert exit_code == 0
    content = target.read_text(encoding="utf-8")
    assert "LAPORAN VALIDASI 3D" in content
    assert DISCLAIMER_ID in content
```

- [ ] **Step 2: Run test to verify it fails**

Run: `& ".venv\Scripts\python.exe" -m pytest tests/test_validation_cli3d.py -q`

Expected: FAIL because `--suite` is not recognized.

- [ ] **Step 3: Implement CLI**

- Default `--suite 2d` keeps existing behavior and existing test passing.
- `--suite 3d` runs `run_all_3d()` and writes `docs/VALIDATION_3D_REPORT.md` unless `--out` is given.
- `--suite all` runs both; writes default paths; exit 0 only if both pass.
- For `all`, reject `--out` with `parser.error("--out hanya berlaku untuk --suite 2d atau 3d")`. Document this in the help text.

Print one summary line per case with `LULUS`/`GAGAL`, and always print `DISCLAIMER_ID`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `& ".venv\Scripts\python.exe" -m pytest tests/test_validation_cli3d.py tests/test_validation_cli.py -q`

Expected: PASS for both 3D and existing 2D CLI tests.

- [ ] **Step 5: Run full suite and commit**

Run: `& ".venv\Scripts\python.exe" -m pytest -q`

Expected: all tests pass.

```powershell
git add src/structcollapse/validation/__main__.py tests/test_validation_cli3d.py
git commit -m "feat(3d): CLI validasi suite 3D"
```

---

### Task 9: Contoh, dokumentasi, ADR, dan laporan

**Files:**
- Create: `examples/phase4a_3d_frame.py`
- Create: `docs/PHASE4A_LIMITATIONS.md`
- Create: `docs/adr/0012-3d-elastic-model.md`
- Modify: `README.md`
- Modify: `docs/ARCHITECTURE.md`
- Modify: `docs/ROADMAP.md`
- Modify: `docs/adr/README.md`
- Generate: `docs/VALIDATION_3D_REPORT.md`

**Interfaces:**
- Consumes: `generate_frame3d`, `Frame3DSolver`, `DISCLAIMER_ID`.
- Produces: runnable example and documentation.

- [ ] **Step 1: Write the example**

`examples/phase4a_3d_frame.py`:

- Build a 2×1 bay, 2-story 3D frame with `generate_frame3d`.
- Use steel `E=200 GPa`, `nu=0.3`, section `0.3 × 0.5 m`, fixed supports. Mark these as example values with `PERLU VERIFIKASI`.
- Apply gravity loads at all floor nodes and a lateral load at the top node.
- Run `Frame3DSolver.run_lateral`.
- Print top displacement, base reactions, and `DISCLAIMER_ID`.
- Exit 0.

- [ ] **Step 2: Run the example**

Run: `& ".venv\Scripts\python.exe" examples/phase4a_3d_frame.py`

Expected: exit 0, prints 3D displacement/reaction numbers and the disclaimer.

- [ ] **Step 3: Write limitations and ADR**

`docs/PHASE4A_LIMITATIONS.md` must state:

- elastic only, no fiber/nonlinear/P-Delta,
- no slab/diaphragm, no distributed loads,
- no experiments or commercial software comparison,
- no 3D column removal/progressive collapse,
- dense reference solver, small models only,
- results do not prove a building is safe.

`docs/adr/0012-3d-elastic-model.md` records the decision: separate 3D module, alternatives (refactor 2D, OpenSees-only), consequences (duplication accepted, 2D untouched).

- [ ] **Step 4: Update README, ARCHITECTURE, ROADMAP, ADR index**

- README: mark Fase 4A in progress/complete, add `python -m structcollapse.validation --suite 3d`, link limitations and report.
- ARCHITECTURE: add 3D modules and dependency rule (`3D` may import `core`/`model`/`engine`; 2D does not import 3D).
- ROADMAP: update Fase 4 line to mention 4A elastic 3D validated, 4B fiber next.
- `docs/adr/README.md`: add ADR-0012.

- [ ] **Step 5: Generate 3D validation report**

Run: `& ".venv\Scripts\python.exe" -m structcollapse.validation --suite 3d --out docs/VALIDATION_3D_REPORT.md`

Expected: exit 0, report exists and says `LAPORAN VALIDASI 3D`.

- [ ] **Step 6: Run full verification and commit**

Run:

```powershell
& ".venv\Scripts\python.exe" -m pytest -q
& ".venv\Scripts\ruff.exe" check src tests
& ".venv\Scripts\ruff.exe" format --check src tests
& ".venv\Scripts\mypy.exe" src
```

Expected: all tests pass, ruff clean, format clean, mypy clean.

```powershell
git add examples/phase4a_3d_frame.py docs/PHASE4A_LIMITATIONS.md docs/adr/0012-3d-elastic-model.md docs/VALIDATION_3D_REPORT.md README.md docs/ARCHITECTURE.md docs/ROADMAP.md docs/adr/README.md
git commit -m "docs(3d): contoh, batasan, ADR, dan laporan validasi 3D"
```

---

### Task 10: Verifikasi akhir dan bukti tidak ada regresi 2D

**Files:**
- No new files.
- Verify: `git diff --stat`, full test suite, lint, type-check, both validation suites.

**Interfaces:**
- Consumes: all previous tasks.
- Produces: final evidence.

- [ ] **Step 1: Verify 2D production files unchanged**

Run:

```powershell
git diff --stat -- src/structcollapse/model/frame2d.py src/structcollapse/engine/frame2d_solver.py src/structcollapse/engine/opensees_bridge.py src/structcollapse/analysis/progressive_collapse.py
```

Expected: empty output. If not empty, revert unintended 2D changes.

- [ ] **Step 2: Run both validation suites**

Run:

```powershell
& ".venv\Scripts\python.exe" -m structcollapse.validation --suite 2d --out docs/VALIDATION_REPORT.md
& ".venv\Scripts\python.exe" -m structcollapse.validation --suite 3d --out docs/VALIDATION_3D_REPORT.md
```

Expected: both exit 0; both reports show all cases `LULUS`.

- [ ] **Step 3: Run full quality gate**

Run:

```powershell
& ".venv\Scripts\python.exe" -m pytest -q
& ".venv\Scripts\ruff.exe" check src tests
& ".venv\Scripts\ruff.exe" format --check src tests
& ".venv\Scripts\mypy.exe" src
```

Expected: all green. Record the test count in the phase report.

- [ ] **Step 4: Commit final report changes if any**

```powershell
git add docs/VALIDATION_REPORT.md docs/VALIDATION_3D_REPORT.md
git commit -m "test(3d): verifikasi akhir Fase 4A"
```

If the reports are unchanged, skip the commit.

---

## Self-Review

**1. Spec coverage**

| Spec section | Task |
|--------------|------|
| 4. Konvensi geometri/tanda | Task 1, Task 5, Task 6 |
| 5. Penampang dan torsi | Task 2 |
| 6. Kekakuan elemen 3D | Task 5, Task 6 |
| 7.1 `Frame3DModel` | Task 3 |
| 7.2 Generator 3D | Task 4 |
| 8. Solver OpenSees 3D | Task 6 |
| 9. Solver referensi 3D | Task 5 |
| 10. Validasi 3D | Task 7, Task 8 |
| 11. File baru/diubah | Tasks 1–9 |
| 12. Rencana TDD | Semua task |
| 13. Definition of Done | Task 10 |
| 14. Risiko | Review Focus, limitations doc |
| 15. Default | Global Constraints, Task 9 |

**2. Step scan**

Each task has a failing test, a run command with expected failure, a minimal implementation instruction with exact signatures, a passing test command, and a commit. No step says "handle edge cases" without naming the case.

**3. Type consistency**

- `Frame3DModel` uses `Node3D` and `FrameElement`.
- `Frame3DResult` uses 6-tuples for displacements/reactions and 12-tuples for local end forces.
- `solve_linear_frame_3d` returns `ReferenceSolution3D` with the same 6-tuple/12-tuple conventions.
- `Frame3DSolver` returns `Frame3DResult`.
- `benchmarks3d` extracts from `Frame3DResult`.
- `runner3d` returns the existing `ValidationReport` type from `runner.py`.
- `report3d` accepts `ValidationReport`.

**4. Review Focus**

Each Review Focus item has a test:

1. Degenerate reference vector: Task 1 `test_vektor_referensi_sejajar_tidak_menghasilkan_nan`.
2. Non-square section: Task 2 `test_inersia_dua_sumbu` and `test_torsi_simetris_terhadap_pertukaran_sisi`.
3. Pinned support / singular: Task 3 `test_tumpuan_harus_enam_nilai`, Task 5 `test_struktur_singular_ditolak`.
4. Moments/negative loads: Task 5 bending/torsion tests, Task 6 OpenSees bending/torsion tests.
5. Duplicate/orphan nodes: Task 3 `test_node_duplikat_ditolak`, `test_node_yatim_ditolak`.

**5. Proportion**

The plan is longer than the spec because it is a multi-file engineering implementation with exact test contracts. Code blocks are limited to test assertions, signatures, and the OpenSees bridge snippet; full implementations are left to the executor.
