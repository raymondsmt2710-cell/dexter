"""skema tabel studi_kasus (Tahap A Studi Kasus Rumah Saya)

Revision ID: 0002_studi_kasus
Revises: 0001_dexter_awal
Create Date: 2026-12-27
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0002_studi_kasus"
down_revision = "0001_dexter_awal"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Buat tabel studi_kasus milik pengguna."""
    op.create_table(
        "studi_kasus",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("nama", sa.String(length=120), nullable=False),
        sa.Column("alamat", sa.String(length=300), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column("sumber_koordinat", sa.String(length=20), nullable=True),
        sa.Column("panjang_m", sa.Float(), nullable=False),
        sa.Column("lebar_m", sa.Float(), nullable=False),
        sa.Column("arah_hadap", sa.String(length=20), nullable=False),
        sa.Column("kemiringan", sa.String(length=20), nullable=False),
        sa.Column("riwayat_banjir", sa.String(length=20), nullable=False),
        sa.Column("catatan", sa.String(length=2000), nullable=False),
        sa.Column("dibuat_pada", sa.DateTime(timezone=True), nullable=False),
        sa.Column("diperbarui_pada", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_studi_kasus_user_id", "studi_kasus", ["user_id"], unique=False)


def downgrade() -> None:
    """Hapus tabel studi_kasus."""
    op.drop_index("ix_studi_kasus_user_id", table_name="studi_kasus")
    op.drop_table("studi_kasus")
