"""Model ORM untuk penyimpanan proyek Dexter."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Basis deklaratif SQLAlchemy untuk semua tabel Dexter."""


def _now() -> datetime:
    """Waktu sekarang (UTC) untuk kolom ``dibuat_pada``."""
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
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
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


__all__ = ["Base", "ProjectRow", "StudiKasusRow", "UserRow"]
