"""Fungsi database: engine, inisialisasi tabel, akun, dan operasi proyek."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import cast

from sqlalchemy import Engine, create_engine, inspect, select, text
from sqlalchemy.orm import Session

from structcollapse.assessment.project import FungsiBangunan, ProjectInput
from structcollapse.storage.models import Base, ProjectRow, StudiKasusRow, UserRow
from structcollapse.studikasus.model import StudiKasusData

DEFAULT_URL = "sqlite:///./dexter.db"
_ALEMBIC_HEAD = "0002_studi_kasus"


def _now() -> datetime:
    """Waktu sekarang (UTC) untuk kolom ``diperbarui_pada``."""
    return datetime.now(timezone.utc)  # noqa: UP017


@dataclass(frozen=True)
class UserRecord:
    """Data akun pengguna yang dibaca dari database.

    Attributes:
        id: Id pengguna.
        email: Email unik (huruf kecil).
        nama: Nama tampilan.
        peran: Peran pengguna, mis. ``"pengguna"``.
        password_hash: Hash kata sandi (bcrypt), tidak pernah dikirim ke klien.
    """

    id: int
    email: str
    nama: str
    peran: str
    password_hash: str


def make_engine(url: str = DEFAULT_URL) -> Engine:
    """Buat engine SQLAlchemy untuk URL database.

    Args:
        url: URL database SQLAlchemy, mis. ``"sqlite:///./dexter.db"``.

    Returns:
        Engine SQLAlchemy.
    """
    return create_engine(url, future=True)


def _tambahkan_user_id_bila_perlu(engine: Engine) -> None:
    """Upgrade ringan DB Fase 1: tambah kolom ``projects.user_id`` bila belum ada."""
    inspector = inspect(engine)
    if "projects" not in inspector.get_table_names():
        return
    kolom = {c["name"] for c in inspector.get_columns("projects")}
    if "user_id" in kolom:
        return
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE projects ADD COLUMN user_id INTEGER REFERENCES users(id)"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS ix_projects_user_id ON projects (user_id)"))


def _cap_baseline_alembic(engine: Engine) -> None:
    """Tandai skema buatan aplikasi sebagai revisi head Alembic.

    ``init_db`` membuat tabel langsung lewat ORM (tanpa riwayat migrasi).
    Tanpa penanda ini, ``alembic upgrade head`` pada database yang sama akan
    gagal karena tabel ``users``/``projects``/``studi_kasus`` sudah ada. Bila
    tabel ``alembic_version`` sudah punya revisi, jangan diubah.
    """
    inspector = inspect(engine)
    tabel = set(inspector.get_table_names())
    if "alembic_version" not in tabel:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "CREATE TABLE alembic_version ("
                    "version_num VARCHAR(32) NOT NULL, "
                    "CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num))"
                )
            )
            conn.execute(
                text("INSERT INTO alembic_version (version_num) VALUES (:rev)"),
                {"rev": _ALEMBIC_HEAD},
            )
        return
    with engine.begin() as conn:
        jumlah = conn.execute(text("SELECT COUNT(*) FROM alembic_version")).scalar_one()
        if jumlah == 0:
            conn.execute(
                text("INSERT INTO alembic_version (version_num) VALUES (:rev)"),
                {"rev": _ALEMBIC_HEAD},
            )


def init_db(engine: Engine) -> None:
    """Buat semua tabel yang belum ada, upgrade kolom lama, dan cap baseline."""
    Base.metadata.create_all(engine)
    _tambahkan_user_id_bila_perlu(engine)
    _cap_baseline_alembic(engine)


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


def _row_to_user(row: UserRow) -> UserRecord:
    """Konversi baris ORM menjadi ``UserRecord``."""
    return UserRecord(
        id=row.id,
        email=row.email,
        nama=row.nama,
        peran=row.peran,
        password_hash=row.password_hash,
    )


def create_user(
    engine: Engine,
    *,
    email: str,
    nama: str,
    password_hash: str,
    peran: str = "pengguna",
) -> int:
    """Simpan akun pengguna baru dan kembalikan id-nya."""
    with Session(engine) as session:
        row = UserRow(
            email=email,
            nama=nama,
            peran=peran,
            password_hash=password_hash,
        )
        session.add(row)
        session.commit()
        session.refresh(row)
        return row.id


def get_user_by_email(engine: Engine, email: str) -> UserRecord | None:
    """Cari pengguna berdasarkan email; ``None`` bila tidak ada."""
    with Session(engine) as session:
        row = session.scalar(select(UserRow).where(UserRow.email == email))
        return None if row is None else _row_to_user(row)


def get_user_by_id(engine: Engine, user_id: int) -> UserRecord | None:
    """Cari pengguna berdasarkan id; ``None`` bila tidak ada."""
    with Session(engine) as session:
        row = session.get(UserRow, user_id)
        return None if row is None else _row_to_user(row)


def save_project(
    engine: Engine,
    project: ProjectInput,
    user_id: int | None = None,
) -> int:
    """Simpan satu proyek dan kembalikan id-nya.

    Args:
        engine: Engine SQLAlchemy.
        project: Data proyek tervalidasi.
        user_id: Pemilik proyek; ``None`` untuk proyek anonim (Fase 1).
    """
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
            user_id=user_id,
        )
        session.add(row)
        session.commit()
        session.refresh(row)
        return row.id


def get_project(engine: Engine, project_id: int) -> ProjectInput | None:
    """Ambil satu proyek berdasarkan id; ``None`` bila tidak ada."""
    record = get_project_with_owner(engine, project_id)
    return None if record is None else record[0]


def get_project_with_owner(
    engine: Engine,
    project_id: int,
) -> tuple[ProjectInput, int | None] | None:
    """Ambil proyek beserta ``user_id`` pemiliknya; ``None`` bila tidak ada."""
    with Session(engine) as session:
        row = session.get(ProjectRow, project_id)
        if row is None:
            return None
        return _row_to_project(row), row.user_id


def list_projects(engine: Engine) -> list[tuple[int, ProjectInput]]:
    """Kembalikan semua proyek sebagai ``(id, ProjectInput)``, urut id."""
    with Session(engine) as session:
        rows = session.scalars(select(ProjectRow).order_by(ProjectRow.id)).all()
        return [(row.id, _row_to_project(row)) for row in rows]


def list_projects_by_user(engine: Engine, user_id: int) -> list[tuple[int, ProjectInput]]:
    """Kembalikan proyek milik satu pengguna sebagai ``(id, ProjectInput)``, urut id."""
    with Session(engine) as session:
        rows = session.scalars(
            select(ProjectRow).where(ProjectRow.user_id == user_id).order_by(ProjectRow.id)
        ).all()
        return [(row.id, _row_to_project(row)) for row in rows]


def _row_to_studi_kasus(row: StudiKasusRow) -> StudiKasusData:
    return StudiKasusData(
        nama=row.nama,
        alamat=row.alamat,
        latitude=row.latitude,
        longitude=row.longitude,
        sumber_koordinat=row.sumber_koordinat,
        panjang_m=row.panjang_m,
        lebar_m=row.lebar_m,
        arah_hadap=row.arah_hadap,
        kemiringan=row.kemiringan,
        riwayat_banjir=row.riwayat_banjir,
        catatan=row.catatan,
    )


def save_studi_kasus(engine: Engine, data: StudiKasusData, user_id: int) -> int:
    """Simpan satu studi kasus milik pengguna dan kembalikan id-nya."""
    with Session(engine) as session:
        row = StudiKasusRow(
            user_id=user_id,
            nama=data.nama,
            alamat=data.alamat,
            latitude=data.latitude,
            longitude=data.longitude,
            sumber_koordinat=data.sumber_koordinat,
            panjang_m=data.panjang_m,
            lebar_m=data.lebar_m,
            arah_hadap=data.arah_hadap,
            kemiringan=data.kemiringan,
            riwayat_banjir=data.riwayat_banjir,
            catatan=data.catatan,
        )
        session.add(row)
        session.commit()
        session.refresh(row)
        return row.id


def get_studi_kasus(engine: Engine, studi_id: int) -> tuple[StudiKasusData, int] | None:
    """Ambil satu studi kasus beserta ``user_id`` pemiliknya; ``None`` bila tidak ada."""
    with Session(engine) as session:
        row = session.get(StudiKasusRow, studi_id)
        if row is None:
            return None
        return _row_to_studi_kasus(row), row.user_id


def get_studi_kasus_row(engine: Engine, studi_id: int) -> dict[str, datetime] | None:
    """Ambil metadata waktu satu studi kasus; ``None`` bila tidak ada."""
    with Session(engine) as session:
        row = session.get(StudiKasusRow, studi_id)
        if row is None:
            return None
        return {"dibuat_pada": row.dibuat_pada, "diperbarui_pada": row.diperbarui_pada}


def list_studi_kasus_by_user(engine: Engine, user_id: int) -> list[tuple[int, StudiKasusData]]:
    """Kembalikan studi kasus milik satu pengguna, terbaru dulu (id menurun)."""
    with Session(engine) as session:
        rows = session.scalars(
            select(StudiKasusRow)
            .where(StudiKasusRow.user_id == user_id)
            .order_by(StudiKasusRow.id.desc())
        ).all()
        return [(row.id, _row_to_studi_kasus(row)) for row in rows]


def update_studi_kasus(
    engine: Engine,
    studi_id: int,
    patch: dict[str, object],
) -> StudiKasusData | None:
    """Terapkan subset perubahan tervalidasi; ``None`` bila studi tidak ada.

    Bila ``latitude`` dan ``longitude`` diisi ``None`` berpasangan, koordinat
    dan ``sumber_koordinat`` ikut dikosongkan.
    """
    with Session(engine) as session:
        row = session.get(StudiKasusRow, studi_id)
        if row is None:
            return None
        for field in (
            "nama",
            "alamat",
            "catatan",
            "panjang_m",
            "lebar_m",
            "arah_hadap",
            "kemiringan",
            "riwayat_banjir",
        ):
            if field in patch:
                setattr(row, field, patch[field])
        if "latitude" in patch and "longitude" in patch:
            row.latitude = cast(float | None, patch["latitude"])
            row.longitude = cast(float | None, patch["longitude"])
            if row.latitude is None:
                row.sumber_koordinat = None
            else:
                row.sumber_koordinat = "koreksi"
        row.diperbarui_pada = _now()
        session.commit()
        session.refresh(row)
        return _row_to_studi_kasus(row)


def delete_studi_kasus(engine: Engine, studi_id: int) -> bool:
    """Hapus permanen satu studi kasus; ``True`` bila baris terhapus."""
    with Session(engine) as session:
        row = session.get(StudiKasusRow, studi_id)
        if row is None:
            return False
        session.delete(row)
        session.commit()
        return True


__all__ = [
    "DEFAULT_URL",
    "UserRecord",
    "create_user",
    "delete_studi_kasus",
    "get_project",
    "get_project_with_owner",
    "get_studi_kasus",
    "get_studi_kasus_row",
    "get_user_by_email",
    "get_user_by_id",
    "init_db",
    "list_projects",
    "list_projects_by_user",
    "list_studi_kasus_by_user",
    "make_engine",
    "save_project",
    "save_studi_kasus",
    "update_studi_kasus",
]
