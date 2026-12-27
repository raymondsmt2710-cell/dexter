"""Tes penyimpanan proyek SQLite."""

from pathlib import Path

from sqlalchemy import inspect, text

from structcollapse.assessment.project import validate_project
from structcollapse.storage.db import (
    create_user,
    get_project,
    get_project_with_owner,
    get_user_by_email,
    get_user_by_id,
    init_db,
    list_projects,
    list_projects_by_user,
    make_engine,
    save_project,
)


def _p(nama="Rumah A"):
    return validate_project(
        {
            "nama": nama,
            "fungsi": "rumah_tinggal",
            "provinsi": "Jawa Tengah",
            "kabupaten": "Semarang",
            "luas_m2": 100.0,
            "jumlah_lantai": 2,
            "tinggi_lantai_m": 3.2,
            "sistem_struktur": "rangka_beton",
            "catatan": "",
        }
    )


def test_simpan_dan_ambil(tmp_path: Path) -> None:
    engine = make_engine(f"sqlite:///{tmp_path / 't.db'}")
    init_db(engine)
    pid = save_project(engine, _p())
    assert pid >= 1
    got = get_project(engine, pid)
    assert got is not None and got.nama == "Rumah A"


def test_list_projects(tmp_path: Path) -> None:
    engine = make_engine(f"sqlite:///{tmp_path / 't.db'}")
    init_db(engine)
    save_project(engine, _p("A"))
    save_project(engine, _p("B"))
    assert [p.nama for _, p in list_projects(engine)] == ["A", "B"]


def test_tidak_ada_none(tmp_path: Path) -> None:
    engine = make_engine(f"sqlite:///{tmp_path / 't.db'}")
    init_db(engine)
    assert get_project(engine, 999) is None


def test_user_dibuat_dan_dicari(tmp_path: Path) -> None:
    engine = make_engine(f"sqlite:///{tmp_path / 't.db'}")
    init_db(engine)
    uid = create_user(
        engine,
        email="ani@example.com",
        nama="Ani",
        password_hash="hash-rahasia",
    )
    assert uid >= 1
    by_id = get_user_by_id(engine, uid)
    assert by_id is not None
    assert by_id.email == "ani@example.com"
    assert by_id.nama == "Ani"
    assert by_id.peran == "pengguna"
    by_email = get_user_by_email(engine, "ani@example.com")
    assert by_email is not None and by_email.id == uid
    assert get_user_by_id(engine, 999) is None


def test_proyek_dengan_pemilik_dan_daftar_per_user(tmp_path: Path) -> None:
    engine = make_engine(f"sqlite:///{tmp_path / 't.db'}")
    init_db(engine)
    uid = create_user(engine, email="budi@example.com", nama="Budi", password_hash="h")
    milik = save_project(engine, _p("Rumah Budi"), user_id=uid)
    anonim = save_project(engine, _p("Rumah Anonim"))

    owner = get_project_with_owner(engine, milik)
    assert owner is not None
    assert owner[0].nama == "Rumah Budi" and owner[1] == uid
    assert get_project_with_owner(engine, anonim) == (_p("Rumah Anonim"), None)
    assert get_project_with_owner(engine, 999) is None
    assert [p.nama for _, p in list_projects_by_user(engine, uid)] == ["Rumah Budi"]
    assert [p.nama for _, p in list_projects(engine)] == ["Rumah Budi", "Rumah Anonim"]


def test_init_db_menambah_kolom_user_id_tabel_lama(tmp_path: Path) -> None:
    engine = make_engine(f"sqlite:///{tmp_path / 'lama.db'}")
    with engine.begin() as conn:
        conn.execute(
            text(
                """
                CREATE TABLE projects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nama VARCHAR(200) NOT NULL,
                    fungsi VARCHAR(40) NOT NULL,
                    provinsi VARCHAR(120) NOT NULL,
                    kabupaten VARCHAR(120) NOT NULL,
                    luas_m2 FLOAT NOT NULL,
                    jumlah_lantai INTEGER NOT NULL,
                    tinggi_lantai_m FLOAT NOT NULL,
                    sistem_struktur VARCHAR(80) NOT NULL,
                    catatan VARCHAR(2000) NOT NULL,
                    dibuat_pada DATETIME NOT NULL
                )
                """
            )
        )
        conn.execute(
            text(
                """
                INSERT INTO projects (
                    nama, fungsi, provinsi, kabupaten, luas_m2, jumlah_lantai,
                    tinggi_lantai_m, sistem_struktur, catatan, dibuat_pada
                ) VALUES (
                    'Proyek Lama', 'rumah_tinggal', 'Jawa Tengah', 'Semarang',
                    100.0, 1, 3.2, 'rangka_beton', '', '2026-01-01 00:00:00'
                )
                """
            )
        )

    init_db(engine)
    kolom = {c["name"] for c in inspect(engine).get_columns("projects")}
    assert "user_id" in kolom
    assert get_project(engine, 1) is not None
    uid = create_user(engine, email="c@example.com", nama="C", password_hash="h")
    assert save_project(engine, _p("Baru"), user_id=uid) >= 2
