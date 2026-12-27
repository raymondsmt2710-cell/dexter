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


__all__ = ["Base", "ProjectRow", "UserRow"]
