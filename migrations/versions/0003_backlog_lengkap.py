"""skema backlog lengkap: ruang kerja, revisi, berbagi, riwayat harga

Revision ID: 0003_backlog_lengkap
Revises: 0002_studi_kasus
Create Date: 2026-12-30
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0003_backlog_lengkap"
down_revision = "0002_studi_kasus"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Buat tabel ruang kerja, revisi, tautan berbagi, dan riwayat harga."""
    with op.batch_alter_table("projects") as batch:
        batch.add_column(
            sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.false())
        )

    op.create_table(
        "workspace_states",
        sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("decisions_json", sa.Text(), nullable=False),
        sa.Column("timeline_json", sa.Text(), nullable=False),
        sa.Column("parameters_json", sa.Text(), nullable=False),
        sa.Column("dibuat_pada", sa.DateTime(timezone=True), nullable=False),
        sa.Column("diperbarui_pada", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_workspace_states_user_id", "workspace_states", ["user_id"])

    op.create_table(
        "workspace_revisions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("nomor", sa.Integer(), nullable=False),
        sa.Column("catatan", sa.String(length=500), nullable=False),
        sa.Column("decisions_json", sa.Text(), nullable=False),
        sa.Column("timeline_json", sa.Text(), nullable=False),
        sa.Column("parameters_json", sa.Text(), nullable=False),
        sa.Column("dibuat_pada", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("project_id", "nomor", name="uq_workspace_revision_nomor"),
    )
    op.create_index("ix_workspace_revisions_project_id", "workspace_revisions", ["project_id"])
    op.create_index("ix_workspace_revisions_user_id", "workspace_revisions", ["user_id"])

    op.create_table(
        "share_links",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("token", sa.String(length=64), nullable=False, unique=True),
        sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("dibuat_pada", sa.DateTime(timezone=True), nullable=False),
        sa.Column("dicabut_pada", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_share_links_project_id", "share_links", ["project_id"])
    op.create_index("ix_share_links_user_id", "share_links", ["user_id"])
    op.create_index("ix_share_links_token", "share_links", ["token"], unique=True)

    op.create_table(
        "price_import_batches",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("nama_berkas", sa.String(length=200), nullable=False),
        sa.Column("format", sa.String(length=10), nullable=False),
        sa.Column("jumlah_baris", sa.Integer(), nullable=False),
        sa.Column("jumlah_ditolak", sa.Integer(), nullable=False),
        sa.Column("dibuat_pada", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_price_import_batches_user_id", "price_import_batches", ["user_id"])

    op.create_table(
        "price_entries",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "batch_id",
            sa.Integer(),
            sa.ForeignKey("price_import_batches.id"),
            nullable=False,
        ),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("material", sa.String(length=40), nullable=False),
        sa.Column("satuan", sa.String(length=20), nullable=False),
        sa.Column("wilayah", sa.String(length=120), nullable=False),
        sa.Column("harga", sa.Float(), nullable=False),
        sa.Column("sumber", sa.String(length=200), nullable=False),
        sa.Column("tanggal", sa.String(length=10), nullable=False),
        sa.Column("dibuat_pada", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_price_entries_batch_id", "price_entries", ["batch_id"])
    op.create_index("ix_price_entries_user_id", "price_entries", ["user_id"])


def downgrade() -> None:
    """Hapus tabel backlog dan kolom is_demo."""
    op.drop_index("ix_price_entries_user_id", table_name="price_entries")
    op.drop_index("ix_price_entries_batch_id", table_name="price_entries")
    op.drop_table("price_entries")
    op.drop_index("ix_price_import_batches_user_id", table_name="price_import_batches")
    op.drop_table("price_import_batches")
    op.drop_index("ix_share_links_token", table_name="share_links")
    op.drop_index("ix_share_links_user_id", table_name="share_links")
    op.drop_index("ix_share_links_project_id", table_name="share_links")
    op.drop_table("share_links")
    op.drop_index("ix_workspace_revisions_user_id", table_name="workspace_revisions")
    op.drop_index("ix_workspace_revisions_project_id", table_name="workspace_revisions")
    op.drop_table("workspace_revisions")
    op.drop_index("ix_workspace_states_user_id", table_name="workspace_states")
    op.drop_table("workspace_states")
    with op.batch_alter_table("projects") as batch:
        batch.drop_column("is_demo")
