"""Tes asisten berbasis aturan dan guardrail draf LLM."""

from __future__ import annotations

import pytest

from structcollapse.assistant.rules import periksa_draf_llm, tanya_asisten


def test_asisten_pondasi_menolak_menentukan_pondasi() -> None:
    jawaban = tanya_asisten("Pondasi apa yang cocok untuk rumah saya?")
    assert jawaban.topik == "pondasi"
    assert "tidak menentukan" in jawaban.jawaban.lower()
    assert any(item.id == "panduan:pondasi" for item in jawaban.sitasi)
    assert any(item.id == "SNI 8460" for item in jawaban.sitasi)
    assert "perkiraan awal" in jawaban.batasan.lower()


def test_asisten_standar_tidak_mengutip_pasal() -> None:
    jawaban = tanya_asisten("SNI apa yang dipakai Dexter?")
    assert jawaban.topik == "standar"
    assert "belum diverifikasi" in jawaban.jawaban.lower()
    assert len(jawaban.sitasi) == 5
    assert all(
        "perlu dikonfirmasi" in item.catatan or "belum" in item.catatan for item in jawaban.sitasi
    )


def test_asisten_rab_gempa_keamanan_komponen_dan_umum() -> None:
    assert tanya_asisten("Bagaimana menghitung RAB?").topik == "rab"
    assert tanya_asisten("Bagaimana pengaruh gempa?").topik == "gempa"
    assert tanya_asisten("Apakah bangunan ini aman?").topik == "keamanan"
    kolom = tanya_asisten("Jelaskan kolom")
    assert kolom.topik == "kolom"
    assert any(sitasi.id == "panduan:kolom" for sitasi in kolom.sitasi)
    assert tanya_asisten("resep rendang").topik == "umum"


def test_asisten_pertanyaan_tidak_valid() -> None:
    with pytest.raises(ValueError):
        tanya_asisten("   ")
    with pytest.raises(ValueError):
        tanya_asisten("x" * 501)
    with pytest.raises(ValueError):
        tanya_asisten("baris\x07bel")


def test_guardrail_lolos_dengan_konteks_dan_disclaimer() -> None:
    hasil = periksa_draf_llm(
        "Beban gravitasi 10000 N dan momen 250 Nm. Ini perkiraan awal, bukan pengganti insinyur.",
        {"gaya": {"aksial": 10000, "momen": 250}},
    )
    assert hasil.aman is True
    assert hasil.temuan == ()


def test_guardrail_menolak_angka_tanpa_sumber() -> None:
    hasil = periksa_draf_llm("Beban gravitasi 12000 N. Ini perkiraan awal dan perlu insinyur.")
    assert hasil.aman is False
    assert any(item.kode == "angka-tanpa-sumber" for item in hasil.temuan)


def test_guardrail_menolak_pondasi_tanpa_data_tanah() -> None:
    hasil = periksa_draf_llm(
        "Gunakan pondasi tiang pancang diameter 0,4 m. Ini perkiraan awal dan perlu insinyur.",
        {"data_tanah": []},
    )
    assert any(item.kode == "pondasi-tanpa-tanah" for item in hasil.temuan)


def test_guardrail_pondasi_boleh_bila_data_tanah_ada() -> None:
    hasil = periksa_draf_llm(
        "Gunakan pondasi tiang pancang. Ini perkiraan awal dan perlu insinyur.",
        {"data_tanah": [{"titik": "BH-1"}]},
    )
    assert hasil.aman is True


def test_guardrail_menolak_sitasi_tak_dikenal_dan_disclaimer_hilang() -> None:
    hasil = periksa_draf_llm("Hasilnya [sitasi: pasal 99].")
    kode = {item.kode for item in hasil.temuan}
    assert "sitasi-tidak-dikenal" in kode
    assert "disclaimer-hilang" in kode


def test_guardrail_kosong_dan_validasi_input() -> None:
    kosong = periksa_draf_llm("   ")
    assert kosong.aman is False
    assert kosong.temuan[0].kode == "kosong"
    with pytest.raises(ValueError):
        periksa_draf_llm("x" * 8001)
