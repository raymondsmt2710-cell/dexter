# Studi Kasus Rumah Saya - Tahap A (Lokasi, Lahan, Penyimpanan) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Membangun entitas "Studi Kasus" terpisah dari Proyek: mencatat lokasi (alamat/peta/GPS/koreksi) dan data lahan, menyimpannya milik pengguna, bisa diubah dan dihapus permanen, lewat API dan halaman `/studi-kasus` + `/studi-kasus/:id`.

**Architecture:** Domain murni baru `src/structcollapse/studikasus/` (validasi tanpa impor api/storage), tabel ORM `studi_kasus` + migrasi Alembic `0002`, router FastAPI `/api/studikasus` dengan pola kepemilikan `_ambil_proyek`, dan frontend React: `studiKasusForm.ts` (validasi murni + helper geolocation), komponen `PetaIndonesia` diekstrak ke `components/`, halaman daftar + wizard lokasi/lahan. Tanpa dependensi baru.

**Tech Stack:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, pytest; React 19, React Router 6, Vite 6, TypeScript, Vitest.

**Spec:** `docs/superpowers/specs/2026-12-27-studi-kasus-rumah-saya-tahap-a-design.md`

## Global Constraints

- Tanpa dependensi baru; tanpa panggilan jaringan pihak ketiga (tidak ada reverse-geocoding/fetch peta online).
- Tidak mengubah tabel `projects` / `users` atau perilaku halaman Fase 1-3 yang ada.
- Semua model input Pydantic: `extra="forbid"`, `allow_inf_nan=False`; validasi ketat pesan Indonesia; handler 422 yang ada menyaring detail.
- Kepemilikan: tanpa sesi -> 401 `"Silakan masuk terlebih dahulu."`; tidak ada atau milik orang lain -> 404 `"Studi kasus tidak ditemukan."`.
- Rentang: lat -90..90, lon -180..180, panjang/lebar 1..1000 m; koordinat berpasangan; enum dari konstanta domain.
- Teks tanpa karakter kontrol; `nama` 1-120; `alamat` maks 300; `catatan` maks 2000.
- `riwayat_banjir` default `"tidak_tahu"` bila tidak dikirim.
- `ketentuan_lokal` dihitung per permintaan dari satu konstanta domain `{status, catatan}` (bukan kolom), hanya di respons detail.
- `jumlah_lantai` tidak ada di Tahap A (tabel maupun respons).
- `PATCH` boleh mengosongkan koordinat: `latitude: null, longitude: null` bersamaan; server menghapus `sumber_koordinat`. Salah satu null atau sumber tanpa koordinat -> 422.
- Migrasi `0002_studi_kasus` dengan `down_revision = "0001_dexter_awal"`; jangan ubah migrasi lama.
- Frontend memakai token/kelas UI terbaru (`PageHeader`, `Alert`, `StatusBadge`, `.panel`, `.dexter-form`); teks `ketentuan_lokal` dirender dari server.
- Satu commit per tugas; `npm test` + `npm run build` (tsc + vite) sebelum commit frontend; `pytest -o addopts="" -q`, `mypy src`, `ruff check`, `ruff format --check` bersih sebelum commit backend.
- Branch kerja: `studi-kasus-tahap-a` dari `main`. Jangan push sampai pengguna minta.

## File Map

- `src/structcollapse/studikasus/__init__.py`, `model.py` (dataclass + validasi `validate_studi_kasus`, konstanta enum + `KETENTUAN_LOKAL`).
- `tests/test_studi_kasus.py` (domain).
- `src/structcollapse/storage/models.py` (tambah `StudiKasusRow`), `src/structcollapse/storage/db.py` (fungsi CRUD `studi_kasus`).
- `migrations/versions/0002_studi_kasus.py`.
- `tests/test_migrations.py` (tambah tes tabel studi_kasus).
- `src/structcollapse/api/studikasus.py` (router + model Pydantic), `src/structcollapse/api/app.py` (daftarkan router).
- `tests/test_api_studi_kasus.py`.
- `web/src/types.ts` (tipe StudiKasus), `web/src/api.ts` (5 fungsi klien).
- `web/src/api.test.ts` (tes klien).
- `web/src/components/PetaIndonesia.tsx` (ekstrak dari `Tanah.tsx`); `web/src/pages/Tanah.tsx` memakai komponen itu.
- `web/src/studiKasusForm.ts`, `web/src/studiKasusForm.test.ts`.
- `web/src/navigation.ts` + `navigation.test.ts`; `web/src/pages/Home.tsx` + `home.test.tsx`.
- `web/src/pages/StudiKasus.tsx` (daftar + form buat), `web/src/pages/StudiKasusDetail.tsx` (ubah + hapus + indikator langkah), `web/src/main.tsx` (rute).
- `web/src/styles/pages.css` (kelas khusus studi kasus).
- `docs/superpowers/notes/2026-12-27-studi-kasus-tahap-a-notes.md`; `README.md` (baris status).

