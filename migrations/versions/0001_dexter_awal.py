"""skema awal Dexter: tabel users dan projects

Revision ID: 0001_dexter_awal
Revises:
Create Date: 2026-12-27
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0001_dexter_awal"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Buat tabel pengguna dan proyek (dengan kepemilikan opsional)."""
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("nama", sa.String(length=120), nullable=False),
        sa.Column("peran", sa.String(length=40), nullable=False),
        sa.Column("password_hash", sa.String(length=200), nullable=False),
        sa.Column("dibuat_pada", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_table(
        "projects",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("nama", sa.String(length=200), nullable=False),
        sa.Column("fungsi", sa.String(length=40), nullable=False),
        sa.Column("provinsi", sa.String(length=120), nullable=False),
        sa.Column("kabupaten", sa.String(length=120), nullable=False),
        sa.Column("luas_m2", sa.Float(), nullable=False),
        sa.Column("jumlah_lantai", sa.Integer(), nullable=False),
        sa.Column("tinggi_lantai_m", sa.Float(), nullable=False),
        sa.Column("sistem_struktur", sa.String(length=80), nullable=False),
        sa.Column("catatan", sa.String(length=2000), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("dibuat_pada", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_projects_user_id", "projects", ["user_id"], unique=False)


def downgrade() -> None:
    """Hapus tabel yang dibuat pada upgrade."""
    op.drop_index("ix_projects_user_id", table_name="projects")
    op.drop_table("projects")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
