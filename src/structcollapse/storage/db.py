"""Fungsi database: engine, inisialisasi tabel, akun, dan operasi proyek."""

from __future__ import annotations

import json
import secrets
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, cast

from sqlalchemy import Engine, create_engine, delete, func, inspect, select, text, update
from sqlalchemy.orm import Session

from structcollapse.assessment.kawasan import KawasanInput, ZonaInput, ZonaKoneksiInput
from structcollapse.assessment.project import FungsiBangunan, ProjectInput
from structcollapse.estimate.prices import PriceItem
from structcollapse.storage.models import (
    Base,
    KawasanRow,
    PriceEntryRow,
    PriceImportBatchRow,
    ProjectRow,
    ShareLinkRow,
    StudiKasusRow,
    UserRow,
    WorkspaceRevisionRow,
    WorkspaceStateRow,
    ZonaKoneksiRow,
    ZonaRow,
)
from structcollapse.studikasus.model import StudiKasusData

DEFAULT_URL = "sqlite:///./dexter.db"
_ALEMBIC_HEAD = "0004_kawasan"
_REVISI_APP_LAMA = {"0001_dexter_awal", "0002_studi_kasus", "0003_backlog_lengkap"}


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


def _tambahkan_is_demo_bila_perlu(engine: Engine) -> None:
    """Upgrade ringan DB lama: tambah kolom ``projects.is_demo`` bila belum ada."""
    inspector = inspect(engine)
    if "projects" not in inspector.get_table_names():
        return
    kolom = {c["name"] for c in inspector.get_columns("projects")}
    if "is_demo" in kolom:
        return
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE projects ADD COLUMN is_demo BOOLEAN NOT NULL DEFAULT 0"))


def _tambahkan_kawasan_id_bila_perlu(engine: Engine) -> None:
    """Upgrade ringan DB lama: tambah kolom ``projects.kawasan_id`` bila belum ada."""
    inspector = inspect(engine)
    if "projects" not in inspector.get_table_names():
        return
    kolom = {c["name"] for c in inspector.get_columns("projects")}
    if "kawasan_id" in kolom:
        return
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE projects ADD COLUMN kawasan_id INTEGER"))
        conn.execute(
            text("CREATE INDEX IF NOT EXISTS ix_projects_kawasan_id ON projects (kawasan_id)")
        )


def _tambahkan_zona_id_bila_perlu(engine: Engine) -> None:
    """Upgrade ringan DB lama: tambah kolom ``projects.zona_id`` bila belum ada."""
    inspector = inspect(engine)
    if "projects" not in inspector.get_table_names():
        return
    kolom = {c["name"] for c in inspector.get_columns("projects")}
    if "zona_id" in kolom:
        return
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE projects ADD COLUMN zona_id INTEGER"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS ix_projects_zona_id ON projects (zona_id)"))


def _cap_baseline_alembic(engine: Engine) -> None:
    """Tandai skema buatan aplikasi sebagai revisi head Alembic.

    ``init_db`` membuat tabel langsung lewat ORM (tanpa riwayat migrasi).
    Tanpa penanda ini, ``alembic upgrade head`` pada database yang sama akan
    gagal karena tabel sudah ada. Bila ``alembic_version`` berisi revisi
    aplikasi lama (0001/0002), naikkan ke head karena ``create_all`` sudah
    membuat semua tabel baru. Revisi lain (buatan migrasi) tidak diubah.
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
            return
        versi = conn.execute(text("SELECT version_num FROM alembic_version")).scalars().all()
        if len(versi) == 1 and versi[0] in _REVISI_APP_LAMA:
            conn.execute(
                text("UPDATE alembic_version SET version_num = :rev"),
                {"rev": _ALEMBIC_HEAD},
            )


def init_db(engine: Engine) -> None:
    """Buat semua tabel yang belum ada, upgrade kolom lama, dan cap baseline."""
    Base.metadata.create_all(engine)
    _tambahkan_user_id_bila_perlu(engine)
    _tambahkan_is_demo_bila_perlu(engine)
    _tambahkan_kawasan_id_bila_perlu(engine)
    _tambahkan_zona_id_bila_perlu(engine)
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
    *,
    is_demo: bool = False,
    kawasan_id: int | None = None,
    zona_id: int | None = None,
) -> int:
    """Simpan satu proyek dan kembalikan id-nya.

    Args:
        engine: Engine SQLAlchemy.
        project: Data proyek tervalidasi.
        user_id: Pemilik proyek; ``None`` untuk proyek anonim (Fase 1).
        is_demo: Tandai proyek sebagai data contoh; tidak muncul di daftar
            proyek pengguna bawaan dan tidak dapat diekspor sebagai proyek asli.
        kawasan_id: Kawasan pemilik unit, atau ``None`` untuk proyek mandiri.
        zona_id: Zona di dalam kawasan untuk unit ini, opsional.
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
            is_demo=is_demo,
            kawasan_id=kawasan_id,
            zona_id=zona_id,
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