## Review Focus

- Koordinat: lat tanpa lon, lon tanpa lon, null berpasangan di PATCH, `sumber_koordinat` dikirim tanpa koordinat, nilai NaN/Infinity via JSON string atau angka besar.
- Kepemilikan: pengguna B mencoba GET/PATCH/DELETE studi milik A -> 404 (bukan 403), anonim -> 401; daftar hanya milik sendiri.
- Data tidak valid: nama/alamat/catatan berisi karakter kontrol, nama kosong/spasi, panjang/lebar 0 atau >1000, enum tak dikenal, field asing (`extra="forbid"`).
- Teks: `ketentuan_lokal` sama persis dengan konstanta domain; disclaimer/label "perkiraan awal" tidak berubah di halaman lama.
- UI tanpa sesi (API 401) tidak crash dan menampilkan ajakan masuk; tombol GPS tanpa `navigator.geolocation` / izin ditolak / timeout menampilkan pesan, bukan memanggil GPS otomatis saat halaman dibuka.

---

### Task 1: Domain murni `studi_kasus` + validasi

**Files:**
- Create: `src/structcollapse/studikasus/__init__.py`
- Create: `src/structcollapse/studikasus/model.py`
- Test: `tests/test_studi_kasus.py`

**Interfaces:**
- Produces (dipakai Task 2, 3, 4):
  - `ARAH_HADAP = ("utara", "timur_laut", "timur", "tenggara", "selatan", "barat_daya", "barat", "barat_laut", "lainnya")`
  - `KEMIRINGAN = ("datar", "landai", "sedang", "curam", "sangat_curam")`
  - `RIWAYAT_BANJIR = ("tidak_pernah", "pernah", "sering", "tidak_tahu")`
  - `SUMBER_KOORDINAT = ("ketik", "peta", "gps", "koreksi")`
  - `KETENTUAN_LOKAL_STATUS = "perlu_dicek_ke_dinas_terkait"`
  - `KETENTUAN_LOKAL_CATATAN = "Dexter belum menyimpan data PBG, garis sempadan, atau KDB per daerah. Cek ke dinas terkait sebelum mengajukan PBG."`
  - `@dataclass(frozen=True) class StudiKasusData`: `nama: str`, `alamat: str`, `latitude: float | None`, `longitude: float | None`, `sumber_koordinat: str | None`, `panjang_m: float`, `lebar_m: float`, `arah_hadap: str`, `kemiringan: str`, `riwayat_banjir: str`, `catatan: str`
  - `validate_studi_kasus(raw: Mapping[str, object]) -> StudiKasusData` (mengisi default `riwayat_banjir="tidak_tahu"`; `ValueError` berpesan Indonesia)
  - `validate_patch_studi_kasus(raw: Mapping[str, object]) -> dict[str, object]` (subset tervalidasi; kunci yang tidak dikirim tidak ada; `latitude`/`longitude` boleh `None` berpasangan)
  - `KETENTUAN_LOKAL: dict[str, str]` = `{"status": KETENTUAN_LOKAL_STATUS, "catatan": KETENTUAN_LOKAL_CATATAN}`

- [ ] **Step 1: Tulis tes domain yang gagal** (`tests/test_studi_kasus.py`)

