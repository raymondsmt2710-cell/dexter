"""Tes penyimpanan ruang kerja, revisi, berbagi, dan impor harga."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import inspect

from structcollapse.assessment.project import validate_project
from structcollapse.estimate.prices import DEFAULT_PRICES
from structcollapse.storage.db import (
    ambil_batch_harga,
    ambil_tautan_bagikan,
    baca_ruang_kerja,
    buat_tautan_bagikan,
    cabut_tautan_bagikan,
    daftar_batch_harga,
    daftar_revisi_ruang_kerja,
    daftar_tautan_bagikan,
    get_project_with_owner,
    init_db,
    is_project_demo,
    list_projects_by_user,
    make_engine,
    pulihkan_revisi_ruang_kerja,
    save_project,
    simpan_impor_harga,
    simpan_ruang_kerja,
)

PROYEK = {
    "nama": "Rumah Simpan",
    "fungsi": "rumah_tinggal",
    "provinsi": "Jawa Tengah",
    "kabupaten": "Semarang",
    "luas_m2": 100.0,
    "jumlah_lantai": 2,
    "tinggi_lantai_m": 3.2,
    "sistem_struktur": "rangka_beton",
    "catatan": "",
}


@pytest.fixture()
def engine(tmp_path: Path):
    eng = make_engine(f"sqlite:///{tmp_path / 'simpan.db'}")
    init_db(eng)
    yield eng
    eng.dispose()


def _user(engine, email: str = "ani@example.com") -> int:
    from structcollapse.storage.db import create_user

    return create_user(engine, email=email, nama="Ani", password_hash="$2b$12$" + "x" * 53)


def test_ruang_kerja_tersimpan_dan_revisi(engine) -> None:
    uid = _user(engine)
    pid = save_project(engine, validate_project(PROYEK), user_id=uid)
    assert baca_ruang_kerja(engine, pid) is None

    state, nomor = simpan_ruang_kerja(
        engine,
        pid,
        uid,
        decisions=[{"id": "d1", "judul": "Kolom", "keputusan": "Beton", "status": "diterapkan"}],
        timeline=[{"kode": "denah", "label": "Denah", "selesai": True}],
        parameters={"zona": "uji"},
        catatan="awal",
    )
    assert nomor == 1
    assert state.nomor_revisi == 1
    assert state.decisions[0]["judul"] == "Kolom"

    # Simpan isi sama persis tidak membuat revisi baru.
    _, nomor_sama = simpan_ruang_kerja(
        engine,
        pid,
        uid,
        decisions=state.decisions,
        timeline=state.timeline,
        parameters=state.parameters,
        catatan="sama",
    )
    assert nomor_sama is None

    # Perubahan parameter membuat revisi baru.
    state2, nomor2 = simpan_ruang_kerja(
        engine,
        pid,
        uid,
        decisions=state.decisions,
        timeline=state.timeline,
        parameters={"zona": "baru"},
        catatan="ubah zona",
    )
    assert nomor2 == 2
    assert state2.parameters == {"zona": "baru"}

    revisi = daftar_revisi_ruang_kerja(engine, pid)
    assert [item.nomor for item in revisi] == [2, 1]
    assert revisi[1].catatan == "awal"

    hasil = pulihkan_revisi_ruang_kerja(engine, pid, uid, 1)
    assert hasil is not None
    pulih, nomor3 = hasil
    assert nomor3 == 3
    assert pulih.parameters == {"zona": "uji"}
    assert len(daftar_revisi_ruang_kerja(engine, pid)) == 3

    assert pulihkan_revisi_ruang_kerja(engine, pid, uid, 99) is None


def test_ruang_kerja_milik_pengguna_lain_ditolak(engine) -> None:
    uid1 = _user(engine, "a@example.com")
    uid2 = _user(engine, "b@example.com")
    pid = save_project(engine, validate_project(PROYEK), user_id=uid1)
    simpan_ruang_kerja(engine, pid, uid1, decisions=[], timeline=[], parameters={})
    with pytest.raises(PermissionError):
        simpan_ruang_kerja(engine, pid, uid2, decisions=[], timeline=[], parameters={})


def test_proyek_demo_terpisah_dari_daftar(engine) -> None:
    uid = _user(engine)
    asli = save_project(engine, validate_project(PROYEK), user_id=uid)
    demo = save_project(
        engine,
        validate_project({**PROYEK, "nama": "Contoh Demo"}),
        user_id=uid,
        is_demo=True,
    )
    assert is_project_demo(engine, demo) is True
    assert is_project_demo(engine, asli) is False
    daftar = [pid for pid, _ in list_projects_by_user(engine, uid)]
    assert asli in daftar and demo not in daftar
    semua = [pid for pid, _ in list_projects_by_user(engine, uid, termasuk_demo=True)]
    assert demo in semua
    assert get_project_with_owner(engine, demo) is not None


def test_tautan_bagikan_aktif_dan_dicabut(engine) -> None:
    uid = _user(engine)
    pid = save_project(engine, validate_project(PROYEK), user_id=uid)
    tautan = buat_tautan_bagikan(engine, pid, uid)
    assert len(tautan.token) >= 24
    assert tautan.user_id == uid
    assert ambil_tautan_bagikan(engine, tautan.token) is not None
    assert len(daftar_tautan_bagikan(engine, pid, user_id=uid)) == 1
    assert cabut_tautan_bagikan(engine, pid, tautan.id, uid) is True
    assert ambil_tautan_bagikan(engine, tautan.token) is None
    # Mencabut ulang tetap idempoten; pengguna lain tidak boleh mencabut.
    assert cabut_tautan_bagikan(engine, pid, tautan.id, uid) is True
    assert cabut_tautan_bagikan(engine, pid, 999, uid) is False


def test_impor_harga_tersimpan_dan_terisolasi(engine) -> None:
    uid1 = _user(engine, "a@example.com")
    uid2 = _user(engine, "b@example.com")
    batch_id = simpan_impor_harga(
        engine,
        user_id=uid1,
        nama_berkas="harga.csv",
        format="csv",
        prices=list(DEFAULT_PRICES),
        jumlah_ditolak=1,
    )
    daftar = daftar_batch_harga(engine, uid1)
    assert len(daftar) == 1
    assert daftar[0].id == batch_id
    assert daftar[0].jumlah_baris == len(DEFAULT_PRICES)
    assert daftar[0].jumlah_ditolak == 1
    assert daftar_batch_harga(engine, uid2) == []
    detail = ambil_batch_harga(engine, batch_id, uid1)
    assert detail is not None
    batch, prices = detail
    assert batch.id == batch_id
    assert {p.material for p in prices} == {p.material for p in DEFAULT_PRICES}
    assert ambil_batch_harga(engine, batch_id, uid2) is None


def test_init_db_membuat_tabel_baru_dan_kolom_is_demo(engine) -> None:
    inspector = inspect(engine)
    tabel = set(inspector.get_table_names())
    assert {
        "workspace_states",
        "workspace_revisions",
        "share_links",
        "price_import_batches",
        "price_entries",
    } <= tabel
    kolom = {c["name"] for c in inspector.get_columns("projects")}
    assert "is_demo" in kolom
