"""Model ORM untuk penyimpanan proyek dan ruang kerja Dexter."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Basis deklaratif SQLAlchemy untuk semua tabel Dexter."""


def _now() -> datetime:
    """Waktu sekarang (UTC) untuk kolom waktu."""
    # timezone.utc (bukan datetime.UTC) agar tetap jalan di Python 3.10,
    # sementara ruff di target py312 menyarankan UP017.
    return datetime.now(timezone.utc)  # noqa: UP017


class UserRow(Base):
    """Baris tabel ``users``: akun pengguna Dexter."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True, nullable=False)
    nama: Mapped[str] = mapped_column(String(120), nullable=False)
    peran: Mapped[str] = mapped_column(String(40), nullable=False, default="pengguna")
    password_hash: Mapped[str] = mapped_column(String(200), nullable=False)
    dibuat_pada: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )


class ProjectRow(Base):
    """Baris tabel ``projects``: satu proyek pengguna."""

    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nama: Mapped[str] = mapped_column(String(200), nullable=False)
    fungsi: Mapped[str] = mapped_column(String(40), nullable=False)
    provinsi: Mapped[str] = mapped_column(String(120), nullable=False)
    kabupaten: Mapped[str] = mapped_column(String(120), nullable=False)
    luas_m2: Mapped[float] = mapped_column(Float, nullable=False)
    jumlah_lantai: Mapped[int] = mapped_column(Integer, nullable=False)
    tinggi_lantai_m: Mapped[float] = mapped_column(Float, nullable=False)
    sistem_struktur: Mapped[str] = mapped_column(String(80), nullable=False)
    catatan: Mapped[str] = mapped_column(String(2000), nullable=False, default="")
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    kawasan_id: Mapped[int | None] = mapped_column(
        ForeignKey("kawasan.id", ondelete="SET NULL"), nullable=True, index=True
    )
    zona_id: Mapped[int | None] = mapped_column(
        ForeignKey("zona.id", ondelete="SET NULL"), nullable=True, index=True
    )
    dibuat_pada: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )


class KawasanRow(Base):
    """Baris tabel ``kawasan``: wadah tapak multi-unit milik pengguna."""

    __tablename__ = "kawasan"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    nama: Mapped[str] = mapped_column(String(200), nullable=False)
    jenis: Mapped[str] = mapped_column(String(20), nullable=False)
    alamat: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    provinsi: Mapped[str] = mapped_column(String(120), nullable=False)
    kabupaten: Mapped[str] = mapped_column(String(120), nullable=False)
    luas_tanah_m2: Mapped[float | None] = mapped_column(Float, nullable=True)
    catatan: Mapped[str] = mapped_column(String(2000), nullable=False, default="")
    dibuat_pada: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )
    diperbarui_pada: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )


class ZonaRow(Base):
    """Baris tabel ``zona``: sub-wilayah fungsional di dalam kawasan."""

    __tablename__ = "zona"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    kawasan_id: Mapped[int] = mapped_column(
        ForeignKey("kawasan.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    nama: Mapped[str] = mapped_column(String(200), nullable=False)
    jenis: Mapped[str] = mapped_column(String(20), nullable=False)
    luas_m2: Mapped[float | None] = mapped_column(Float, nullable=True)
    posisi_x: Mapped[float | None] = mapped_column(Float, nullable=True)
    posisi_y: Mapped[float | None] = mapped_column(Float, nullable=True)
    catatan: Mapped[str] = mapped_column(String(2000), nullable=False, default="")
    dibuat_pada: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )
    diperbarui_pada: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )


class ZonaKoneksiRow(Base):
    """Baris tabel ``zona_koneksi``: adjacency antarzona dalam satu kawasan."""

    __tablename__ = "zona_koneksi"
    __table_args__ = (UniqueConstraint("zona_a", "zona_b", name="uq_zona_koneksi_pair"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    kawasan_id: Mapped[int] = mapped_column(
        ForeignKey("kawasan.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    zona_a: Mapped[int] = mapped_column(ForeignKey("zona.id", ondelete="CASCADE"), nullable=False)
    zona_b: Mapped[int] = mapped_column(ForeignKey("zona.id", ondelete="CASCADE"), nullable=False)
    jenis: Mapped[str] = mapped_column(String(20), nullable=False)
    catatan: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    dibuat_pada: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )


class StudiKasusRow(Base):
    """Baris tabel ``studi_kasus``: satu studi kasus rumah milik pengguna."""

    __tablename__ = "studi_kasus"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    nama: Mapped[str] = mapped_column(String(120), nullable=False)
    alamat: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    sumber_koordinat: Mapped[str | None] = mapped_column(String(20), nullable=True)
    panjang_m: Mapped[float] = mapped_column(Float, nullable=False)
    lebar_m: Mapped[float] = mapped_column(Float, nullable=False)
    arah_hadap: Mapped[str] = mapped_column(String(20), nullable=False)
    kemiringan: Mapped[str] = mapped_column(String(20), nullable=False)
    riwayat_banjir: Mapped[str] = mapped_column(String(20), nullable=False)
    catatan: Mapped[str] = mapped_column(String(2000), nullable=False, default="")
    dibuat_pada: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )
    diperbarui_pada: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )


class WorkspaceStateRow(Base):
    """Keadaan ruang kerja proyek: keputusan, checklist, dan parameter."""

    __tablename__ = "workspace_states"

    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id"), primary_key=True, nullable=False
    )
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    decisions_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    timeline_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    parameters_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    dibuat_pada: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )
    diperbarui_pada: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )


class WorkspaceRevisionRow(Base):
    """Riwayat revisi ruang kerja (snapshot penuh per nomor revisi)."""

    __tablename__ = "workspace_revisions"
    __table_args__ = (UniqueConstraint("project_id", "nomor", name="uq_workspace_revision_nomor"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    nomor: Mapped[int] = mapped_column(Integer, nullable=False)
    catatan: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    decisions_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    timeline_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    parameters_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    dibuat_pada: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )


class ShareLinkRow(Base):
    """Tautan baca-saja untuk ringkasan ruang kerja proyek."""

    __tablename__ = "share_links"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    token: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    dibuat_pada: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )
    dicabut_pada: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PriceImportBatchRow(Base):
    """Satu batch impor harga daerah milik pengguna."""

    __tablename__ = "price_import_batches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    nama_berkas: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    format: Mapped[str] = mapped_column(String(10), nullable=False)
    jumlah_baris: Mapped[int] = mapped_column(Integer, nullable=False)
    jumlah_ditolak: Mapped[int] = mapped_column(Integer, nullable=False)
    dibuat_pada: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )


class PriceEntryRow(Base):
    """Satu harga satuan tervalidasi di dalam batch impor."""

    __tablename__ = "price_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    batch_id: Mapped[int] = mapped_column(
        ForeignKey("price_import_batches.id"), nullable=False, index=True
    )
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    material: Mapped[str] = mapped_column(String(40), nullable=False)
    satuan: Mapped[str] = mapped_column(String(20), nullable=False)
    wilayah: Mapped[str] = mapped_column(String(120), nullable=False)
    harga: Mapped[float] = mapped_column(Float, nullable=False)
    sumber: Mapped[str] = mapped_column(String(200), nullable=False)
    tanggal: Mapped[str] = mapped_column(String(10), nullable=False)
    dibuat_pada: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )


__all__ = [
    "Base",
    "KawasanRow",
    "PriceEntryRow",
    "PriceImportBatchRow",
    "ProjectRow",
    "ShareLinkRow",
    "StudiKasusRow",
    "UserRow",
    "WorkspaceRevisionRow",
    "WorkspaceStateRow",
    "ZonaKoneksiRow",
    "ZonaRow",
]