```python
from __future__ import annotations

import math

import pytest

from structcollapse.studikasus.model import (
    ARAH_HADAP,
    KEMIRINGAN,
    KETENTUAN_LOKAL,
    KETENTUAN_LOKAL_CATATAN,
    KETENTUAN_LOKAL_STATUS,
    RIWAYAT_BANJIR,
    SUMBER_KOORDINAT,
    StudiKasusData,
    validate_patch_studi_kasus,
    validate_studi_kasus,
)

VALID = {
    "nama": "Rumah Budi",
    "alamat": "Jl. Melati No. 10, Medan",
    "latitude": 3.5952,
    "longitude": 98.6722,
    "sumber_koordinat": "peta",
    "panjang_m": 15.0,
    "lebar_m": 10.0,
    "arah_hadap": "utara",
    "kemiringan": "datar",
    "riwayat_banjir": "tidak_pernah",
    "catatan": "Lahan kosong, bekas sawah.",
}


def test_konstanta_dan_ketentuan_lokal():
    assert ARAH_HADAP == (
        "utara", "timur_laut", "timur", "tenggara", "selatan",
        "barat_daya", "barat", "barat_laut", "lainnya",
    )
    assert KEMIRINGAN == ("datar", "landai", "sedang", "curam", "sangat_curam")
    assert RIWAYAT_BANJIR == ("tidak_pernah", "pernah", "sering", "tidak_tahu")
    assert SUMBER_KOORDINAT == ("ketik", "peta", "gps", "koreksi")
    assert KETENTUAN_LOKAL == {
        "status": KETENTUAN_LOKAL_STATUS,
        "catatan": KETENTUAN_LOKAL_CATATAN,
    }
    assert KETENTUAN_LOKAL_STATUS == "perlu_dicek_ke_dinas_terkait"
    assert "PBG" in KETENTUAN_LOKAL_CATATAN
    assert "dinas terkait" in KETENTUAN_LOKAL_CATATAN


def test_validasi_lengkap_mengembalikan_dataclass():
    data = validate_studi_kasus(VALID)
    assert isinstance(data, StudiKasusData)
    assert data.nama == "Rumah Budi"
    assert data.panjang_m == 15.0 and data.lebar_m == 10.0
    assert data.latitude == 3.5952 and data.longitude == 98.6722
    assert data.sumber_koordinat == "peta"
    assert data.riwayat_banjir == "tidak_pernah"


def test_default_riwayat_banjir_dan_koordinat_kosong():
    payload = dict(VALID)
    payload.pop("riwayat_banjir")
    payload.pop("latitude")
    payload.pop("longitude")
    payload.pop("sumber_koordinat")
    payload["alamat"] = ""
    data = validate_studi_kasus(payload)
    assert data.riwayat_banjir == "tidak_tahu"
    assert data.latitude is None and data.longitude is None
    assert data.sumber_koordinat is None
    assert data.alamat == ""


@pytest.mark.parametrize(
    ("patch", "pesan"),
    [
        ({"nama": ""}, "Nama"),
        ({"nama": "   "}, "Nama"),
        ({"nama": "x" * 121}, "Nama"),
        ({"panjang_m": 0}, "Panjang"),
        ({"panjang_m": -1}, "Panjang"),
        ({"panjang_m": 1000.1}, "Panjang"),
        ({"lebar_m": 0.5}, "Lebar"),
        ({"lebar_m": 1001}, "Lebar"),
        ({"panjang_m": float("nan")}, "Panjang"),
        ({"lebar_m": float("inf")}, "Lebar"),
        ({"arah_hadap": "tenggara_laut"}, "Arah hadap"),
        ({"kemiringan": "terjal"}, "Kemiringan"),
        ({"riwayat_banjir": "kadang"}, "Riwayat banjir"),
        ({"sumber_koordinat": "satelit"}, "Sumber koordinat"),
        ({"latitude": 91}, "Latitude"),
        ({"longitude": -181}, "Longitude"),
        ({"latitude": 3.5, "longitude": None}, "berpasangan"),
        ({"latitude": None, "longitude": 98.6}, "berpasangan"),
        ({"latitude": 3.5, "longitude": 98.6, "sumber_koordinat": None}, "Sumber koordinat"),
        ({"latitude": None, "longitude": None, "sumber_koordinat": "gps"}, "Sumber koordinat"),
        ({"latitude": 3.5, "longitude": 98.6}, None),  # placeholder, diisi di bawah
    ],
)
def test_nilai_tidak_valid_menolak(patch: dict, pesan: str | None):
    if pesan is None:
        pytest.skip("pasangan valid ditangani tes lain")
    payload = dict(VALID)
    payload.update(patch)
    with pytest.raises(ValueError) as exc:
        validate_studi_kasus(payload)
    assert pesan in str(exc.value)


@pytest.mark.parametrize("field", ["nama", "alamat", "catatan"])
def test_karakter_kontrol_ditolak(field: str):
    payload = dict(VALID)
    payload[field] = "a\u0000b"
    with pytest.raises(ValueError):
        validate_studi_kasus(payload)


def test_field_asing_ditolak():
    payload = dict(VALID)
    payload["warna"] = "merah"
    with pytest.raises(ValueError):
        validate_studi_kasus(payload)


def test_patch_subset_dan_kosongkan_koordinat():
    assert validate_patch_studi_kasus({"nama": "Rumah B"}) == {"nama": "Rumah B"}
    assert validate_patch_studi_kasus({"latitude": None, "longitude": None}) == {
        "latitude": None,
        "longitude": None,
    }
    with pytest.raises(ValueError):
        validate_patch_studi_kasus({"latitude": None})
    with pytest.raises(ValueError):
        validate_patch_studi_kasus({"sumber_koordinat": "gps"})
    assert math.isfinite(validate_studi_kasus(VALID).panjang_m)
```

- [ ] **Step 2: Jalankan tes (gagal karena modul belum ada)**

`$env:PYTHONPATH = (Join-Path (Get-Location) "src"); .\.venv\Scripts\python.exe -m pytest -o addopts="" -q tests/test_studi_kasus.py`

- [ ] **Step 3: Implementasi domain**