def is_project_demo(engine: Engine, project_id: int) -> bool:
    """``True`` bila proyek bertanda data contoh."""
    with Session(engine) as session:
        row = session.get(ProjectRow, project_id)
        return bool(row is not None and row.is_demo)


def list_projects_by_user(
    engine: Engine,
    user_id: int,
    *,
    termasuk_demo: bool = False,
) -> list[tuple[int, ProjectInput]]:
    """Kembalikan proyek milik satu pengguna sebagai ``(id, ProjectInput)``, urut id.

    Proyek bertanda ``is_demo`` tidak disertakan kecuali ``termasuk_demo``.
    """
    with Session(engine) as session:
        query = select(ProjectRow).where(ProjectRow.user_id == user_id)
        if not termasuk_demo:
            query = query.where(ProjectRow.is_demo.is_(False))
        rows = session.scalars(query.order_by(ProjectRow.id)).all()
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


@dataclass(frozen=True)
class WorkspaceStateRecord:
    """Keadaan ruang kerja proyek yang tersimpan."""

    project_id: int
    user_id: int
    decisions: list[dict[str, Any]]
    timeline: list[dict[str, Any]]
    parameters: dict[str, Any]
    updated_at: datetime
    nomor_revisi: int


@dataclass(frozen=True)
class WorkspaceRevisionRecord:
    """Satu snapshot revisi ruang kerja."""

    id: int
    nomor: int
    catatan: str
    decisions: list[dict[str, Any]]
    timeline: list[dict[str, Any]]
    parameters: dict[str, Any]
    dibuat_pada: datetime


@dataclass(frozen=True)
class ShareLinkRecord:
    """Tautan berbagi baca-saja sebuah proyek."""

    id: int
    token: str
    project_id: int
    user_id: int
    dibuat_pada: datetime
    dicabut_pada: datetime | None


@dataclass(frozen=True)
class PriceImportBatchRecord:
    """Metadata satu batch impor harga."""

    id: int
    nama_berkas: str
    format: str
    jumlah_baris: int
    jumlah_ditolak: int
    dibuat_pada: datetime


def _json_list(teks: str) -> list[dict[str, Any]]:
    """Decode JSON list-of-object dengan aman; data rusak menjadi list kosong."""
    try:
        data: Any = json.loads(teks)
    except (TypeError, ValueError):
        return []
    if not isinstance(data, list):
        return []
    return [dict(item) for item in data if isinstance(item, Mapping)]


def _json_dict(teks: str) -> dict[str, Any]:
    """Decode JSON object dengan aman; data rusak menjadi dict kosong."""
    try:
        data: Any = json.loads(teks)
    except (TypeError, ValueError):
        return {}
    if not isinstance(data, Mapping):
        return {}
    return {str(key): value for key, value in data.items()}


