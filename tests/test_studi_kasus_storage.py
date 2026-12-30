"""Tes storage dan migrasi tabel studi_kasus (Tahap A)."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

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

ROOT = Path(__file__).resolve().parents[1]

BUDI = validate_studi_kasus(
    {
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
        "catatan": "Lahan kosong.",
    }
)


def _config(db_url: str) -> Config:
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    return cfg


def test_simpan_ambil_daftar_ubah_hapus(tmp_path: Path) -> None:
    engine = make_engine(f"sqlite:///{tmp_path / 's.db'}")
    init_db(engine)

    sid = save_studi_kasus(engine, BUDI, user_id=1)
    assert isinstance(sid, int) and sid > 0

    rec = get_studi_kasus(engine, sid)
    assert rec is not None
    data, user_id = rec
    assert data.nama == "Rumah Budi"
    assert data.panjang_m == 15.0 and data.lebar_m == 10.0
    assert data.latitude == 3.5952 and data.sumber_koordinat == "peta"
    assert user_id == 1

    assert [i for i, _ in list_studi_kasus_by_user(engine, 1)] == [sid]
    assert list_studi_kasus_by_user(engine, 2) == []

    second = save_studi_kasus(engine, BUDI, user_id=1)
    assert [i for i, _ in list_studi_kasus_by_user(engine, 1)] == [second, sid]

    updated = update_studi_kasus(
        engine,
        sid,
        {"panjang_m": 12.0, "latitude": None, "longitude": None},
    )
    assert updated is not None
    assert updated.panjang_m == 12.0
    assert updated.lebar_m == 10.0
    assert updated.latitude is None and updated.longitude is None
    assert updated.sumber_koordinat is None

    assert delete_studi_kasus(engine, sid) is True
    assert get_studi_kasus(engine, sid) is None
    assert delete_studi_kasus(engine, sid) is False


def test_update_none_bila_tidak_ada(tmp_path: Path) -> None:
    engine = make_engine(f"sqlite:///{tmp_path / 's2.db'}")
    init_db(engine)
    assert update_studi_kasus(engine, 999, {"nama": "X"}) is None


def test_migrasi_0002_membuat_dan_menghapus_tabel(tmp_path: Path) -> None:
    url = f"sqlite:///{tmp_path / 'm.db'}"
    cfg = _config(url)
    command.upgrade(cfg, "head")

    engine = create_engine(url)
    inspector = inspect(engine)
    assert "studi_kasus" in inspector.get_table_names()
    kolom = {c["name"] for c in inspector.get_columns("studi_kasus")}
    assert {
        "id",
        "user_id",
        "nama",
        "alamat",
        "latitude",
        "longitude",
        "sumber_koordinat",
        "panjang_m",
        "lebar_m",
        "arah_hadap",
        "kemiringan",
        "riwayat_banjir",
        "catatan",
        "dibuat_pada",
        "diperbarui_pada",
    } <= kolom
    with engine.connect() as conn:
        versi = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
    assert versi == "0003_backlog_lengkap"
    engine.dispose()

    command.downgrade(cfg, "base")
    engine2 = create_engine(url)
    assert "studi_kasus" not in inspect(engine2).get_table_names()
    engine2.dispose()


def test_init_db_lalu_upgrade_mencapai_head(tmp_path: Path) -> None:
    url = f"sqlite:///{tmp_path / 'i.db'}"
    engine = make_engine(url)
    init_db(engine)
    engine.dispose()

    command.upgrade(_config(url), "head")
    engine2 = create_engine(url)
    with engine2.connect() as conn:
        versi = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
    assert versi == "0003_backlog_lengkap"
    assert "studi_kasus" in inspect(engine2).get_table_names()
    engine2.dispose()
