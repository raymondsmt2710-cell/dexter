"""Lingkungan Alembic untuk Dexter.

URL database diambil dari env ``DEXTER_DATABASE_URL`` bila ada, selain itu dari
``sqlalchemy.url`` di ``alembic.ini``.
"""

from __future__ import annotations

import os

from alembic import context
from sqlalchemy import engine_from_config, pool

from structcollapse.storage.models import Base

config = context.config
target_metadata = Base.metadata


def _url() -> str:
    """Tentukan URL database untuk migrasi."""
    return (
        os.environ.get("DEXTER_DATABASE_URL")
        or config.get_main_option("sqlalchemy.url")
        or "sqlite:///./data/dexter.db"
    )


def run_migrations_offline() -> None:
    """Jalankan migrasi mode offline (menghasilkan SQL tanpa koneksi)."""
    context.configure(
        url=_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Jalankan migrasi mode online memakai koneksi engine sementara."""
    section = config.get_section(config.config_ini_section, {})
    section["sqlalchemy.url"] = _url()
    connectable = engine_from_config(
        section,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