`src/structcollapse/studikasus/model.py`: dataclass `StudiKasusData`, konstanta di atas,
helper:
- `_teks(value, nama, wajib: bool, maks: int) -> str`: wajib `str`, buang spasi ujung, tolak karakter kontrol (`ord < 32` selain `\n`/`\t` untuk catatan? - sederhana: tolak semua `ord < 32` dan `ord == 127`), tolak `len > maks`, pesan `f"{nama} maksimal {maks} karakter."`; wajib: tolak kosong `f"{nama} wajib diisi."`
- `_angka(value, nama, minimal, maksimal) -> float`: `isinstance(value, (int, float)) and not isinstance(value, bool)`, finite, rentang, pesan `f"{nama} harus angka antara {minimal} dan {maksimal}."`
- `_enum(value, nama, pilihan) -> str`: tolak nilai tak dikenal `f"{nama} tidak dikenal. Pilih salah satu dari: {', '.join(pilihan)}."`
- `validate_studi_kasus`: cek himpunan kunci `ALLOWED = set(VALID_FIELDS)`, kunci asing -> `f"Field tidak dikenal: {', '.join(sorted(asing))}."`; validasi tiap field; default `riwayat_banjir`; koordinat: bila salah satu `None` -> `"Isi latitude dan longitude berpasangan atau kosongkan keduanya."`; `sumber_koordinat`: bila koordinat ada dan sumber `None` -> default `"ketik"`; bila koordinat `None` dan sumber tidak `None` -> `"Sumber koordinat harus kosong bila koordinat kosong."`
- `validate_patch_studi_kasus`: himpunan kunci mengikuti aturan yang sama; hanya kunci yang dikirim; bila hanya salah satu dari lat/lon dikirim -> `"Isi latitude dan longitude berpasangan atau kosongkan keduanya."`; jika `sumber_koordinat` dikirim -> `"Sumber koordinat ditentukan server; jangan dikirim."` (422) — atau tolak sebagai tidak dikenal; pilih: tolak dengan pesan jelas.
- `src/structcollapse/studikasus/__init__.py` mengekspor nama publik.

- [ ] **Step 4: Jalankan tes -> PASS** dan jalankan `ruff format src/structcollapse/studikasus tests/test_studi_kasus.py`.

- [ ] **Step 5: Commit**

```bash
git add src/structcollapse/studikasus tests/test_studi_kasus.py
git commit -m "feat(studikasus): domain dan validasi studi kasus"
```

### Task 2: ORM `StudiKasusRow` + fungsi storage + migrasi 0002

**Files:**
- Modify: `src/structcollapse/storage/models.py`
- Modify: `src/structcollapse/storage/db.py`
- Create: `migrations/versions/0002_studi_kasus.py`
- Modify: `tests/test_migrations.py`
- Test: `tests/test_storage.py` (tambah tes) atau `tests/test_studi_kasus_storage.py` (baru)

**Interfaces:**
- Consumes: `StudiKasusData` (Task 1).
- Produces:
  - `StudiKasusRow` (ORM): kolom sesuai spec §6 (id, user_id FK, nama, alamat, latitude, longitude, sumber_koordinat, panjang_m, lebar_m, arah_hadap, kemiringan, riwayat_banjir, catatan, dibuat_pada, diperbarui_pada).
  - `save_studi_kasus(engine, data: StudiKasusData, user_id: int) -> int`
  - `get_studi_kasus(engine, studi_id: int) -> tuple[StudiKasusData, int] | None` (data, user_id)
  - `list_studi_kasus_by_user(engine, user_id: int) -> list[tuple[int, StudiKasusData]]` (urut `id` desc? - pilih urut `id` desc agar terbaru dulu; sebutkan di tes)
  - `update_studi_kasus(engine, studi_id: int, patch: dict[str, object]) -> StudiKasusData | None` (mengosongkan koordinat: patch berisi `latitude: None, longitude: None` -> set `sumber_koordinat=None`)
  - `delete_studi_kasus(engine, studi_id: int) -> bool`

- [ ] **Step 1: Tulis tes storage + migrasi yang gagal**

`tests/test_studi_kasus_storage.py`:

```python
from pathlib import Path

from structcollapse.storage.db import (
    delete_studi_kasus,
    get_studi_kasus,
    init_db,
    list_studi_kasus_by_user,
    make_engine,
    save_studi_kasus,
    update_studi_kasus,
)
from structcollapse.studikasus.model import validate_studi_kasus

DATA = validate_studi_kasus({...})  # sama dengan VALID di Task 1


def test_simpan_ambil_daftar_ubah_hapus(tmp_path: Path) -> None:
    engine = make_engine(f"sqlite:///{tmp_path / 's.db'}")
    init_db(engine)
    sid = save_studi_kasus(engine, DATA, user_id=1)
    assert isinstance(sid, int) and sid > 0
    rec = get_studi_kasus(engine, sid)
    assert rec is not None and rec[0].nama == "Rumah Budi" and rec[1] == 1
    assert [i for i, _ in list_studi_kasus_by_user(engine, 1)] == [sid]
    assert list_studi_kasus_by_user(engine, 2) == []
    updated = update_studi_kasus(engine, sid, {"panjang_m": 12.0, "latitude": None, "longitude": None})
    assert updated is not None and updated.panjang_m == 12.0
    assert updated.latitude is None and updated.sumber_koordinat is None
    assert delete_studi_kasus(engine, sid) is True
    assert get_studi_kasus(engine, sid) is None
    assert delete_studi_kasus(engine, sid) is False
```

