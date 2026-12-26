# Fase 1 Fondasi Dexter — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Membuat fondasi aplikasi Dexter — beranda, panduan struktur 6 komponen, data proyek, estimasi, standar SNI, dan konsultasi — dengan validasi input, penyimpanan SQLite, penanganan error, dan tampilan responsif.

**Architecture:** Domain murni baru (`guide/`, `standards/`, `assessment/`, `estimate/`) tanpa dependensi solver atau database, lalu lapisan `storage/` (SQLite + SQLAlchemy) dan rute API baru di `api/`. Frontend React menambah routing (`react-router-dom`) dan halaman baru di `web/src/pages/`. Halaman analisis 3D lama dipindah ke rute `/analisis`.

**Tech Stack:** Python 3.12, FastAPI, Uvicorn, Pydantic v2, SQLAlchemy 2 + SQLite, Alembic, React 19, TypeScript, Vite, react-router-dom, vitest.

**Spec:** `RENCANA.md` (Bagian 2, 3, 4, 6 — keputusan #1–#7 sudah disetujui pemilik proyek)

## Global Constraints

- Semua keputusan #1–#7 di `RENCANA.md` §6 sudah disetujui: (1) satu aplikasi dua modul — Dexter jadi wajah produk, analisis 3D jadi modul "Analisis Lanjutan"; (2) estimasi berbasis koefisien per luas yang bisa diubah; (3) PDF ReportLab (dipakai Fase 2, bukan Fase 1); (4) akun email+kata sandi (Fase 2); (5) data gempa dari CSV resmi (Fase 3); (6) Indonesia dulu; (7) perbaiki temuan ruff `RUF022` di `examples/phase1_example.py`.
- **Tidak ada angka SNI yang ditulis tanpa sumber.** Semua `StandardRef` memakai `status_verifikasi`; edisi SNI 1727/1726/2847/1729 tetap `perlu dikonfirmasi` sampai diverifikasi daring. Jangan mengarang pasal, tabel, atau koefisien.
- Setiap perhitungan menampilkan **rumus, asumsi, dan satuan**.
- Semua hasil berlabel **"perkiraan awal"**; `DISCLAIMER_ID` wajib ada di response API dan UI.
- Tidak ada kunci API/kata sandi di kode — hanya `.env`.
- Jangan menghapus fitur yang ada; jangan menambah dependensi besar tanpa pertanyaan (daftar dependensi Fase 1 sudah disetujui di `RENCANA.md` §4.2).
- Gaya kode: type hints, docstring, `ruff check src tests`, `ruff format --check src tests`, `mypy src` bersih.
- Perintah Python memakai `D:\dexter\.venv\Scripts\python.exe` dan `$env:PYTHONPATH = (Join-Path (Get-Location) "src")`.
- Frontend TypeScript strict; `npm run build` harus sukses; semua teks UI berbahasa Indonesia.
- Aturan ketergantungan: `guide`, `standards`, `assessment`, `estimate` adalah domain murni — **tidak** boleh mengimpor `api`, `engine`, `storage`, atau `fastapi`.
- Satu perubahan logis per commit, di branch `phase1-foundation`.

## Review Focus

1. **Luas/nilai kosong atau nol** — mengisi luas 0 m² atau jumlah lantai 0 harus ditolak dengan pesan jelas, bukan menghasilkan estimasi 0 atau error 500.
2. **Angka SNI tanpa edisi terverifikasi** — halaman `/standar` dan panel asumsi harus menampilkan "perlu dikonfirmasi", bukan angka yang terlihat seperti ketentuan resmi.
3. **Harga satuan tanpa jejak** — setiap `PriceItem` wajib punya wilayah, sumber, dan tanggal; menyimpan atau menampilkan harga tanpa ketiganya harus ditolak.
4. **Rute tidak ditemukan / API mati** — membuka `/panduan/xyz` atau menjalankan UI tanpa backend harus memberi pesan yang bisa dipahami, bukan layar kosong.
5. **Proyek tersimpan dengan data setengah valid** — validasi harus terjadi di API (Pydantic), bukan hanya di form, agar request langsung ke API tetap ditolak 422.

---

### Task 1: Perbaikan kecil ruff `RUF022`

**Files:**
- Modify: `examples/phase1_example.py:174-187`

**Interfaces:**
- Consumes: —
- Produces: —

- [ ] **Step 1: Lihat temuan**

Run: `& "D:\dexter\.venv\Scripts\python.exe" -m ruff check examples`
Expected: `RUF022 __all__ is not sorted` pada `examples/phase1_example.py`.

- [ ] **Step 2: Urutkan `__all__`**

Di `examples/phase1_example.py`, pindahkan `"example_section"` sehingga daftar `__all__` terurut abjad (`example_parameters` sebelum `example_section`).

- [ ] **Step 3: Verifikasi**

Run: `& "D:\dexter\.venv\Scripts\python.exe" -m ruff check .`
Expected: `All checks passed!`

- [ ] **Step 4: Commit**

```powershell
git add examples/phase1_example.py
git commit -m "fix(examples): urutkan __all__ agar ruff RUF022 lulus"
```

---

### Task 2: Referensi standar (`standards/`)

**Files:**
- Create: `src/structcollapse/standards/__init__.py`
- Create: `src/structcollapse/standards/references.py`
- Test: `tests/test_standards.py`

**Interfaces:**
- Consumes: —
- Produces:
  - `StandardRef(kode: str, judul: str, edisi: str, status_verifikasi: Literal["terverifikasi", "perlu_konfirmasi"], sumber_url: str | None, catatan: str)`
  - `STANDARD_REFS: tuple[StandardRef, ...]`
  - `default_standards() -> list[StandardRef]`

- [ ] **Step 1: Write the failing test**

```python
from structcollapse.standards.references import STANDARD_REFS, default_standards

def test_empat_sni_ada() -> None:
    kode = {s.kode for s in STANDARD_REFS}
    assert kode == {"SNI 1727", "SNI 1726", "SNI 2847", "SNI 1729"}

def test_edisi_belum_terverifikasi_ditandai() -> None:
    for s in STANDARD_REFS:
        assert s.status_verifikasi == "perlu_konfirmasi"
        assert s.edisi == "perlu dikonfirmasi"

def test_tidak_ada_angka_pasal_dikarang() -> None:
    for s in STANDARD_REFS:
        assert "Tabel" not in s.judul
        assert s.judul  # tetap ada judul umum

def test_default_standards_kembalikan_salinan() -> None:
    a = default_standards()
    assert len(a) == 4
    a.pop()
    assert len(default_standards()) == 4
```

- [ ] **Step 2: Run test to verify it fails**

Run: `& "D:\dexter\.venv\Scripts\python.exe" -m pytest tests/test_standards.py -q`
Expected: FAIL `ModuleNotFoundError: structcollapse.standards`.

- [ ] **Step 3: Implement `references.py`**

`StandardRef` adalah `@dataclass(frozen=True)` dengan field di Interfaces. `STANDARD_REFS` berisi empat entri dengan judul umum saja (mis. "Beban desain minimum untuk bangunan gedung"), `edisi="perlu dikonfirmasi"`, `status_verifikasi="perlu_konfirmasi"`, `sumber_url=None`, dan `catatan` yang menyebut sumber resmi yang disarankan (bsn.go.id, PUPR). `default_standards()` mengembalikan `list(STANDARD_REFS)`.

- [ ] **Step 4: Run test to verify it passes**

Run: `& "D:\dexter\.venv\Scripts\python.exe" -m pytest tests/test_standards.py -q`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```powershell
git add src/structcollapse/standards tests/test_standards.py
git commit -m "feat(standards): referensi SNI dengan status verifikasi"
```

---

### Task 3: Panduan struktur 6 komponen (`guide/`)

**Files:**
- Create: `src/structcollapse/guide/__init__.py`
- Create: `src/structcollapse/guide/content.py`
- Test: `tests/test_guide.py`

**Interfaces:**
- Consumes: —
- Produces:
  - `ComponentSlug = Literal["pondasi", "sloof", "kolom", "balok", "pelat", "atap"]`
  - `Formula(name: str, ekspresi: str, satuan: str, keterangan: str)`
  - `GuideArticle(slug: ComponentSlug, judul: str, ringkasan: str, fungsi: list[str], rumus: list[Formula], asumsi: list[str], kesalahan_umum: list[str], satuan: list[str])`
  - `GUIDE_ARTICLES: tuple[GuideArticle, ...]`
  - `get_article(slug: str) -> GuideArticle | None`
  - `list_articles() -> list[GuideArticle]`

- [ ] **Step 1: Write the failing test**

```python
from structcollapse.guide.content import GUIDE_ARTICLES, get_article, list_articles

def test_enam_komponen_ada() -> None:
    slugs = [a.slug for a in GUIDE_ARTICLES]
    assert slugs == ["pondasi", "sloof", "kolom", "balok", "pelat", "atap"]

def test_setiap_artikel_punya_rumus_asumsi_satuan() -> None:
    for a in GUIDE_ARTICLES:
        assert a.judul
        assert a.ringkasan
        assert a.fungsi
        assert a.rumus, f"{a.slug} tanpa rumus"
        assert a.asumsi
        assert a.satuan
        for f in a.rumus:
            assert f.ekspresi and f.satuan

def test_get_article_tidak_dikenal_none() -> None:
    assert get_article("tidak-ada") is None
    assert get_article("kolom") is not None

def test_list_articles_urutan_stabil() -> None:
    assert [a.slug for a in list_articles()] == [a.slug for a in GUIDE_ARTICLES]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `& "D:\dexter\.venv\Scripts\python.exe" -m pytest tests/test_guide.py -q`
Expected: FAIL `ModuleNotFoundError: structcollapse.guide`.

- [ ] **Step 3: Implement `content.py`**

Dataclass `frozen=True` untuk `Formula` dan `GuideArticle`. Isi konten berupa **penjelasan kualitatif** dan rumus geometri/volume yang **tidak** mengklaim angka SNI, misalnya:
- `pondasi`: rumus volume `V = p × l × t` (m³), asumsi "dimensi ditentukan insinyur", satuan m/m³.
- `sloof`: `V = b × h × L` (m³), `L` = panjang total (m).
- `kolom`: `A = b × h` (m²), catatan bahwa dimensi & tulangan wajib dihitung insinyur.
- `balok`: `V = b × h × L` (m³).
- `pelat`: `V = A × t` (m³), `A` = luas pelat (m²).
- `atap`: `L_miring = L_horizontal / cos(α)` (m).

Setiap artikel mengisi `fungsi`, `asumsi` (mis. "Beban mengikuti SNI 1727 — edisi perlu dikonfirmasi"), `kesalahan_umum`, `satuan`. Semua `Formula.satuan` terisi (`m`, `m²`, `m³`).

- [ ] **Step 4: Run test to verify it passes**

Run: `& "D:\dexter\.venv\Scripts\python.exe" -m pytest tests/test_guide.py -q`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```powershell
git add src/structcollapse/guide tests/test_guide.py
git commit -m "feat(guide): konten panduan 6 komponen struktur"
```

---

### Task 4: Model proyek + validasi (`assessment/`)

**Files:**
- Create: `src/structcollapse/assessment/__init__.py`
- Create: `src/structcollapse/assessment/project.py`
- Test: `tests/test_assessment.py`

**Interfaces:**
- Consumes: —
- Produces:
  - `FungsiBangunan = Literal["rumah_tinggal", "komersial", "industri", "publik"]`
  - `ProjectInput(nama: str, fungsi: FungsiBangunan, provinsi: str, kabupaten: str, luas_m2: float, jumlah_lantai: int, tinggi_lantai_m: float, sistem_struktur: str, catatan: str)`
  - `validate_project(data: dict) -> ProjectInput` (melempar `ValueError` dengan pesan Indonesia)
  - `KomponenPerhatian(kode: str, judul: str, alasan: str, prioritas: Literal["tinggi", "sedang"])`
  - `components_of_concern(project: ProjectInput) -> list[KomponenPerhatian]`

- [ ] **Step 1: Write the failing test**

```python
import pytest

from structcollapse.assessment.project import ProjectInput, components_of_concern, validate_project

def _data(**over):
    d = {
        "nama": "Rumah Contoh",
        "fungsi": "rumah_tinggal",
        "provinsi": "Jawa Tengah",
        "kabupaten": "Semarang",
        "luas_m2": 100.0,
        "jumlah_lantai": 2,
        "tinggi_lantai_m": 3.2,
        "sistem_struktur": "rangka_beton",
        "catatan": "",
    }
    d.update(over)
    return d

def test_valid() -> None:
    p = validate_project(_data())
    assert isinstance(p, ProjectInput)
    assert p.luas_m2 == 100.0

def test_luas_nol_ditolak() -> None:
    with pytest.raises(ValueError, match="Luas"):
        validate_project(_data(luas_m2=0))

def test_lantai_nol_ditolak() -> None:
    with pytest.raises(ValueError, match="lantai"):
        validate_project(_data(jumlah_lantai=0))

def test_nama_kosong_ditolak() -> None:
    with pytest.raises(ValueError, match="Nama"):
        validate_project(_data(nama="  "))

def test_fungsi_tidak_dikenal_ditolak() -> None:
    with pytest.raises(ValueError, match="fungsi"):
        validate_project(_data(fungsi="kebun-binatang"))

def test_komponen_perhatian_ada_untuk_2_lantai() -> None:
    p = validate_project(_data())
    kode = {k.kode for k in components_of_concern(p)}
    assert "pondasi" in kode and "kolom" in kode

def test_bangunan_3_lantai_tambah_prioritas_tinggi() -> None:
    p = validate_project(_data(jumlah_lantai=3))
    assert any(k.prioritas == "tinggi" for k in components_of_concern(p))
```

- [ ] **Step 2: Run test to verify it fails**

Run: `& "D:\dexter\.venv\Scripts\python.exe" -m pytest tests/test_assessment.py -q`
Expected: FAIL `ModuleNotFoundError: structcollapse.assessment`.

- [ ] **Step 3: Implement `project.py`**

`ProjectInput` dataclass `frozen=True`. `validate_project` memeriksa berurutan: `nama` tak kosong (pesan dimulai "Nama wajib diisi."), `fungsi` salah satu literal (pesan "Fungsi bangunan tidak dikenal."), `provinsi`/`kabupaten` tak kosong, `luas_m2 > 0` (pesan "Luas harus lebih dari 0 m²."), `jumlah_lantai >= 1`, `tinggi_lantai_m > 0`. `components_of_concern` mengembalikan daftar: `pondasi`, `sloof`, `kolom`, `balok`, `pelat`, `atap`; `kolom` + `pondasi` jadi prioritas `"tinggi"` bila `jumlah_lantai >= 3` atau `luas_m2 > 200`, selain itu `"sedang"`.

- [ ] **Step 4: Run test to verify it passes**

Run: `& "D:\dexter\.venv\Scripts\python.exe" -m pytest tests/test_assessment.py -q`
Expected: PASS (7 tests).

- [ ] **Step 5: Commit**

```powershell
git add src/structcollapse/assessment tests/test_assessment.py
git commit -m "feat(assessment): model proyek, validasi, komponen perhatian"
```

---

### Task 5: Estimasi material berbasis koefisien (`estimate/`)

**Files:**
- Create: `src/structcollapse/estimate/__init__.py`
- Create: `src/structcollapse/estimate/coefficients.py`
- Create: `src/structcollapse/estimate/estimate.py`
- Test: `tests/test_estimate.py`

**Interfaces:**
- Consumes: `ProjectInput`, `validate_project` dari Task 4.
- Produces:
  - `KOEFISIEN: dict[str, Koefisien]` — `Koefisien(material: str, satuan: str, per_m2: float, catatan: str, editable: bool)`
  - `EstimateLine(komponen: str, material: str, volume: float, satuan: str, rumus: str, asumsi: str)`
  - `estimate_material(luas_m2: float, jumlah_lantai: int, koef=KOEFISIEN) -> list[EstimateLine]`
  - `Label: PERKIRAAN_AWAL = "perkiraan awal"`

- [ ] **Step 1: Write the failing test**

```python
import pytest

from structcollapse.estimate.estimate import PERKIRAAN_AWAL, estimate_material

def test_hasil_untuk_2_lantai() -> None:
    lines = estimate_material(luas_m2=100.0, jumlah_lantai=2)
    assert lines
    asas = {l.material: l for l in lines}
    assert "beton" in asas
    assert asas["beton"].satuan == "m³"

def test_setiap_baris_punya_rumus_dan_asumsi() -> None:
    for line in estimate_material(100.0, 2):
        assert line.rumus
        assert line.asumsi
        assert line.satuan

def test_volume_proporsional_luas() -> None:
    a = estimate_material(100.0, 1)
    b = estimate_material(200.0, 1)
    va = {l.material: l.volume for l in a}
    vb = {l.material: l.volume for l in b}
    assert vb["beton"] == pytest.approx(va["beton"] * 2)

def test_luas_nol_ditolak() -> None:
    with pytest.raises(ValueError):
        estimate_material(0.0, 1)

def test_label_perkiraan_awal() -> None:
    assert PERKIRAAN_AWAL == "perkiraan awal"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `& "D:\dexter\.venv\Scripts\python.exe" -m pytest tests/test_estimate.py -q`
Expected: FAIL `ModuleNotFoundError: structcollapse.estimate`.

- [ ] **Step 3: Implement `coefficients.py` dan `estimate.py`**

`KOEFISIEN` berisi koefisien **parameter yang bisa diubah** (bukan klaim SNI): `beton` (m³/m² lantai), `besi` (kg/m²), `bata` (m²/m²), `semen` (kg/m²), `pasir` (m³/m²). Setiap `Koefisien.catatan` menyebut "koefisien awal yang bisa diubah — bukan ketentuan SNI". `estimate_material` memvalidasi `luas_m2 > 0` dan `jumlah_lantai >= 1`, lalu mengembalikan daftar `EstimateLine` dengan `volume = per_m2 × luas_m2 × jumlah_lantai`, `rumus` berbentuk `"volume = per_m2 × luas × lantai"`, `asumsi` menyebut angka koefisien yang dipakai.

- [ ] **Step 4: Run test to verify it passes**

Run: `& "D:\dexter\.venv\Scripts\python.exe" -m pytest tests/test_estimate.py -q`
Expected: PASS (5 tests).

- [ ] **Step 5: Commit**

```powershell
git add src/structcollapse/estimate tests/test_estimate.py
git commit -m "feat(estimate): estimasi material berbasis koefisien yang bisa diubah"
```

---

### Task 6: Harga satuan dengan jejak sumber (`estimate/prices.py`)

**Files:**
- Create: `src/structcollapse/estimate/prices.py`
- Test: `tests/test_prices.py`

**Interfaces:**
- Consumes: —
- Produces:
  - `PriceItem(material: str, satuan: str, wilayah: str, harga: float, sumber: str, tanggal: str)`
  - `validate_price(item: dict) -> PriceItem` (melempar `ValueError` bila wilayah/sumber/tanggal kosong atau harga <= 0)
  - `DEFAULT_PRICES: tuple[PriceItem, ...]` — harga contoh bertanda sumber "CONTOH — ganti dengan harga survei Anda", `tanggal="2026-12-03"`
  - `price_total(lines: list[EstimateLine], prices: list[PriceItem]) -> tuple[list[dict], float]`

- [ ] **Step 1: Write the failing test**

```python
import pytest

from structcollapse.estimate.prices import DEFAULT_PRICES, price_total, validate_price
from structcollapse.estimate.estimate import estimate_material

def test_harga_tanpa_wilayah_ditolak() -> None:
    with pytest.raises(ValueError, match="wilayah"):
        validate_price({"material": "beton", "satuan": "m³", "wilayah": "",
                        "harga": 1000.0, "sumber": "survei", "tanggal": "2026-12-03"})

def test_harga_tanpa_sumber_ditolak() -> None:
    with pytest.raises(ValueError, match="sumber"):
        validate_price({"material": "beton", "satuan": "m³", "wilayah": "Semarang",
                        "harga": 1000.0, "sumber": "", "tanggal": "2026-12-03"})

def test_harga_tanpa_tanggal_ditolak() -> None:
    with pytest.raises(ValueError, match="tanggal"):
        validate_price({"material": "beton", "satuan": "m³", "wilayah": "Semarang",
                        "harga": 1000.0, "sumber": "survei", "tanggal": ""})

def test_harga_nol_ditolak() -> None:
    with pytest.raises(ValueError, match="harga"):
        validate_price({"material": "beton", "satuan": "m³", "wilayah": "Semarang",
                        "harga": 0.0, "sumber": "survei", "tanggal": "2026-12-03"})

def test_default_prices_punya_jejak() -> None:
    for p in DEFAULT_PRICES:
        assert p.wilayah and p.sumber and p.tanggal and p.harga > 0

def test_total_memakai_harga_yang_dipilih() -> None:
    lines = estimate_material(100.0, 1)
    rows, total = price_total(lines, list(DEFAULT_PRICES))
    assert rows and total > 0
    assert all("subtotal" in r and "sumber" in r for r in rows)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `& "D:\dexter\.venv\Scripts\python.exe" -m pytest tests/test_prices.py -q`
Expected: FAIL `ModuleNotFoundError: structcollapse.estimate.prices`.

- [ ] **Step 3: Implement `prices.py`**

`PriceItem` dataclass `frozen=True`. `validate_price` memeriksa urutan: `wilayah` (pesan "Wilayah wajib diisi."), `sumber` ("Sumber harga wajib diisi."), `tanggal` ("Tanggal harga wajib diisi."), `harga > 0` ("Harga harus lebih dari 0."). `DEFAULT_PRICES` berisi satu harga contoh per material di `KOEFISIEN` (beton, besi, bata, semen, pasir), dengan `sumber="CONTOH — ganti dengan harga survei Anda"` dan `tanggal="2026-12-03"`. `price_total` mengembalikan baris berisi `material`, `volume`, `satuan`, `harga`, `subtotal`, `sumber`, `wilayah`, `tanggal` plus total keseluruhan.

- [ ] **Step 4: Run test to verify it passes**

Run: `& "D:\dexter\.venv\Scripts\python.exe" -m pytest tests/test_prices.py -q`
Expected: PASS (6 tests).

- [ ] **Step 5: Commit**

```powershell
git add src/structcollapse/estimate/prices.py tests/test_prices.py
git commit -m "feat(estimate): harga satuan dengan jejak wilayah, sumber, tanggal"
```

---

### Task 7: Penyimpanan proyek (SQLite + SQLAlchemy)

**Files:**
- Create: `src/structcollapse/storage/__init__.py`
- Create: `src/structcollapse/storage/db.py`
- Create: `src/structcollapse/storage/models.py`
- Test: `tests/test_storage.py`

**Interfaces:**
- Consumes: `ProjectInput` dari Task 4.
- Produces:
  - `Base` (SQLAlchemy declarative base)
  - `make_engine(url: str = "sqlite:///./dexter.db") -> Engine`
  - `init_db(engine: Engine) -> None`
  - `save_project(engine: Engine, project: ProjectInput) -> int` (mengembalikan id)
  - `get_project(engine: Engine, project_id: int) -> ProjectInput | None`
  - `list_projects(engine: Engine) -> list[tuple[int, ProjectInput]]`

- [ ] **Step 1: Write the failing test**

```python
from pathlib import Path

from structcollapse.assessment.project import validate_project
from structcollapse.storage.db import get_project, init_db, list_projects, make_engine, save_project

def _p(nama="Rumah A"):
    return validate_project({
        "nama": nama, "fungsi": "rumah_tinggal", "provinsi": "Jawa Tengah",
        "kabupaten": "Semarang", "luas_m2": 100.0, "jumlah_lantai": 2,
        "tinggi_lantai_m": 3.2, "sistem_struktur": "rangka_beton", "catatan": "",
    })

def test_simpan_dan_ambil(tmp_path: Path) -> None:
    engine = make_engine(f"sqlite:///{tmp_path/'t.db'}")
    init_db(engine)
    pid = save_project(engine, _p())
    assert pid >= 1
    got = get_project(engine, pid)
    assert got is not None and got.nama == "Rumah A"

def test_list_projects(tmp_path: Path) -> None:
    engine = make_engine(f"sqlite:///{tmp_path/'t.db'}")
    init_db(engine)
    save_project(engine, _p("A"))
    save_project(engine, _p("B"))
    assert [p.nama for _, p in list_projects(engine)] == ["A", "B"]

def test_tidak_ada_none(tmp_path: Path) -> None:
    engine = make_engine(f"sqlite:///{tmp_path/'t.db'}")
    init_db(engine)
    assert get_project(engine, 999) is None
```

- [ ] **Step 2: Run test to verify it fails**

Run: `& "D:\dexter\.venv\Scripts\python.exe" -m pytest tests/test_storage.py -q`
Expected: FAIL `ModuleNotFoundError: structcollapse.storage`.

- [ ] **Step 3: Implement `models.py` dan `db.py`**

`models.py`: ORM `ProjectRow(Base)` dengan kolom `id` (PK autoincrement), `nama`, `fungsi`, `provinsi`, `kabupaten`, `luas_m2`, `jumlah_lantai`, `tinggi_lantai_m`, `sistem_struktur`, `catatan`, dibuat_pada. `db.py`: `make_engine` memakai `create_engine(url, future=True)`; `init_db` memanggil `Base.metadata.create_all(engine)`; `save_project`/`get_project`/`list_projects` memakai `Session`. Konversi baris ↔ `ProjectInput`.

- [ ] **Step 4: Run test to verify it passes**

Run: `& "D:\dexter\.venv\Scripts\python.exe" -m pytest tests/test_storage.py -q`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```powershell
git add src/structcollapse/storage tests/test_storage.py
git commit -m "feat(storage): penyimpanan proyek SQLite dengan SQLAlchemy"
```

---

### Task 8: Rute API Dexter

**Files:**
- Create: `src/structcollapse/api/dexter.py`
- Modify: `src/structcollapse/api/app.py`
- Test: `tests/test_api_dexter.py`

**Interfaces:**
- Consumes: `STANDARD_REFS` (Task 2), `GUIDE_ARTICLES` (Task 3), `validate_project` + `components_of_concern` (Task 4), `estimate_material` (Task 5), `storage` (Task 7), `DEFAULT_PRICES` (Task 6).
- Produces rute:
  - `GET /api/standar` → `list[StandardOut]`
  - `GET /api/panduan` → `list[GuideSummaryOut]`
  - `GET /api/panduan/{slug}` → `GuideOut` (404 bila tidak ada)
  - `POST /api/proyek` → `ProjectOut` (201; 422 bila tidak valid)
  - `GET /api/proyek/{id}` → `ProjectOut` (404 bila tidak ada)
  - `POST /api/estimasi` → `EstimateOut` (berisi `lines`, `disclaimer`, `perkiraan_awal: true`)

- [ ] **Step 1: Write the failing test**

```python
from fastapi.testclient import TestClient

from structcollapse.api.app import create_app

client = TestClient(create_app(web_dist=None))

def test_standar() -> None:
    r = client.get("/api/standar")
    assert r.status_code == 200
    kode = {s["kode"] for s in r.json()}
    assert kode == {"SNI 1727", "SNI 1726", "SNI 2847", "SNI 1729"}
    assert all(s["status_verifikasi"] == "perlu_konfirmasi" for s in r.json())

def test_panduan_list_dan_detail() -> None:
    r = client.get("/api/panduan")
    assert r.status_code == 200
    assert len(r.json()) == 6
    assert client.get("/api/panduan/kolom").status_code == 200
    assert client.get("/api/panduan/tidak-ada").status_code == 404

def test_buat_proyek_dan_ambil() -> None:
    payload = {"nama": "Rumah Uji", "fungsi": "rumah_tinggal",
               "provinsi": "Jawa Tengah", "kabupaten": "Semarang",
               "luas_m2": 100.0, "jumlah_lantai": 2, "tinggi_lantai_m": 3.2,
               "sistem_struktur": "rangka_beton", "catatan": ""}
    r = client.post("/api/proyek", json=payload)
    assert r.status_code == 201
    pid = r.json()["id"]
    got = client.get(f"/api/proyek/{pid}")
    assert got.status_code == 200 and got.json()["nama"] == "Rumah Uji"

def test_proyek_tidak_valid_422() -> None:
    payload = {"nama": "", "fungsi": "rumah_tinggal", "provinsi": "x",
               "kabupaten": "y", "luas_m2": 0, "jumlah_lantai": 0,
               "tinggi_lantai_m": 0, "sistem_struktur": "z", "catatan": ""}
    assert client.post("/api/proyek", json=payload).status_code == 422

def test_estimasi_ada_disclaimer() -> None:
    r = client.post("/api/estimasi", json={"luas_m2": 100.0, "jumlah_lantai": 2})
    assert r.status_code == 200
    body = r.json()
    assert body["perkiraan_awal"] is True
    assert body["disclaimer"]
    assert body["lines"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `& "D:\dexter\.venv\Scripts\python.exe" -m pytest tests/test_api_dexter.py -q`
Expected: FAIL 404 untuk rute baru.

- [ ] **Step 3: Implement `dexter.py` dan daftarkan router di `app.py`**

`dexter.py` berisi `APIRouter(prefix="/api")` dengan model Pydantic untuk request/response (`StandardOut`, `GuideSummaryOut`, `GuideOut`, `ProjectIn`, `ProjectOut`, `EstimateIn`, `EstimateOut`). `ProjectIn` memanggil `validate_project`; kegagalan `ValueError` dikonversi jadi 422 lewat `HTTPException(422, detail=str(exc))`. `app.py`: `from .dexter import router as dexter_router` lalu `app.include_router(dexter_router)` **sebelum** mount static. Endpoint `/api/proyek` memakai engine dari `create_app` — simpan engine di `app.state.engine` dan arahkan `storage` ke `app.state.engine`.

- [ ] **Step 4: Run test to verify it passes**

Run: `& "D:\dexter\.venv\Scripts\python.exe" -m pytest tests/test_api_dexter.py -q`
Expected: PASS (5 tests).

- [ ] **Step 5: Commit**

```powershell
git add src/structcollapse/api/dexter.py src/structcollapse/api/app.py tests/test_api_dexter.py
git commit -m "feat(api): rute standar, panduan, proyek, estimasi Dexter"
```

---

### Task 9: Frontend — routing dan tata letak

**Files:**
- Create: `web/src/pages/Layout.tsx`
- Create: `web/src/pages/Home.tsx`
- Modify: `web/src/main.tsx`
- Modify: `web/package.json` (tambah `react-router-dom`)
- Modify: `web/src/App.tsx` (jadikan halaman analisis 3D, dipindah ke `/analisis`)

**Interfaces:**
- Consumes: `api.ts` (fungsi yang ada), halaman lain dari Task 10–12.
- Produces: rute `/`, `/panduan`, `/panduan/:slug`, `/proyek`, `/proyek/:id`, `/estimasi`, `/standar`, `/konsultasi`, `/analisis`, `/tentang`.

- [ ] **Step 1: Pasang dependensi**

Run: `cd web; npm install react-router-dom@^6`
Expected: `package.json` bertambah `react-router-dom`, `package-lock.json` ikut berubah.

- [ ] **Step 2: Implement `Layout.tsx` dan `Home.tsx`**

`Layout` berisi header dengan nama "Dexter", navigasi (Beranda, Panduan, Proyek, Estimasi, Standar, Konsultasi), tempat `children`, dan footer `DISCLAIMER`. Responsif: nav menjadi menu kolaps di lebar < 768px (CSS di Task 13). `Home` berisi penjelasan produk, disclaimer, dan kartu tautan ke menu.

- [ ] **Step 3: Implement routing di `main.tsx`**

`main.tsx` memakai `createBrowserRouter` (atau `BrowserRouter` + `Routes`) dengan `Layout` sebagai elemen induk dan seluruh rute di Interfaces. Halaman 3D lama (`App.tsx`) muncul di `/analisis`.

- [ ] **Step 4: Verifikasi**

Run: `cd web; npm run build`
Expected: `✓ built in ...` tanpa error TypeScript.

- [ ] **Step 5: Commit**

```powershell
git add web
git commit -m "feat(web): routing react-router dan tata letak Dexter"
```

---

### Task 10: Frontend — halaman Panduan dan Standar

**Files:**
- Create: `web/src/pages/Guide.tsx`
- Create: `web/src/pages/GuideDetail.tsx`
- Create: `web/src/pages/Standards.tsx`
- Modify: `web/src/api.ts` (tambah `getGuide`, `getGuideArticle`, `getStandards`)
- Test: `web/src/guide.test.ts`

**Interfaces:**
- Consumes: rute `/api/panduan`, `/api/panduan/{slug}`, `/api/standar` (Task 8).
- Produces: komponen `Guide`, `GuideDetail`, `Standards`.

- [ ] **Step 1: Write the failing test**

```ts
import { describe, expect, it } from "vitest";
import { formatFormula } from "./guide";

describe("formatFormula", () => {
  it("menampilkan ekspresi dan satuan", () => {
    expect(formatFormula({ name: "Volume", ekspresi: "V = p x l x t", satuan: "m³", keterangan: "" }))
      .toBe("Volume: V = p x l x t (m³)");
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd web; npm test -- guide`
Expected: FAIL — `./guide` tidak ada.

- [ ] **Step 3: Implement `guide.ts` + halaman**

`guide.ts` berisi `formatFormula(f: Formula): string` mengembalikan `"${name}: ${ekspresi} (${satuan})"`. `Guide.tsx` menampilkan daftar 6 komponen dari `/api/panduan`. `GuideDetail.tsx` memakai `useParams` slug lalu menampilkan `ringkasan`, `fungsi`, tabel `rumus` (memakai `formatFormula`), `asumsi` (dengan penanda "perlu dikonfirmasi" bila perlu), `kesalahan_umum`, `satuan`. `Standards.tsx` menampilkan tabel SNI dengan **kolom status** `perlu dikonfirmasi` yang jelas menonjol.

- [ ] **Step 4: Verifikasi**

Run: `cd web; npm test`
Expected: PASS semua tes vitest, termasuk tes baru.

- [ ] **Step 5: Commit**

```powershell
git add web
git commit -m "feat(web): halaman panduan struktur dan standar SNI"
```

---

### Task 11: Frontend — halaman Data Proyek dan Estimasi

**Files:**
- Create: `web/src/pages/ProjectForm.tsx`
- Create: `web/src/pages/ProjectDetail.tsx`
- Create: `web/src/pages/Estimate.tsx`
- Modify: `web/src/api.ts` (tambah `postProject`, `getProject`, `postEstimate`)
- Test: `web/src/project.test.ts`

**Interfaces:**
- Consumes: rute `/api/proyek`, `/api/proyek/{id}`, `/api/estimasi` (Task 8); `parseNumericInput` dari `numeric.ts`.
- Produces: komponen `ProjectForm`, `ProjectDetail`, `Estimate`.

- [ ] **Step 1: Write the failing test**

```ts
import { describe, expect, it } from "vitest";
import { validateProjectForm } from "./project";

describe("validateProjectForm", () => {
  it("menolak luas 0", () => {
    const r = validateProjectForm({ nama: "A", fungsi: "rumah_tinggal", provinsi: "x",
      kabupaten: "y", luas_m2: 0, jumlah_lantai: 1, tinggi_lantai_m: 3,
      sistem_struktur: "rangka_beton", catatan: "" });
    expect(r.valid).toBe(false);
    expect(r.errors.luas_m2).toBeTruthy();
  });
  it("menerima data valid", () => {
    const r = validateProjectForm({ nama: "A", fungsi: "rumah_tinggal", provinsi: "x",
      kabupaten: "y", luas_m2: 100, jumlah_lantai: 2, tinggi_lantai_m: 3.2,
      sistem_struktur: "rangka_beton", catatan: "" });
    expect(r.valid).toBe(true);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd web; npm test -- project`
Expected: FAIL — `./project` tidak ada.

- [ ] **Step 3: Implement `project.ts` + halaman**

`project.ts` berisi `validateProjectForm(data): { valid: boolean; errors: Record<string,string> }` yang mencerminkan aturan `validate_project` (Task 4). `ProjectForm.tsx` memiliki field nama, fungsi (select), provinsi, kabupaten, luas (m²), jumlah lantai, tinggi lantai (m), sistem struktur, catatan; memakai `parseNumericInput`; menampilkan error per field; tombol "Simpan proyek" memanggil `postProject` lalu `navigate(/proyek/${id})`. `ProjectDetail.tsx` menampilkan ringkasan proyek dan daftar komponen perhatian (dari response). `Estimate.tsx` memanggil `postEstimate` dan menampilkan `lines` dalam tabel dengan kolom material, volume, satuan, rumus, asumsi; label "perkiraan awal" + disclaimer terlihat.

- [ ] **Step 4: Verifikasi**

Run: `cd web; npm test`
Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add web
git commit -m "feat(web): halaman data proyek, detail proyek, dan estimasi material"
```

---

### Task 12: Frontend — halaman Konsultasi, Tentang, penanganan error

**Files:**
- Create: `web/src/pages/Consult.tsx`
- Create: `web/src/pages/About.tsx`
- Create: `web/src/pages/NotFound.tsx`
- Modify: `web/src/api.ts` (pembungkus error yang jelas)
- Test: `web/src/api.test.ts`

**Interfaces:**
- Consumes: `api.ts` yang ada.
- Produces: `Consult`, `About`, `NotFound`; `describeApiError(error: unknown): string`.

- [ ] **Step 1: Write the failing test**

```ts
import { describe, expect, it } from "vitest";
import { describeApiError } from "./api";

describe("describeApiError", () => {
  it("meneruskan pesan Error", () => {
    expect(describeApiError(new Error("Server mati"))).toBe("Server mati");
  });
  it("menjelaskan error tak dikenal", () => {
    expect(describeApiError("aneh")).toBeTruthy();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd web; npm test -- api`
Expected: FAIL — `describeApiError` belum ada.

- [ ] **Step 3: Implement**

`describeApiError` mengembalikan pesan bila `Error`, selain itu pesan umum berbahasa Indonesia. Halaman `Consult.tsx`: kapan perlu insinyur, daftar hal yang wajib dicek insinyur, catatan bahwa Dexter bukan pengganti pengesahan. `About.tsx`: batasan, lisensi, sumber. `NotFound.tsx`: untuk rute tak dikenal, dengan tautan kembali ke beranda. Semua halaman ditambahkan ke router Task 9, plus rute `*` → `NotFound`.

- [ ] **Step 4: Verifikasi**

Run: `cd web; npm test`
Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add web
git commit -m "feat(web): halaman konsultasi, tentang, dan penanganan error"
```

---

### Task 13: Responsif, dokumentasi, dan verifikasi akhir Fase 1

**Files:**
- Modify: `web/src/styles.css`
- Modify: `README.md`
- Modify: `docs/ROADMAP.md`
- Create: `docs/PHASE1_DEXTER_LIMITATIONS.md`

**Interfaces:**
- Consumes: seluruh halaman Task 9–12.
- Produces: styles responsif, dokumentasi Fase 1.

- [ ] **Step 1: Tambahkan CSS responsif**

Di `styles.css`, tambahkan variabel dan media query mobile-first: breakpoint `<= 768px` (nav menjadi menu kolaps, tabel jadi kartu/scroll horizontal, form satu kolom), breakpoint `<= 480px` (font & padding lebih kecil). Pastikan tidak ada `overflow-x` pada 360px.

- [ ] **Step 2: Perbarui dokumentasi**

`README.md`: tambah bagian "Dexter — panduan & estimasi" (rute baru, perintah). `docs/ROADMAP.md`: tandai Fase 1 Dexter. `docs/PHASE1_DEXTER_LIMITATIONS.md`: batasan (estimasi koefisien awal, SNI belum terverifikasi, belum ada akun/RAB/PDF, belum ada data gempa).

- [ ] **Step 3: Jalankan seluruh tes**

Run:
```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) "src")
& "D:\dexter\.venv\Scripts\python.exe" -m pytest -q
& "D:\dexter\.venv\Scripts\python.exe" -m mypy src
& "D:\dexter\.venv\Scripts\python.exe" -m ruff check src tests
& "D:\dexter\.venv\Scripts\python.exe" -m ruff format --check src tests
cd web; npm test; npm run build
```
Expected: semua lulus.

- [ ] **Step 4: Jalankan aplikasi dan periksa alur utama**

Run: `& "D:\dexter\.venv\Scripts\python.exe" -m structcollapse.api.__main__` lalu buka `http://127.0.0.1:8000`.
Periksa manual: beranda tampil; `/panduan` menampilkan 6 komponen; `/standar` menampilkan status "perlu dikonfirmasi"; buat proyek → tersimpan → detail; `/estimasi` menampilkan rumus & asumsi; `/analisis` masih berfungsi; lebar 360px tidak ada overflow horizontal.

- [ ] **Step 5: Commit**

```powershell
git add -A
git commit -m "docs(phase1): dokumentasi, CSS responsif, dan verifikasi akhir Fase 1"
```

---

## Catatan untuk pelaksana

- Semua angka koefisien pada Task 5 adalah **parameter awal yang bisa diubah**, bukan klaim SNI. Jangan menulis pasal/tabel SNI.
- Jangan memasang dependensi lain di luar: `react-router-dom`, `sqlalchemy`, `alembic` (sudah disetujui di `RENCANA.md` §4.2).
- Bila `alembic` dipakai, buat migrasi awal untuk `ProjectRow` — jangan memakai `create_all` di produksi.
- Setelah Fase 1 selesai: jalankan tes, laporkan hasilnya, lalu **tunggu persetujuan** sebelum Fase 2.
