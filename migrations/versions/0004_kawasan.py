"""kawasan multi-unit: wadah kawasan, zona, koneksi antarzona, relasi unit

Revision ID: 0004_kawasan
Revises: 0003_backlog_lengkap
Create Date: 2027-01-01
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0004_kawasan"
down_revision = "0003_backlog_lengkap"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Buat tabel kawasan/zona/koneksi dan tambah relasi pada proyek."""
    op.create_table(
        "kawasan",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("nama", sa.String(length=200), nullable=False),
        sa.Column("jenis", sa.String(length=20), nullable=False),
        sa.Column("alamat", sa.String(length=300), nullable=False),
        sa.Column("provinsi", sa.String(length=120), nullable=False),
        sa.Column("kabupaten", sa.String(length=120), nullable=False),
        sa.Column("luas_tanah_m2", sa.Float(), nullable=True),
        sa.Column("catatan", sa.String(length=2000), nullable=False),
        sa.Column("dibuat_pada", sa.DateTime(timezone=True), nullable=False),
        sa.Column("diperbarui_pada", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_kawasan_user_id", "kawasan", ["user_id"])

    op.create_table(
        "zona",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("kawasan_id", sa.Integer(), sa.ForeignKey("kawasan.id"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("nama", sa.String(length=200), nullable=False),
        sa.Column("jenis", sa.String(length=20), nullable=False),
        sa.Column("luas_m2", sa.Float(), nullable=True),
        sa.Column("posisi_x", sa.Float(), nullable=True),
        sa.Column("posisi_y", sa.Float(), nullable=True),
        sa.Column("catatan", sa.String(length=2000), nullable=False),
        sa.Column("dibuat_pada", sa.DateTime(timezone=True), nullable=False),
        sa.Column("diperbarui_pada", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_zona_kawasan_id", "zona", ["kawasan_id"])
    op.create_index("ix_zona_user_id", "zona", ["user_id"])

    op.create_table(
        "zona_koneksi",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("kawasan_id", sa.Integer(), sa.ForeignKey("kawasan.id"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("zona_a", sa.Integer(), sa.ForeignKey("zona.id"), nullable=False),
        sa.Column("zona_b", sa.Integer(), sa.ForeignKey("zona.id"), nullable=False),
        sa.Column("jenis", sa.String(length=20), nullable=False),
        sa.Column("catatan", sa.String(length=500), nullable=False),
        sa.Column("dibuat_pada", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("zona_a", "zona_b", name="uq_zona_koneksi_pair"),
    )
    op.create_index("ix_zona_koneksi_kawasan_id", "zona_koneksi", ["kawasan_id"])
    op.create_index("ix_zona_koneksi_user_id", "zona_koneksi", ["user_id"])

    with op.batch_alter_table("projects") as batch:
        batch.add_column(sa.Column("kawasan_id", sa.Integer(), nullable=True))
        batch.add_column(sa.Column("zona_id", sa.Integer(), nullable=True))
        batch.create_foreign_key(
            "fk_projects_kawasan_id", "kawasan", ["kawasan_id"], ["id"], ondelete="SET NULL"
        )
        batch.create_foreign_key(
            "fk_projects_zona_id", "zona", ["zona_id"], ["id"], ondelete="SET NULL"
        )
        batch.create_index("ix_projects_kawasan_id", ["kawasan_id"])
        batch.create_index("ix_projects_zona_id", ["zona_id"])


def downgrade() -> None:
    """Hapus relasi unit lalu tabel zona/koneksi/kawasan."""
    with op.batch_alter_table("projects") as batch:
        batch.drop_index("ix_projects_zona_id")
        batch.drop_index("ix_projects_kawasan_id")
        batch.drop_constraint("fk_projects_zona_id", type_="foreignkey")
        batch.drop_constraint("fk_projects_kawasan_id", type_="foreignkey")
        batch.drop_column("zona_id")
        batch.drop_column("kawasan_id")

    op.drop_index("ix_zona_koneksi_user_id", table_name="zona_koneksi")
    op.drop_index("ix_zona_koneksi_kawasan_id", table_name="zona_koneksi")
    op.drop_table("zona_koneksi")
    op.drop_index("ix_zona_user_id", table_name="zona")
    op.drop_index("ix_zona_kawasan_id", table_name="zona")
    op.drop_table("zona")
    op.drop_index("ix_kawasan_user_id", table_name="kawasan")
    op.drop_table("kawasan")
