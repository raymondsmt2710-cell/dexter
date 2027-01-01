"""Tes penyimpanan kawasan dan relasi unit proyek."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import Engine

from structcollapse.assessment.kawasan import (
    validate_kawasan,
    validate_zona,
    validate_zona_koneksi,
)
from structcollapse.assessment.project import ProjectInput, validate_project
from structcollapse.storage.db import (
    create_user,
    delete_kawasan,
    delete_koneksi,
    delete_zona,
    get_kawasan,
    get_koneksi,
    get_project,
    get_project_meta,
    get_zona,
    init_db,
    list_kawasan_by_user,
    list_koneksi_by_kawasan,
    list_projects_by_kawasan,
    list_projects_meta_by_user,
    list_zona_by_kawasan,
    make_engine,
    save_kawasan,
    save_koneksi,
    save_project,
    save_zona,
    set_project_kawasan,
    set_project_zona,
    update_kawasan,
    update_zona,
)

KAWASAN = {
    "nama": "Sekolah Harapan",
    "jenis": "sekolah",
    "alamat": "Jl. Pendidikan",
    "provinsi": "Jawa Tengah",
    "kabupaten": "Semarang",
    "luas_tanah_m2": 2500.0,
    "catatan": "uji",
}
PROYEK = {
    "nama": "Ruang Kelas A",
    "fungsi": "publik",
    "provinsi": "Jawa Tengah",
    "kabupaten": "Semarang",
    "luas_m2": 120.0,
    "jumlah_lantai": 2,
    "tinggi_lantai_m": 3.4,
    "sistem_struktur": "rangka_beton",
    "catatan": "",
}


def _engine(tmp_path: Path) -> Engine:
    engine = make_engine(f"sqlite:///{tmp_path / 'kawasan.db'}")
    init_db(engine)
    return engine


def _user(engine: Engine, email: str) -> int:
    return create_user(engine, email=email, nama="Pengguna", password_hash="hash")


def _proyek(nama: str = "Ruang Kelas A") -> ProjectInput:
    return validate_project({**PROYEK, "nama": nama})


def test_crud_kawasan_dan_proyek_lama_tetap_mandiri(tmp_path: Path) -> None:
    engine = _engine(tmp_path)
    uid = _user(engine, "ani@example.com")
    uid2 = _user(engine, "budi@example.com")

    lama = save_project(engine, _proyek("Lama"), user_id=uid)
    meta_lama = get_project_meta(engine, lama)
    assert meta_lama is not None
    assert meta_lama.kawasan_id is None and meta_lama.kawasan_nama is None

    kid = save_kawasan(engine, validate_kawasan(KAWASAN), uid)
    record = get_kawasan(engine, kid)
    assert record is not None
    assert record.user_id == uid
    assert record.data.nama == "Sekolah Harapan"
    assert [item.id for item in list_kawasan_by_user(engine, uid)] == [kid]
    assert list_kawasan_by_user(engine, uid2) == []

    unit = save_project(engine, _proyek(), user_id=uid, kawasan_id=kid)
    meta = get_project_meta(engine, unit)
    assert meta is not None
    assert meta.kawasan_id == kid and meta.kawasan_nama == "Sekolah Harapan"
    assert [pid for pid, _ in list_projects_by_kawasan(engine, kid)] == [unit]
    meta_list = list_projects_meta_by_user(engine, uid)
    assert {item.id for item in meta_list} == {lama, unit}
    assert next(item for item in meta_list if item.id == unit).kawasan_nama == "Sekolah Harapan"

    # Update lokasi kawasan ikut memperbarui seluruh unitnya.
    baru = validate_kawasan(
        {
            **KAWASAN,
            "nama": "Sekolah Harapan Baru",
            "provinsi": "DI Yogyakarta",
            "kabupaten": "Sleman",
        }
    )
    updated = update_kawasan(engine, kid, baru)
    assert updated is not None and updated.data.nama == "Sekolah Harapan Baru"
    unit_data = get_project(engine, unit)
    assert unit_data is not None
    assert unit_data.provinsi == "DI Yogyakarta" and unit_data.kabupaten == "Sleman"
    # Proyek mandiri lain tidak ikut berubah.
    lama_data = get_project(engine, lama)
    assert lama_data is not None and lama_data.provinsi == "Jawa Tengah"

    # Lepas unit: proyek tetap ada dan menjadi mandiri.
    assert set_project_kawasan(engine, unit, None) is True
    meta_lepas = get_project_meta(engine, unit)
    assert meta_lepas is not None and meta_lepas.kawasan_id is None
    assert get_project(engine, unit) is not None
    # Tempel kembali lalu hapus kawasan: unit tetap ada.
    assert set_project_kawasan(engine, unit, kid) is True
    assert delete_kawasan(engine, kid) is True
    assert get_kawasan(engine, kid) is None
    assert get_project(engine, unit) is not None
    meta_after = get_project_meta(engine, unit)
    assert meta_after is not None and meta_after.kawasan_id is None
    assert delete_kawasan(engine, kid) is False
    engine.dispose()


def test_crud_zona_koneksi_dan_cascade(tmp_path: Path) -> None:
    engine = _engine(tmp_path)
    uid = _user(engine, "ani@example.com")
    kid = save_kawasan(engine, validate_kawasan(KAWASAN), uid)

    zid_a = save_zona(
        engine, kid, validate_zona({"nama": "Zona Kelas", "jenis": "pendidikan"}), uid
    )
    zid_b = save_zona(
        engine,
        kid,
        validate_zona({"nama": "Zona Taman", "jenis": "rekreasi", "posisi_x": 40, "posisi_y": 60}),
        uid,
    )
    zona_a = get_zona(engine, zid_a)
    assert zona_a is not None and zona_a.kawasan_id == kid and zona_a.data.nama == "Zona Kelas"
    assert [z.id for z in list_zona_by_kawasan(engine, kid)] == [zid_a, zid_b]

    updated = update_zona(
        engine,
        zid_a,
        validate_zona({"nama": "Zona Kelas Baru", "jenis": "pendidikan", "luas_m2": 500}),
    )
    assert updated is not None and updated.data.nama == "Zona Kelas Baru"

    unit = save_project(engine, _proyek(), user_id=uid, kawasan_id=kid, zona_id=zid_a)
    meta = get_project_meta(engine, unit)
    assert meta is not None
    assert meta.zona_id == zid_a and meta.zona_nama == "Zona Kelas Baru"

    assert set_project_zona(engine, unit, zid_b) is True
    meta_b = get_project_meta(engine, unit)
    assert meta_b is not None and meta_b.zona_id == zid_b and meta_b.zona_nama == "Zona Taman"

    koneksi_data = validate_zona_koneksi(
        {"zona_a": zid_a, "zona_b": zid_b, "jenis": "jalan_lingkungan"}
    )
    kon_id = save_koneksi(engine, kid, uid, koneksi_data)
    assert get_koneksi(engine, kon_id) is not None
    assert [k.id for k in list_koneksi_by_kawasan(engine, kid)] == [kon_id]
    try:
        save_koneksi(engine, kid, uid, koneksi_data)
    except ValueError as exc:
        assert "sudah ada" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("koneksi duplikat seharusnya ditolak")

    # Hapus zona: unit dilepas dari zona, koneksi yang menyentuh zona ikut hilang.
    assert delete_zona(engine, zid_b) is True
    meta_after = get_project_meta(engine, unit)
    assert meta_after is not None and meta_after.zona_id is None
    assert get_project(engine, unit) is not None
    assert list_koneksi_by_kawasan(engine, kid) == []

    # Hapus koneksi satu per satu.
    zid_c = save_zona(
        engine, kid, validate_zona({"nama": "Zona Parkir", "jenis": "infrastruktur"}), uid
    )
    kon2 = save_koneksi(
        engine,
        kid,
        uid,
        validate_zona_koneksi({"zona_a": zid_a, "zona_b": zid_c, "jenis": "pedestrian"}),
    )
    assert delete_koneksi(engine, kid, kon2) is True
    assert delete_koneksi(engine, kid, kon2) is False
    assert list_koneksi_by_kawasan(engine, kid) == []

    # Hapus kawasan: zona tersisa dan koneksi hilang, unit tetap ada.
    save_koneksi(
        engine,
        kid,
        uid,
        validate_zona_koneksi({"zona_a": zid_a, "zona_b": zid_c, "jenis": "jalur_hijau"}),
    )
    assert delete_kawasan(engine, kid) is True
    assert get_zona(engine, zid_a) is None
    assert get_zona(engine, zid_c) is None
    assert list_koneksi_by_kawasan(engine, kid) == []
    meta_final = get_project_meta(engine, unit)
    assert meta_final is not None and meta_final.kawasan_id is None
    engine.dispose()
