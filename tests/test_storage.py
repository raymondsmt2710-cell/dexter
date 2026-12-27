"""Tes penyimpanan proyek SQLite."""

from pathlib import Path

from structcollapse.assessment.project import validate_project
from structcollapse.storage.db import (
    get_project,
    init_db,
    list_projects,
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