`tests/test_migrations.py` tambah tes: `command.upgrade(cfg, "head")` -> tabel `studi_kasus` ada dengan kolom `{"id","user_id","nama","latitude","longitude","panjang_m","lebar_m","arah_hadap","kemiringan","riwayat_banjir"}`; `downgrade base` menghapusnya; setelah `init_db` lalu `upgrade head`, `version_num == "0002_studi_kasus"`.

- [ ] **Step 2: Jalankan tes (gagal)**
- [ ] **Step 3: Implementasi**

`migrations/versions/0002_studi_kasus.py`: `revision = "0002_studi_kasus"`, `down_revision = "0001_dexter_awal"`, `create_table` sesuai spec §6 + index `ix_studi_kasus_user_id`; `downgrade` drop index + table. `init_db` otomatis `Base.metadata.create_all` jadi tabel ikut dibuat; `_cap_baseline_alembic` hanya untuk baseline `0001` (tidak diubah; upgrade dari baseline akan menjalankan 0002).

`db.py`: `_row_to_studi(row) -> StudiKasusData`; fungsi di atas dengan `Session(engine)`; `update_studi_kasus` membaca row, set field yang ada di patch, bila `latitude`/`longitude` `None` di patch -> set `sumber_koordinat=None`, set `diperbarui_pada=_now()`.

- [ ] **Step 4: Jalankan tes + `pytest -o addopts="" -q tests/test_migrations.py tests/test_storage.py tests/test_studi_kasus_storage.py` -> PASS**
- [ ] **Step 5: Commit** `feat(studikasus): tabel, storage, dan migrasi 0002`

### Task 3: API `/api/studikasus`

**Files:**
- Create: `src/structcollapse/api/studikasus.py`
- Modify: `src/structcollapse/api/app.py` (daftarkan `studikasus_router`)
- Test: `tests/test_api_studi_kasus.py`

**Interfaces:**
- Consumes: Task 1 domain, Task 2 storage.
- Produces (untuk Task 4-8):
  - `router = APIRouter(prefix="/api/studikasus", tags=["studi-kasus"])`
  - `StudiKasusIn`, `StudiKasusPatchIn`, `StudiKasusOut`, `StudiKasusSummaryOut`, `KetentuanLokalOut` (Pydantic, `_StrictModel` lokal)
  - `POST /api/studikasus` -> 201 `StudiKasusOut`; `GET /api/studikasus` -> `list[StudiKasusSummaryOut]`; `GET /api/studikasus/{id}` -> `StudiKasusOut`; `PATCH /api/studikasus/{id}` -> `StudiKasusOut`; `DELETE /api/studikasus/{id}` -> 204 (body kosong).
  - Respons `StudiKasusOut`: semua field data (`id`, `nama`, `alamat`, `latitude`, `longitude`, `sumber_koordinat`, `panjang_m`, `lebar_m`, `arah_hadap`, `kemiringan`, `riwayat_banjir`, `catatan`, `dibuat_pada`, `diperbarui_pada`) + `ketentuan_lokal: KetentuanLokalOut`.
  - Ringkasan: `id`, `nama`, `alamat`, `panjang_m`, `lebar_m`, `diperbarui_pada`.

- [ ] **Step 1: Tulis tes API yang gagal** (`tests/test_api_studi_kasus.py`)

Fixture app seperti `tests/test_auth.py` (`create_app(web_dist=None, db_url=sqlite tmp, secret_key="rahasia-uji")`). Tes:
- buat tanpa sesi -> 401 detail "masuk terlebih dahulu"; dengan sesi -> 201; body memuat `ketentuan_lokal == KETENTUAN_LOKAL` dan `sumber_koordinat == "peta"`.
- `GET /api/studikasus` -> hanya milik sendiri, urut terbaru (`id` desc); `GET /{id}` milik orang lain -> 404; anonim -> 401.
- `PATCH` nama + panjang -> 200 dan field lain tetap; `PATCH` `{"latitude": null, "longitude": null}` -> koordinat & sumber jadi null; `PATCH` `{"latitude": null}` -> 422; `PATCH` `{"sumber_koordinat": "gps"}` -> 422; `PATCH` field asing -> 422.
- `DELETE` -> 204; `GET` berikutnya 404; milik orang lain -> 404 dan tidak terhapus.
- 422 untuk `panjang_m: 0`, `panjang_m: "abc"`, `arah_hadap: "x"`, `nama: ""`.
- `POST` tanpa `riwayat_banjir` -> default `"tidak_tahu"`.
- Studi kasus Budi (Medan, 15 x 10 m) tersimpan dan detail memuat alamat + koordinat.

