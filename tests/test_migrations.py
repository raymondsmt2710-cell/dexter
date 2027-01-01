"""Tes migrasi Alembic untuk skema awal Dexter."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

from structcollapse.storage.db import init_db, make_engine

ROOT = Path(__file__).resolve().parents[1]


def _config(db_url: str) -> Config:
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    return cfg


def test_upgrade_head_membuat_tabel_dan_downgrade_menghapus(tmp_path: Path) -> None:
    url = f"sqlite:///{tmp_path / 'migrasi.db'}"
    cfg = _config(url)
    command.upgrade(cfg, "head")

    engine = create_engine(url)
    inspector = inspect(engine)
    tabel = set(inspector.get_table_names())
    assert {
        "users",
        "projects",
        "alembic_version",
        "workspace_states",
        "workspace_revisions",
        "share_links",
        "price_import_batches",
        "price_entries",
        "kawasan",
    } <= tabel
    kolom_proyek = {c["name"] for c in inspector.get_columns("projects")}
    assert {"id", "nama", "user_id", "is_demo", "kawasan_id"} <= kolom_proyek
    kolom_user = {c["name"] for c in inspector.get_columns("users")}
    assert {"id", "email", "password_hash"} <= kolom_user
    engine.dispose()

    command.downgrade(cfg, "base")
    engine2 = create_engine(url)
    tabel2 = set(inspect(engine2).get_table_names())
    assert "users" not in tabel2 and "projects" not in tabel2
    assert "workspace_states" not in tabel2 and "share_links" not in tabel2
    engine2.dispose()


def test_downgrade_0003_menghapus_tabel_dan_kolom_is_demo(tmp_path: Path) -> None:
    url = f"sqlite:///{tmp_path / 'migrasi_0003.db'}"
    cfg = _config(url)
    command.upgrade(cfg, "head")
    engine = create_engine(url)
    inspector = inspect(engine)
    assert {"workspace_states", "share_links", "price_import_batches"} <= set(
        inspector.get_table_names()
    )
    assert "is_demo" in {c["name"] for c in inspector.get_columns("projects")}
    engine.dispose()

    command.downgrade(cfg, "0002_studi_kasus")
    engine2 = create_engine(url)
    inspector2 = inspect(engine2)
    tabel = set(inspector2.get_table_names())
    assert "workspace_states" not in tabel and "share_links" not in tabel
    assert "price_entries" not in tabel and "price_import_batches" not in tabel
    assert "is_demo" not in {c["name"] for c in inspector2.get_columns("projects")}
    with engine2.connect() as conn:
        versi = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
    assert versi == "0002_studi_kasus"
    engine2.dispose()


def test_upgrade_head_setelah_init_db_tidak_gagal(tmp_path: Path) -> None:
    url = f"sqlite:///{tmp_path / 'init_lalu_migrasi.db'}"
    engine = make_engine(url)
    init_db(engine)
    engine.dispose()

    cfg = _config(url)
    command.upgrade(cfg, "head")

    engine2 = create_engine(url)
    with engine2.connect() as conn:
        versi = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
    assert versi == "0004_kawasan"
    inspector = inspect(engine2)
    tabel = set(inspector.get_table_names())
    assert {
        "workspace_states",
        "workspace_revisions",
        "share_links",
        "price_import_batches",
        "price_entries",
        "kawasan",
    } <= tabel
    kolom = {c["name"] for c in inspector.get_columns("projects")}
    assert {"is_demo", "kawasan_id"} <= kolom
    engine2.dispose()


def test_downgrade_0004_menghapus_kawasan_dan_kolom(tmp_path: Path) -> None:
    url = f"sqlite:///{tmp_path / 'migrasi_0004.db'}"
    cfg = _config(url)
    command.upgrade(cfg, "head")
    command.downgrade(cfg, "0003_backlog_lengkap")
    engine = create_engine(url)
    inspector = inspect(engine)
    assert "kawasan" not in set(inspector.get_table_names())
    assert "kawasan_id" not in {c["name"] for c in inspector.get_columns("projects")}
    with engine.connect() as conn:
        versi = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
    assert versi == "0003_backlog_lengkap"
    engine.dispose()


def test_upgrade_head_setelah_init_db_fase1_lama(tmp_path: Path) -> None:
    url = f"sqlite:///{tmp_path / 'legacy.db'}"
    engine = make_engine(url)
    with engine.begin() as conn:
        conn.execute(
            text(
                """
                CREATE TABLE projects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nama VARCHAR(200) NOT NULL,
                    fungsi VARCHAR(40) NOT NULL,
                    provinsi VARCHAR(120) NOT NULL,
                    kabupaten VARCHAR(120) NOT NULL,
                    luas_m2 FLOAT NOT NULL,
                    jumlah_lantai INTEGER NOT NULL,
                    tinggi_lantai_m FLOAT NOT NULL,
                    sistem_struktur VARCHAR(80) NOT NULL,
                    catatan VARCHAR(2000) NOT NULL,
                    dibuat_pada DATETIME NOT NULL
                )
                """
            )
        )
    init_db(engine)
    kolom = {c["name"] for c in inspect(engine).get_columns("projects")}
    assert {"user_id", "is_demo", "kawasan_id"} <= kolom
    assert "kawasan" in inspect(engine).get_table_names()
    engine.dispose()

    cfg = _config(url)
    command.upgrade(cfg, "head")
    assert "users" in inspect(create_engine(url)).get_table_names()
