"""Fungsi database: engine, inisialisasi tabel, dan operasi proyek."""

from __future__ import annotations

from typing import cast

from sqlalchemy import Engine, create_engine, select
from sqlalchemy.orm import Session

from structcollapse.assessment.project import FungsiBangunan, ProjectInput
from structcollapse.storage.models import Base, ProjectRow

DEFAULT_URL = "sqlite:///./dexter.db"


def make_engine(url: str = DEFAULT_URL) -> Engine:
    """Buat engine SQLAlchemy untuk URL database.

    Args:
        url: URL database SQLAlchemy, mis. ``"sqlite:///./dexter.db"``.

    Returns:
        Engine SQLAlchemy.
    """
    return create_engine(url, future=True)


def init_db(engine: Engine) -> None:
    """Buat semua tabel yang belum ada."""
    Base.metadata.create_all(engine)


def _row_to_project(row: ProjectRow) -> ProjectInput:
    """Konversi baris ORM menjadi ``ProjectInput``."""
    return ProjectInput(
        nama=row.nama,
        fungsi=cast(FungsiBangunan, row.fungsi),
        provinsi=row.provinsi,
        kabupaten=row.kabupaten,
        luas_m2=row.luas_m2,
        jumlah_lantai=row.jumlah_lantai,
        tinggi_lantai_m=row.tinggi_lantai_m,
        sistem_struktur=row.sistem_struktur,
        catatan=row.catatan,
    )


def save_project(engine: Engine, project: ProjectInput) -> int:
    """Simpan satu proyek dan kembalikan id-nya."""
    with Session(engine) as session:
        row = ProjectRow(
            nama=project.nama,
            fungsi=project.fungsi,
            provinsi=project.provinsi,
            kabupaten=project.kabupaten,
            luas_m2=project.luas_m2,
            jumlah_lantai=project.jumlah_lantai,
            tinggi_lantai_m=project.tinggi_lantai_m,
            sistem_struktur=project.sistem_struktur,
            catatan=project.catatan,
        )
        session.add(row)
        session.commit()
        session.refresh(row)
        return row.id


def get_project(engine: Engine, project_id: int) -> ProjectInput | None:
    """Ambil satu proyek berdasarkan id; ``None`` bila tidak ada."""
    with Session(engine) as session:
        row = session.get(ProjectRow, project_id)
        return None if row is None else _row_to_project(row)


def list_projects(engine: Engine) -> list[tuple[int, ProjectInput]]:
    """Kembalikan semua proyek sebagai ``(id, ProjectInput)``, urut id."""
    with Session(engine) as session:
        rows = session.scalars(select(ProjectRow).order_by(ProjectRow.id)).all()
        return [(row.id, _row_to_project(row)) for row in rows]


__all__ = [
    "DEFAULT_URL",
    "get_project",
    "init_db",
    "list_projects",
    "make_engine",
    "save_project",
]