- [ ] **Step 2: Jalankan tes (gagal)**
- [ ] **Step 3: Implementasi router + daftarkan di `app.py`**

Pola `_ambil_studi(request, studi_id)`: pakai `current_user_id(request)`; `get_studi_kasus`; tanpa sesi -> 401; `None` atau `user_id != pemilik` -> 404. Validasi domain via `validate_studi_kasus`/`validate_patch_studi_kasus` tangkap `ValueError` -> `HTTPException(422, detail=str(exc))`. Pydantic input menerima angka tak valid (mis. string) dan diteruskan ke domain atau ditolak Pydantic; keduanya harus 422.

- [ ] **Step 4: Jalankan seluruh pytest + mypy + ruff -> bersih**
- [ ] **Step 5: Commit** `feat(studikasus): API /api/studikasus dengan kepemilikan`

### Task 4: Tipe dan klien API frontend

**Files:**
- Modify: `web/src/types.ts`
- Modify: `web/src/api.ts`
- Modify: `web/src/api.test.ts`

**Interfaces:**
- Produces: `StudiKasusOut`, `StudiKasusSummaryOut`, `StudiKasusIn`, `StudiKasusPatchIn`, `KetentuanLokalOut` di `types.ts`; `getStudiKasusList()`, `getStudiKasus(id)`, `postStudiKasus(payload)`, `patchStudiKasus(id, payload)`, `deleteStudiKasus(id)` di `api.ts`.

- [ ] **Step 1: Tulis tes klien yang gagal** di `api.test.ts` (pola `getSumberGeologi`/`postSkriningGeologi` yang ada): `getStudiKasusList` -> `fetch("/api/studikasus", {credentials:"include",...})`; `deleteStudiKasus(5)` -> method DELETE, `fetch("/api/studikasus/5", ...)`; `patchStudiKasus(5, {...})` -> method PATCH dengan body JSON; `postStudiKasus` -> method POST.
- [ ] **Step 2: Jalankan tes (gagal)**
- [ ] **Step 3: Implementasi**; untuk DELETE 204 tanpa body, `requestJson` yang ada memanggil `response.json()` dan akan gagal -> tambahkan `requestVoid(path, init)` atau buat `requestJson` mengembalikan `undefined` bila status 204. Pilih `requestVoid`.
- [ ] **Step 4: `cd web; npm test -- --run src/api.test.ts`, `npm run build` -> lulus**
- [ ] **Step 5: Commit** `feat(studikasus): tipe dan klien API studi kasus`

### Task 5: Ekstrak `PetaIndonesia` ke komponen bersama

**Files:**
- Create: `web/src/components/PetaIndonesia.tsx`
- Modify: `web/src/pages/Tanah.tsx` (impor + pakai; hapus fungsi lokal `PetaIndonesia`, `PETA_LEBAR`, `PETA_TINGGI`, `TITIK_CONTOH` dipindah ke komponen atau prop default)
- Modify: `web/src/styles/pages.css` / `components.css` (kelas peta dipindah ke `components.css`, alias `.tanah-map-figure` tetap)
- Test: `web/src/components/components.test.tsx` (tes render baru)

**Interfaces:**
- Produces: `export interface TitikPeta { nama: string; lat: number; lon: number }`; `export default function PetaIndonesia({ penanda, onPilih, caption, presets, ariaLabel, className }: { penanda: {lat:number;lon:number}|null; onPilih: (lat:number, lon:number)=>void; caption?: string; presets?: TitikPeta[]; ariaLabel?: string; className?: string })`.
- Default `caption` dan `presets` = teks/preset lama Tanah, sehingga `Tanah.tsx` merender teks yang sama tanpa prop.

- [ ] **Step 1: Tulis tes render komponen** di `components.test.tsx`: merender `<PetaIndonesia penanda={null} onPilih={() => {}} />` -> ada `class="peta-figure"`, `role="img"`, tombol preset "Medan"? (preset default memuat "Aceh"); dengan `caption="x"` dan `presets={[{nama:"Medan", lat:3.5952, lon:98.6722}]}` -> teks "x" dan tombol "Medan".
- [ ] **Step 2: Jalankan (gagal: komponen belum ada / kelas belum ada)**
- [ ] **Step 3: Implementasi**: salin markup SVG dan logika klik dari `Tanah.tsx` ke `components/PetaIndonesia.tsx`; `Tanah.tsx` mengganti dengan `<PetaIndonesia penanda={penanda} onPilih={pilihKoordinat} />`; pindahkan `.tanah-map-figure`, `.tanah-map`, `.tanah-presets`, `.tanah-preset-button` ke `components.css` sebagai `.peta-figure`, `.peta-map`, `.peta-presets`, `.peta-preset-button` dengan alias kelas lama (`.tanah-map-figure { ... }` dsb. merujuk aturan yang sama; `.tanah-map-figure` tetap `position: sticky` di `pages.css`).
- [ ] **Step 4: `cd web; npm test`, `npm run build` -> lulus; cek visual Tanah tidak berubah (kelas lama tetap ada di DOM).**
- [ ] **Step 5: Commit** `refactor(ui): ekstrak PetaIndonesia sebagai komponen bersama`