def _dump_json(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def _nomor_revisi_terakhir(session: Session, project_id: int) -> int:
    nomor = session.scalar(
        select(func.max(WorkspaceRevisionRow.nomor)).where(
            WorkspaceRevisionRow.project_id == project_id
        )
    )
    return int(nomor or 0)


def _row_to_workspace(row: WorkspaceStateRow, nomor_revisi: int) -> WorkspaceStateRecord:
    return WorkspaceStateRecord(
        project_id=row.project_id,
        user_id=row.user_id,
        decisions=_json_list(row.decisions_json),
        timeline=_json_list(row.timeline_json),
        parameters=_json_dict(row.parameters_json),
        updated_at=row.diperbarui_pada,
        nomor_revisi=nomor_revisi,
    )


def baca_ruang_kerja(engine: Engine, project_id: int) -> WorkspaceStateRecord | None:
    """Ambil keadaan ruang kerja suatu proyek; ``None`` bila belum ada."""
    with Session(engine) as session:
        row = session.get(WorkspaceStateRow, project_id)
        if row is None:
            return None
        return _row_to_workspace(row, _nomor_revisi_terakhir(session, project_id))


def simpan_ruang_kerja(
    engine: Engine,
    project_id: int,
    user_id: int,
    *,
    decisions: Sequence[Mapping[str, Any]],
    timeline: Sequence[Mapping[str, Any]],
    parameters: Mapping[str, Any],
    catatan: str = "",
    paksa_revisi: bool = False,
) -> tuple[WorkspaceStateRecord, int | None]:
    """Simpan keadaan ruang kerja dan buat revisi bila isinya berubah.

    Returns:
        ``(state, nomor_revisi_baru)``; ``nomor_revisi_baru`` bernilai ``None``
        bila keadaan sama persis dan tidak ada revisi baru.
    """
    decisions_json = _dump_json([dict(item) for item in decisions])
    timeline_json = _dump_json([dict(item) for item in timeline])
    parameters_json = _dump_json(dict(parameters))
    catatan_bersih = " ".join(catatan.split())[:500]
    with Session(engine) as session:
        row = session.get(WorkspaceStateRow, project_id)
        if row is not None and row.user_id != user_id:
            raise PermissionError("Ruang kerja proyek ini milik pengguna lain.")
        if row is None:
            row = WorkspaceStateRow(
                project_id=project_id,
                user_id=user_id,
                decisions_json=decisions_json,
                timeline_json=timeline_json,
                parameters_json=parameters_json,
                dibuat_pada=_now(),
                diperbarui_pada=_now(),
            )
            session.add(row)
            nomor_baru = 1
            session.add(
                WorkspaceRevisionRow(
                    project_id=project_id,
                    user_id=user_id,
                    nomor=nomor_baru,
                    catatan=catatan_bersih or "Revisi awal",
                    decisions_json=decisions_json,
                    timeline_json=timeline_json,
                    parameters_json=parameters_json,
                )
            )
            session.commit()
            session.refresh(row)
            return _row_to_workspace(row, nomor_baru), nomor_baru

        berubah = (
            row.decisions_json != decisions_json
            or row.timeline_json != timeline_json
            or row.parameters_json != parameters_json
        )
        if not berubah and not paksa_revisi:
            return (
                _row_to_workspace(row, _nomor_revisi_terakhir(session, project_id)),
                None,
            )
        row.decisions_json = decisions_json
        row.timeline_json = timeline_json
        row.parameters_json = parameters_json
        row.diperbarui_pada = _now()
        nomor_baru = _nomor_revisi_terakhir(session, project_id) + 1
        session.add(
            WorkspaceRevisionRow(
                project_id=project_id,
                user_id=user_id,
                nomor=nomor_baru,
                catatan=catatan_bersih or "Pembaruan ruang kerja",
                decisions_json=decisions_json,
                timeline_json=timeline_json,
                parameters_json=parameters_json,
            )
        )
        session.commit()
        session.refresh(row)
        return _row_to_workspace(row, nomor_baru), nomor_baru


def _row_to_revisi(row: WorkspaceRevisionRow) -> WorkspaceRevisionRecord:
    return WorkspaceRevisionRecord(
        id=row.id,
        nomor=row.nomor,
        catatan=row.catatan,
        decisions=_json_list(row.decisions_json),
        timeline=_json_list(row.timeline_json),
        parameters=_json_dict(row.parameters_json),
        dibuat_pada=row.dibuat_pada,
    )


def daftar_revisi_ruang_kerja(engine: Engine, project_id: int) -> list[WorkspaceRevisionRecord]:
    """Daftar revisi ruang kerja, terbaru lebih dulu."""
    with Session(engine) as session:
        rows = session.scalars(
            select(WorkspaceRevisionRow)
            .where(WorkspaceRevisionRow.project_id == project_id)
            .order_by(WorkspaceRevisionRow.nomor.desc())
        ).all()
        return [_row_to_revisi(row) for row in rows]


def ambil_revisi_ruang_kerja(
    engine: Engine,
    project_id: int,
    nomor: int,
) -> WorkspaceRevisionRecord | None:
    """Ambil satu revisi berdasarkan nomornya; ``None`` bila tidak ada."""
    with Session(engine) as session:
        row = session.scalar(
            select(WorkspaceRevisionRow).where(
                WorkspaceRevisionRow.project_id == project_id,
                WorkspaceRevisionRow.nomor == nomor,
            )
        )
        return None if row is None else _row_to_revisi(row)


def pulihkan_revisi_ruang_kerja(
    engine: Engine,
    project_id: int,
    user_id: int,
    nomor: int,
) -> tuple[WorkspaceStateRecord, int] | None:
    """Pulihkan revisi menjadi keadaan baru dan catat sebagai revisi baru."""
    revisi = ambil_revisi_ruang_kerja(engine, project_id, nomor)
    if revisi is None:
        return None
    state, nomor_baru = simpan_ruang_kerja(
        engine,
        project_id,
        user_id,
        decisions=revisi.decisions,
        timeline=revisi.timeline,
        parameters=revisi.parameters,
        catatan=f"Pulihkan revisi #{nomor}",
        paksa_revisi=True,
    )
    assert nomor_baru is not None
    return state, nomor_baru


def _row_to_share(row: ShareLinkRow) -> ShareLinkRecord:
    return ShareLinkRecord(
        id=row.id,
        token=row.token,
        project_id=row.project_id,
        user_id=row.user_id,
        dibuat_pada=row.dibuat_pada,
        dicabut_pada=row.dicabut_pada,
    )


def buat_tautan_bagikan(
    engine: Engine,
    project_id: int,
    user_id: int,
) -> ShareLinkRecord:
    """Buat token baca-saja acak baru untuk proyek milik pengguna."""
    with Session(engine) as session:
        row = ShareLinkRow(
            token=secrets.token_urlsafe(24),
            project_id=project_id,
            user_id=user_id,
        )
        session.add(row)
        session.commit()
        session.refresh(row)
        return _row_to_share(row)


def daftar_tautan_bagikan(
    engine: Engine,
    project_id: int,
    user_id: int | None = None,
) -> list[ShareLinkRecord]:
    """Daftar tautan berbagi suatu proyek, terbaru dulu."""
    with Session(engine) as session:
        query = select(ShareLinkRow).where(ShareLinkRow.project_id == project_id)
        if user_id is not None:
            query = query.where(ShareLinkRow.user_id == user_id)
        rows = session.scalars(query.order_by(ShareLinkRow.id.desc())).all()
        return [_row_to_share(row) for row in rows]


def cabut_tautan_bagikan(
    engine: Engine,
    project_id: int,
    share_id: int,
    user_id: int,
) -> bool:
    """Cabut tautan milik pengguna; ``True`` bila tautan ditemukan dan dicabut."""
    with Session(engine) as session:
        row = session.get(ShareLinkRow, share_id)
        if row is None or row.project_id != project_id or row.user_id != user_id:
            return False
        if row.dicabut_pada is None:
            row.dicabut_pada = _now()
            session.commit()
        return True


def ambil_tautan_bagikan(engine: Engine, token: str) -> ShareLinkRecord | None:
    """Ambil tautan berbagi yang masih aktif; ``None`` bila tidak ada/dicabut."""
    with Session(engine) as session:
        row = session.scalar(
            select(ShareLinkRow).where(
                ShareLinkRow.token == token,
                ShareLinkRow.dicabut_pada.is_(None),
            )
        )
        return None if row is None else _row_to_share(row)


def simpan_impor_harga(
    engine: Engine,
    *,
    user_id: int,
    nama_berkas: str,
    format: str,
    prices: Sequence[PriceItem],
    jumlah_ditolak: int,
) -> int:
    """Simpan batch dan entri harga tervalidasi milik pengguna."""
    nama = nama_berkas.strip()[:200]
    with Session(engine) as session:
        batch = PriceImportBatchRow(
            user_id=user_id,
            nama_berkas=nama,
            format=format.strip().lower()[:10],
            jumlah_baris=len(prices),
            jumlah_ditolak=jumlah_ditolak,
        )
        session.add(batch)
        session.flush()
        for price in prices:
            session.add(
                PriceEntryRow(
                    batch_id=batch.id,
                    user_id=user_id,
                    material=price.material,
                    satuan=price.satuan,
                    wilayah=price.wilayah,
                    harga=price.harga,
                    sumber=price.sumber,
                    tanggal=price.tanggal,
                )
            )
        session.commit()
        return batch.id


def _row_to_batch(row: PriceImportBatchRow) -> PriceImportBatchRecord:
    return PriceImportBatchRecord(
        id=row.id,
        nama_berkas=row.nama_berkas,
        format=row.format,
        jumlah_baris=row.jumlah_baris,
        jumlah_ditolak=row.jumlah_ditolak,
        dibuat_pada=row.dibuat_pada,
    )


def daftar_batch_harga(engine: Engine, user_id: int) -> list[PriceImportBatchRecord]:
    """Riwayat batch impor harga milik pengguna, terbaru dulu."""
    with Session(engine) as session:
        rows = session.scalars(
            select(PriceImportBatchRow)
            .where(PriceImportBatchRow.user_id == user_id)
            .order_by(PriceImportBatchRow.id.desc())
        ).all()
        return [_row_to_batch(row) for row in rows]


def ambil_batch_harga(
    engine: Engine,
    batch_id: int,
    user_id: int,
) -> tuple[PriceImportBatchRecord, list[PriceItem]] | None:
    """Ambil satu batch beserta harganya milik pengguna; ``None`` bila tidak ada."""
    with Session(engine) as session:
        batch = session.scalar(
            select(PriceImportBatchRow).where(
                PriceImportBatchRow.id == batch_id,
                PriceImportBatchRow.user_id == user_id,
            )
        )
        if batch is None:
            return None
        entries = session.scalars(
            select(PriceEntryRow)
            .where(PriceEntryRow.batch_id == batch_id)
            .order_by(PriceEntryRow.id)
        ).all()
        prices = [
            PriceItem(
                material=entry.material,
                satuan=entry.satuan,
                wilayah=entry.wilayah,
                harga=entry.harga,
                sumber=entry.sumber,
                tanggal=entry.tanggal,
            )
            for entry in entries
        ]
        return _row_to_batch(batch), prices


@dataclass(frozen=True)
class KawasanRecord:
    """Kawasan yang tersimpan beserta pemilik dan waktunya."""

    id: int
    user_id: int
    data: KawasanInput
    dibuat_pada: datetime
    diperbarui_pada: datetime


@dataclass(frozen=True)
class ZonaRecord:
    """Zona tersimpan di dalam kawasan."""

    id: int
    kawasan_id: int
    user_id: int
    data: ZonaInput
    dibuat_pada: datetime
    diperbarui_pada: datetime


@dataclass(frozen=True)
class ZonaKoneksiRecord:
    """Koneksi/adjacency antarzona yang tersimpan."""

    id: int
    kawasan_id: int
    user_id: int
    zona_a: int
    zona_b: int
    jenis: str
    catatan: str
    dibuat_pada: datetime


@dataclass(frozen=True)
class ProjectMeta:
    """Metadata proyek: pemilik, status demo, kawasan, dan zona."""

    id: int
    project: ProjectInput
    user_id: int | None
    is_demo: bool
    kawasan_id: int | None
    kawasan_nama: str | None
    zona_id: int | None
    zona_nama: str | None


def _row_to_kawasan(row: KawasanRow) -> KawasanRecord:
    return KawasanRecord(
        id=row.id,
        user_id=row.user_id,
        data=KawasanInput(
            nama=row.nama,
            jenis=cast(Any, row.jenis),
            alamat=row.alamat,
            provinsi=row.provinsi,
            kabupaten=row.kabupaten,
            luas_tanah_m2=row.luas_tanah_m2,
            catatan=row.catatan,
        ),
        dibuat_pada=row.dibuat_pada,
        diperbarui_pada=row.diperbarui_pada,
    )


def _row_to_zona(row: ZonaRow) -> ZonaRecord:
    return ZonaRecord(
        id=row.id,
        kawasan_id=row.kawasan_id,
        user_id=row.user_id,
        data=ZonaInput(
            nama=row.nama,
            jenis=cast(Any, row.jenis),
            luas_m2=row.luas_m2,
            posisi_x=row.posisi_x,
            posisi_y=row.posisi_y,
            catatan=row.catatan,
        ),
        dibuat_pada=row.dibuat_pada,
        diperbarui_pada=row.diperbarui_pada,
    )


def _row_to_koneksi(row: ZonaKoneksiRow) -> ZonaKoneksiRecord:
    return ZonaKoneksiRecord(
        id=row.id,
        kawasan_id=row.kawasan_id,
        user_id=row.user_id,
        zona_a=row.zona_a,
        zona_b=row.zona_b,
        jenis=row.jenis,
        catatan=row.catatan,
        dibuat_pada=row.dibuat_pada,
    )


def _row_to_project_meta(
    row: ProjectRow,
    kawasan_nama: str | None,
    zona_nama: str | None,
) -> ProjectMeta:
    return ProjectMeta(
        id=row.id,
        project=_row_to_project(row),
        user_id=row.user_id,
        is_demo=bool(row.is_demo),
        kawasan_id=row.kawasan_id,
        kawasan_nama=kawasan_nama,
        zona_id=row.zona_id,
        zona_nama=zona_nama,
    )


def get_project_meta(engine: Engine, project_id: int) -> ProjectMeta | None:
    """Ambil proyek beserta kawasan dan zona (bila ada)."""
    with Session(engine) as session:
        row = session.execute(
            select(ProjectRow, KawasanRow.nama, ZonaRow.nama)
            .outerjoin(KawasanRow, ProjectRow.kawasan_id == KawasanRow.id)
            .outerjoin(ZonaRow, ProjectRow.zona_id == ZonaRow.id)
            .where(ProjectRow.id == project_id)
        ).first()
        if row is None:
            return None
        project_row, kawasan_nama, zona_nama = row
        return _row_to_project_meta(project_row, kawasan_nama, zona_nama)


def list_projects_meta_by_user(
    engine: Engine,
    user_id: int,
    *,
    termasuk_demo: bool = False,
) -> list[ProjectMeta]:
    """Daftar proyek milik pengguna beserta metadata kawasan/zona, urut id."""
    with Session(engine) as session:
        query = (
            select(ProjectRow, KawasanRow.nama, ZonaRow.nama)
            .outerjoin(KawasanRow, ProjectRow.kawasan_id == KawasanRow.id)
            .outerjoin(ZonaRow, ProjectRow.zona_id == ZonaRow.id)
            .where(ProjectRow.user_id == user_id)
        )
        if not termasuk_demo:
            query = query.where(ProjectRow.is_demo.is_(False))
        rows = session.execute(query.order_by(ProjectRow.id)).all()
        return [
            _row_to_project_meta(project_row, kawasan_nama, zona_nama)
            for project_row, kawasan_nama, zona_nama in rows
        ]


def list_projects_by_kawasan(engine: Engine, kawasan_id: int) -> list[tuple[int, ProjectInput]]:
    """Daftar unit proyek dalam satu kawasan, urut id."""
    with Session(engine) as session:
        rows = session.scalars(
            select(ProjectRow).where(ProjectRow.kawasan_id == kawasan_id).order_by(ProjectRow.id)
        ).all()
        return [(row.id, _row_to_project(row)) for row in rows]


def list_projects_meta_by_kawasan(engine: Engine, kawasan_id: int) -> list[ProjectMeta]:
    """Daftar metadata unit dalam satu kawasan (termasuk zona), urut id."""
    with Session(engine) as session:
        rows = session.execute(
            select(ProjectRow, KawasanRow.nama, ZonaRow.nama)
            .outerjoin(KawasanRow, ProjectRow.kawasan_id == KawasanRow.id)
            .outerjoin(ZonaRow, ProjectRow.zona_id == ZonaRow.id)
            .where(ProjectRow.kawasan_id == kawasan_id)
            .order_by(ProjectRow.id)
        ).all()
        return [
            _row_to_project_meta(project_row, kawasan_nama, zona_nama)
            for project_row, kawasan_nama, zona_nama in rows
        ]


def set_project_kawasan(engine: Engine, project_id: int, kawasan_id: int | None) -> bool:
    """Tautkan/lepas proyek ke kawasan; melepas juga melepas zonanya."""
    with Session(engine) as session:
        row = session.get(ProjectRow, project_id)
        if row is None:
            return False
        lama = row.kawasan_id
        row.kawasan_id = kawasan_id
        if kawasan_id is None or lama != kawasan_id:
            row.zona_id = None
        session.commit()
        return True


def set_project_zona(engine: Engine, project_id: int, zona_id: int | None) -> bool:
    """Tautkan/lepas unit proyek ke zona (kawasan tidak diubah)."""
    with Session(engine) as session:
        row = session.get(ProjectRow, project_id)
        if row is None:
            return False
        row.zona_id = zona_id
        session.commit()
        return True


def save_kawasan(engine: Engine, data: KawasanInput, user_id: int) -> int:
    """Simpan kawasan baru milik pengguna dan kembalikan id-nya."""
    with Session(engine) as session:
        row = KawasanRow(
            user_id=user_id,
            nama=data.nama,
            jenis=data.jenis,
            alamat=data.alamat,
            provinsi=data.provinsi,
            kabupaten=data.kabupaten,
            luas_tanah_m2=data.luas_tanah_m2,
            catatan=data.catatan,
        )
        session.add(row)
        session.commit()
        session.refresh(row)
        return row.id


def get_kawasan(engine: Engine, kawasan_id: int) -> KawasanRecord | None:
    """Ambil satu kawasan berdasarkan id; ``None`` bila tidak ada."""
    with Session(engine) as session:
        row = session.get(KawasanRow, kawasan_id)
        return None if row is None else _row_to_kawasan(row)


def list_kawasan_by_user(engine: Engine, user_id: int) -> list[KawasanRecord]:
    """Daftar kawasan milik satu pengguna, urut id."""
    with Session(engine) as session:
        rows = session.scalars(
            select(KawasanRow).where(KawasanRow.user_id == user_id).order_by(KawasanRow.id)
        ).all()
        return [_row_to_kawasan(row) for row in rows]


def update_kawasan(engine: Engine, kawasan_id: int, data: KawasanInput) -> KawasanRecord | None:
    """Perbarui kawasan; perubahan provinsi/kabupaten diteruskan ke seluruh unit."""
    with Session(engine) as session:
        row = session.get(KawasanRow, kawasan_id)
        if row is None:
            return None
        lokasi_berubah = (row.provinsi, row.kabupaten) != (data.provinsi, data.kabupaten)
        row.nama = data.nama
        row.jenis = data.jenis
        row.alamat = data.alamat
        row.provinsi = data.provinsi
        row.kabupaten = data.kabupaten
        row.luas_tanah_m2 = data.luas_tanah_m2
        row.catatan = data.catatan
        row.diperbarui_pada = _now()
        if lokasi_berubah:
            session.execute(
                update(ProjectRow)
                .where(ProjectRow.kawasan_id == kawasan_id)
                .values(provinsi=data.provinsi, kabupaten=data.kabupaten)
            )
        session.commit()
        session.refresh(row)
        return _row_to_kawasan(row)


def delete_kawasan(engine: Engine, kawasan_id: int) -> bool:
    """Hapus kawasan beserta zona/koneksinya; unit proyek tetap ada."""
    with Session(engine) as session:
        row = session.get(KawasanRow, kawasan_id)
        if row is None:
            return False
        zona_ids = list(
            session.scalars(select(ZonaRow.id).where(ZonaRow.kawasan_id == kawasan_id)).all()
        )
        session.execute(delete(ZonaKoneksiRow).where(ZonaKoneksiRow.kawasan_id == kawasan_id))
        session.execute(
            update(ProjectRow)
            .where(ProjectRow.kawasan_id == kawasan_id)
            .values(kawasan_id=None, zona_id=None)
        )
        if zona_ids:
            session.execute(
                update(ProjectRow).where(ProjectRow.zona_id.in_(zona_ids)).values(zona_id=None)
            )
            for zid in zona_ids:
                session.execute(
                    delete(ZonaKoneksiRow).where(
                        (ZonaKoneksiRow.zona_a == zid) | (ZonaKoneksiRow.zona_b == zid)
                    )
                )
            session.execute(delete(ZonaRow).where(ZonaRow.kawasan_id == kawasan_id))
        session.delete(row)
        session.commit()
        return True


def save_zona(engine: Engine, kawasan_id: int, data: ZonaInput, user_id: int) -> int:
    """Simpan zona baru di dalam kawasan dan kembalikan id-nya."""
    with Session(engine) as session:
        row = ZonaRow(
            kawasan_id=kawasan_id,
            user_id=user_id,
            nama=data.nama,
            jenis=data.jenis,
            luas_m2=data.luas_m2,
            posisi_x=data.posisi_x,
            posisi_y=data.posisi_y,
            catatan=data.catatan,
        )
        session.add(row)
        session.commit()
        session.refresh(row)
        return row.id


def get_zona(engine: Engine, zona_id: int) -> ZonaRecord | None:
    """Ambil satu zona berdasarkan id; ``None`` bila tidak ada."""
    with Session(engine) as session:
        row = session.get(ZonaRow, zona_id)
        return None if row is None else _row_to_zona(row)


def list_zona_by_kawasan(engine: Engine, kawasan_id: int) -> list[ZonaRecord]:
    """Daftar zona dalam satu kawasan, urut id."""
    with Session(engine) as session:
        rows = session.scalars(
            select(ZonaRow).where(ZonaRow.kawasan_id == kawasan_id).order_by(ZonaRow.id)
        ).all()
        return [_row_to_zona(row) for row in rows]


def update_zona(engine: Engine, zona_id: int, data: ZonaInput) -> ZonaRecord | None:
    """Perbarui data zona; ``None`` bila zona tidak ada."""
    with Session(engine) as session:
        row = session.get(ZonaRow, zona_id)
        if row is None:
            return None
        row.nama = data.nama
        row.jenis = data.jenis
        row.luas_m2 = data.luas_m2
        row.posisi_x = data.posisi_x
        row.posisi_y = data.posisi_y
        row.catatan = data.catatan
        row.diperbarui_pada = _now()
        session.commit()
        session.refresh(row)
        return _row_to_zona(row)


def delete_zona(engine: Engine, zona_id: int) -> bool:
    """Hapus zona dan koneksinya; unit proyek tetap ada (zona_id NULL)."""
    with Session(engine) as session:
        row = session.get(ZonaRow, zona_id)
        if row is None:
            return False
        session.execute(
            update(ProjectRow).where(ProjectRow.zona_id == zona_id).values(zona_id=None)
        )
        session.execute(
            delete(ZonaKoneksiRow).where(
                (ZonaKoneksiRow.zona_a == zona_id) | (ZonaKoneksiRow.zona_b == zona_id)
            )
        )
        session.delete(row)
        session.commit()
        return True


def save_koneksi(
    engine: Engine,
    kawasan_id: int,
    user_id: int,
    data: ZonaKoneksiInput,
) -> int:
    """Simpan koneksi antarzona; lempar ``ValueError`` bila pasangan sudah ada."""
    with Session(engine) as session:
        ada = session.scalar(
            select(ZonaKoneksiRow).where(
                ZonaKoneksiRow.zona_a == data.zona_a,
                ZonaKoneksiRow.zona_b == data.zona_b,
            )
        )
        if ada is not None:
            raise ValueError("Koneksi antarzona tersebut sudah ada.")
        row = ZonaKoneksiRow(
            kawasan_id=kawasan_id,
            user_id=user_id,
            zona_a=data.zona_a,
            zona_b=data.zona_b,
            jenis=data.jenis,
            catatan=data.catatan,
        )
        session.add(row)
        session.commit()
        session.refresh(row)
        return row.id


def get_koneksi(engine: Engine, koneksi_id: int) -> ZonaKoneksiRecord | None:
    """Ambil satu koneksi berdasarkan id; ``None`` bila tidak ada."""
    with Session(engine) as session:
        row = session.get(ZonaKoneksiRow, koneksi_id)
        return None if row is None else _row_to_koneksi(row)


def list_koneksi_by_kawasan(engine: Engine, kawasan_id: int) -> list[ZonaKoneksiRecord]:
    """Daftar koneksi antarzona dalam satu kawasan, urut id."""
    with Session(engine) as session:
        rows = session.scalars(
            select(ZonaKoneksiRow)
            .where(ZonaKoneksiRow.kawasan_id == kawasan_id)
            .order_by(ZonaKoneksiRow.id)
        ).all()
        return [_row_to_koneksi(row) for row in rows]


def delete_koneksi(engine: Engine, kawasan_id: int, koneksi_id: int) -> bool:
    """Hapus satu koneksi milk kawasan; ``False`` bila tidak ditemukan."""
    with Session(engine) as session:
        row = session.scalar(
            select(ZonaKoneksiRow).where(
                ZonaKoneksiRow.id == koneksi_id,
                ZonaKoneksiRow.kawasan_id == kawasan_id,
            )
        )
        if row is None:
            return False
        session.delete(row)
        session.commit()
        return True


__all__ = [
    "DEFAULT_URL",
    "KawasanRecord",
    "PriceImportBatchRecord",
    "ProjectMeta",
    "ShareLinkRecord",
    "UserRecord",
    "WorkspaceRevisionRecord",
    "WorkspaceStateRecord",
    "ZonaKoneksiRecord",
    "ZonaRecord",
    "ambil_batch_harga",
    "ambil_revisi_ruang_kerja",
    "ambil_tautan_bagikan",
    "baca_ruang_kerja",
    "buat_tautan_bagikan",
    "cabut_tautan_bagikan",
    "create_user",
    "daftar_batch_harga",
    "daftar_revisi_ruang_kerja",
    "daftar_tautan_bagikan",
    "delete_kawasan",
    "delete_koneksi",
    "delete_studi_kasus",
    "delete_zona",
    "get_kawasan",
    "get_koneksi",
    "get_project",
    "get_project_meta",
    "get_project_with_owner",
    "get_studi_kasus",
    "get_studi_kasus_row",
    "get_user_by_email",
    "get_user_by_id",
    "get_zona",
    "init_db",
    "is_project_demo",
    "list_kawasan_by_user",
    "list_koneksi_by_kawasan",
    "list_projects",
    "list_projects_by_kawasan",
    "list_projects_by_user",
    "list_projects_meta_by_kawasan",
    "list_projects_meta_by_user",
    "list_studi_kasus_by_user",
    "list_zona_by_kawasan",
    "make_engine",
    "pulihkan_revisi_ruang_kerja",
    "save_kawasan",
    "save_koneksi",
    "save_project",
    "save_studi_kasus",
    "save_zona",
    "set_project_kawasan",
    "set_project_zona",
    "simpan_impor_harga",
    "simpan_ruang_kerja",
    "update_kawasan",
    "update_studi_kasus",
    "update_zona",
]
