"""Tes migrasi Alembic untuk skema awal Dexter."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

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
    assert {"users", "projects", "alembic_version"} <= tabel
    kolom_proyek = {c["name"] for c in inspector.get_columns("projects")}
    assert {"id", "nama", "user_id"} <= kolom_proyek
    kolom_user = {c["name"] for c in inspector.get_columns("users")}
    assert {"id", "email", "password_hash"} <= kolom_user
    engine.dispose()

    command.downgrade(cfg, "base")
    engine2 = create_engine(url)
    tabel2 = set(inspect(engine2).get_table_names())
    assert "users" not in tabel2 and "projects" not in tabel2
    engine2.dispose()