### Task 6: `studiKasusForm.ts` dan navigasi/Beranda

**Files:**
- Create: `web/src/studiKasusForm.ts`, `web/src/studiKasusForm.test.ts`
- Modify: `web/src/navigation.ts`, `web/src/navigation.test.ts`
- Modify: `web/src/pages/Home.tsx`, `web/src/pages/home.test.tsx`

**Interfaces:**
- Produces: `interface StudiKasusFormValues { nama: string; alamat: string; latitude: string; longitude: string; sumberKoordinat: "" | "ketik" | "peta" | "gps" | "koreksi"; panjang: string; lebar: string; arahHadap: string; kemiringan: string; riwayatBanjir: string; catatan: string }`; `initialStudiKasusForm()`, `parseStudiKasusForm(values) -> { valid: boolean; errors: Record<string,string>; payload: StudiKasusIn | null }` (+ untuk detail: `parseStudiKasusPatch(values)`), `requestGeolocation(geo: Pick<Geolocation, "getCurrentPosition"> | null, onOk, onError)`.
- `NAV_GROUPS` Rencana: `["/studi-kasus", "/proyek", "/tanah", "/material", "/gaya", "/rekomendasi"]` (label "Studi Kasus").
- Beranda: LANGKAH menjadi 6 langkah? - Putuskan: tambah langkah 01 "Studi Kasus Rumah Saya" (tautan `/studi-kasus`), langkah lama bergeser (01..06) atau tetap 5 dengan kartu khusus? Spec: "Beranda menambahkan langkah 'Studi Kasus Rumah Saya' pada alur" -> jadikan 6 langkah; `home.test.tsx` diperbarui: `home-step` count 6, href `/studi-kasus` ada.

- [ ] **Step 1: Tulis tes yang gagal** `studiKasusForm.test.ts`: form kosong -> `valid:false`, errors nama/panjang/lebar/arah/kemiringan; form Budi (10 x 15, utara, datar, tidak_pernah, koordinat 3.5952/98.6722) -> payload sama dengan `StudiKasusIn` (nama, alamat, latitude number, longitude number, sumber_koordinat "peta" bila dari peta/ketik; `riwayat_banjir` "tidak_tahu" default); lat tanpa lon -> error berpasangan; `latitude: "abc"` -> error; panjang "0" -> error; `requestGeolocation(null, ...)` -> onError dipanggil dengan pesan "tidak didukung"; geo yang memanggil error izin -> onError dipesan; geo sukses -> onOk(lat, lon).
- [ ] **Step 2: Jalankan (gagal)**
- [ ] **Step 3: Implementasi** form + tes navigasi (`Rencana` termasuk `/studi-kasus` di posisi pertama) + `home.test.tsx` (6 langkah, href `/studi-kasus`).
- [ ] **Step 4: `cd web; npm test`, `npm run build` -> lulus**
- [ ] **Step 5: Commit** `feat(studikasus): validasi form, navigasi, dan langkah beranda`

### Task 7: Halaman `/studi-kasus` (daftar + form buat + hapus)

**Files:**
- Create: `web/src/pages/StudiKasus.tsx`
- Modify: `web/src/main.tsx` (rute `/studi-kasus`)
- Modify: `web/src/styles/pages.css` (kelas `.studi-kasus-*`)
- Test: `web/src/pages/studiKasus.test.tsx` (render statis + tes helper bila perlu)

**Interfaces:**
- Consumes: `getStudiKasusList`, `postStudiKasus`, `deleteStudiKasus`, `parseStudiKasusForm`, `PetaIndonesia`, `PageHeader`, `Alert`, `StatusBadge`, `useAuth`.
- Perilaku: tanpa user (dan `loading` false) -> `PageHeader` + kotak "Masuk untuk melihat studi kasus" (`Link /masuk`, `/daftar`); dengan user -> daftar kartu (nama, alamat, "15 x 10 m", diperbarui) dengan tombol Hapus (konfirmasi `window.confirm`), tombol "Buat studi kasus baru" membuka form.
- Form buat: nama, alamat, peta + lat/lon + GPS + hapus koordinat, panjang, lebar, arah hadap (select), kemiringan (select), riwayat banjir (select), catatan; catatan ketentuan lokal dari `ketentuan_lokal`? (daftar belum punya; tampilkan teks statis "Ketentuan setempat (PBG, garis sempadan, KDB) perlu dicek ke dinas terkait." - nyambung dengan konstanta backend; tes render memastikan teks itu ada).
- Setelah `POST` sukses -> `navigate(`/studi-kasus/${id}`)`.

