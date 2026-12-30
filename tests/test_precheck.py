"""Tes cek awal SNI: kelengkapan data, cakupan model, dan kejujuran rujukan."""

from __future__ import annotations

from structcollapse.standards.precheck import periksa_awal_sni


def _basis(**ubah: object) -> dict[str, object]:
    data: dict[str, object] = {
        "n_bays_x": 2,
        "n_bays_z": 1,
        "n_stories": 2,
        "bay_width_x": 4.0,
        "bay_width_z": 4.0,
        "story_height": 3.2,
        "gravity_per_floor_node": 10_000.0,
        "lateral_top": 5_000.0,
        "lateral_direction": "X",
        "support_type": "fixed",
    }
    data.update(ubah)
    return data


def _kode(hasil: object) -> dict[str, object]:
    return {item.kode: item for item in hasil.items}  # type: ignore[attr-defined]


def test_cek_awal_lengkap_menyebut_status_dan_bukan_kepatuhan() -> None:
    hasil = periksa_awal_sni(**_basis())
    butir = _kode(hasil)
    assert {"beban-gravitasi", "beban-lateral", "kombinasi-beban", "diafragma-torsi"} <= set(butir)
    assert butir["beban-gravitasi"].status == "lulus"
    assert butir["beban-lateral"].status == "lulus"
    assert butir["kombinasi-beban"].status == "belum_cukup_data"
    assert butir["penampang-seragam"].status == "perlu_diperiksa"
    for item in hasil.items:
        assert item.status_rujukan == "perlu_konfirmasi"
        assert "perlu dikonfirmasi" in item.rujukan
    assert "bukan pernyataan kepatuhan" in hasil.catatan.lower()
    assert "sertifikasi kepatuhan" in hasil.ringkasan.lower()
    assert "memenuhi sni" not in hasil.ringkasan.lower()


def test_beban_kosong_menjadi_belum_cukup_data() -> None:
    hasil = periksa_awal_sni(**_basis(gravity_per_floor_node=0.0, lateral_top=0.0))
    butir = _kode(hasil)
    assert butir["beban-gravitasi"].status == "belum_cukup_data"
    assert butir["beban-lateral"].status == "belum_cukup_data"
    assert butir["kombinasi-beban"].status == "belum_cukup_data"
    assert butir["beban-gravitasi"].pesan


def test_gedung_tinggi_dan_bentang_lebar_perlu_diperiksa() -> None:
    hasil = periksa_awal_sni(**_basis(n_stories=5, bay_width_x=20.0))
    butir = _kode(hasil)
    assert butir["cakupan-elastis"].status == "perlu_diperiksa"
    assert "5" in butir["cakupan-elastis"].pesan
    assert "rasio" in butir["cakupan-elastis"].pesan.lower()


def test_tumpuan_tidak_dikenal_dilaporkan() -> None:
    hasil = periksa_awal_sni(**_basis(support_type="roll"))
    butir = _kode(hasil)
    assert "tumpuan" in butir
    assert butir["tumpuan"].status == "belum_cukup_data"
    assert "roll" in butir["tumpuan"].pesan


def test_arah_lateral_tidak_valid() -> None:
    hasil = periksa_awal_sni(**_basis(lateral_direction="Y"))
    butir = _kode(hasil)
    assert butir["beban-lateral"].status == "belum_cukup_data"