- [ ] **Step 1: Tulis tes render halaman** (opsional karena `useAuth` butuh `AuthProvider` - render `MemoryRouter` + `AuthProvider` tidak memanggil fetch saat SSR `useEffect` tidak jalan; auth default `user: null, loading: true` -> halaman menampilkan "Memuat..."?; tambahkan prop opsional? - lebih sederhana: tes hanya render bagian yang aman atau tambahkan komponen presentasional murni `DaftarStudiKasus` yang dipakai halaman dan dites langsung). Putuskan: pisahkan komponen presentasional `StudiKasusList` (props items, onDelete) yang dites via `renderToStaticMarkup`; halaman membungkusnya.
- [ ] **Step 2: jalankan (gagal)**
- [ ] **Step 3: implementasi halaman + rute + CSS; `npm test`/`npm run build`.**
- [ ] **Step 4: Commit** `feat(studikasus): halaman daftar dan form buat studi kasus`

### Task 8: Halaman `/studi-kasus/:id` (ubah lokasi/lahan, indikator langkah, hapus) + smoke + dokumen

**Files:**
- Create: `web/src/pages/StudiKasusDetail.tsx`
- Modify: `web/src/main.tsx` (rute `/studi-kasus/:id`)
- Modify: `web/src/styles/pages.css` (`.step-indicator*`, `.lahan-preview*`)
- Test: `web/src/pages/studiKasus.test.tsx` (tambahan) + `web/src/studiKasusForm.test.ts` (patch)
- Create: `docs/superpowers/notes/2026-12-27-studi-kasus-tahap-a-notes.md`
- Modify: `README.md` (baris status "Dexter Studi Kasus - Tahap A")

**Interfaces:**
- Consumes: `getStudiKasus`, `patchStudiKasus`, `deleteStudiKasus`, `parseStudiKasusPatch`, `PetaIndonesia`, `PageHeader`, `Alert`, `StatusBadge`.
- Perilaku: muat detail; 401 -> ajakan masuk; 404/error -> `Alert` + kembali; form ubah (lokasi + lahan) prefill dari server, `PATCH` hanya field berubah? (sederhana: kirim semua field via PATCH - valid karena PATCH menerima subset yang sama); `Hapus koordinat` -> `latitude:null, longitude:null`; `Simpan` -> PATCH; indikator langkah: `A Lokasi & Lahan` aktif, `B Denah`, `C Analisis`, `D RAB`, `E 3D` berstatus "belum tersedia" (badge neutral); pratinjau lahan SVG proporsional panjang x lebar dengan arah hadap; keterangan ketentuan lokal dari `data.ketentuan_lokal.catatan` + `.status` badge; tombol hapus (konfirmasi) -> `DELETE` lalu `navigate("/studi-kasus")`.

- [ ] **Step 1: Tulis tes** helper patch + render komponen presentasional (`StepIndicator`, `LahanPreview`) via `renderToStaticMarkup`.
- [ ] **Step 2: jalankan (gagal)**
- [ ] **Step 3: implementasi halaman + CSS; `npm test`/`npm run build`.**
- [ ] **Step 4: Verifikasi penuh**: `pytest -o addopts="" -q` (semua), `mypy src`, `ruff check src tests migrations`, `ruff format --check src tests migrations`, `cd web; npm test; npm run build`; smoke HTTP pada server: `/studi-kasus` 200 (SPA), API alur penuh via `TestClient` sudah di tes; catat di notes.
- [ ] **Step 5: Commit** `feat(studikasus): halaman detail studi kasus, pratinjau lahan, catatan Tahap A`

## Self-Review

- Spec coverage: §6 model data -> Task 1-2; §7 API -> Task 3; §8 frontend (daftar, form buat, detail, langkah, peta, GPS, koreksi/hapus koordinat, pratinjau lahan, ketentuan lokal, tanpa sesi) -> Task 5-8; §9 privasi/hapus -> Task 3, 7-8; §11 verifikasi -> Task 1-4, 8.
- Review Focus tiap baris punya tes: koordinat (Task 1, 3, 6), kepemilikan (Task 3), data tidak valid (Task 1, 3, 6), teks ketentuan (Task 1, 3), tanpa sesi/GPS (Task 6, 7, 8).
- Nama: `StudiKasusData`, `validate_studi_kasus`, `validate_patch_studi_kasus`, `save_studi_kasus`, `get_studi_kasus`, `list_studi_kasus_by_user`, `update_studi_kasus`, `delete_studi_kasus`, `getStudiKasusList`, `getStudiKasus`, `postStudiKasus`, `patchStudiKasus`, `deleteStudiKasus`, `parseStudiKasusForm`, `parseStudiKasusPatch`, `requestGeolocation` konsisten di semua tugas.
