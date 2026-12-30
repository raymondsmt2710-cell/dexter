"""Tes rentang RAB, eskalasi harga, peringatan konsistensi, dan skenario."""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from structcollapse.estimate.coefficients import KOEFISIEN
from structcollapse.estimate.estimate import estimate_material
from structcollapse.estimate.prices import DEFAULT_PRICES, PriceItem
from structcollapse.estimate.rab import susun_rab
from structcollapse.estimate.uncertainty import (
    hitung_eskalasi_harga,
    hitung_rentang_rab,
    peringatan_konsistensi_rab,
    susun_rab_skenario,
)


def _harga(material: str, nilai: float, tanggal: str = "2026-01-01") -> PriceItem:
    return PriceItem(
        material=material,
        satuan=KOEFISIEN[material].satuan,
        wilayah="Semarang",
        harga=nilai,
        sumber="Survei toko uji",
        tanggal=tanggal,
    )


def _harga_lengkap(tanggal: str = "2026-01-01") -> list[PriceItem]:
    return [
        _harga("beton", 1_000_000.0, tanggal),
        _harga("besi", 15_000.0, tanggal),
        _harga("bata", 90_000.0, tanggal),
        _harga("semen", 1_500.0, tanggal),
        _harga("pasir", 300_000.0, tanggal),
    ]


def test_rentang_bawaan_sepuluh_persen_dan_asumsi_tertulis() -> None:
    lines = estimate_material(100.0, 2)
    rab, total = susun_rab(lines, _harga_lengkap())
    rentang = hitung_rentang_rab(rab)
    assert rentang.variasi_persen == 10.0
    assert rentang.total == pytest.approx(total)
    assert rentang.total_min == pytest.approx(total * 0.9)
    assert rentang.total_maks == pytest.approx(total * 1.1)
    assert len(rentang.baris) == len(rab)
    assert "bukan interval kepercayaan" in rentang.asumsi.lower()


def test_rentang_nol_dan_validasi_batas() -> None:
    lines = estimate_material(50.0, 1)
    rab, total = susun_rab(lines, _harga_lengkap())
    nol = hitung_rentang_rab(rab, 0.0)
    assert nol.total_min == pytest.approx(total)
    assert nol.total_maks == pytest.approx(total)
    with pytest.raises(ValueError):
        hitung_rentang_rab(rab, -1.0)
    with pytest.raises(ValueError):
        hitung_rentang_rab(rab, 51.0)
    with pytest.raises(ValueError):
        hitung_rentang_rab(rab, float("nan"))


def test_eskalasi_majemuk_mendekati_satu_tahun() -> None:
    hasil = hitung_eskalasi_harga("2026-01-01", "2027-01-01", 10.0)
    assert hasil.durasi_hari == 365
    assert hasil.faktor == pytest.approx(1.1 ** (365 / 365.25))
    assert "bukan prediksi inflasi" in hasil.asumsi.lower()


def test_eskalasi_tanpa_tanggal_rencana_atau_mundur_faktor_satu() -> None:
    tanpa = hitung_eskalasi_harga("2026-01-01", None, 10.0)
    assert tanpa.faktor == 1.0 and tanpa.durasi_hari == 0
    mundur = hitung_eskalasi_harga("2026-01-01", "2025-01-01", 10.0)
    assert mundur.faktor == 1.0 and mundur.durasi_hari == 0


def test_eskalasi_tanggal_tidak_valid_ditolak() -> None:
    with pytest.raises(ValueError):
        hitung_eskalasi_harga("2026-13-01", "2027-01-01", 10.0)
    with pytest.raises(ValueError):
        hitung_eskalasi_harga("2026-01-01", "besok", 10.0)
    with pytest.raises(ValueError):
        hitung_eskalasi_harga("2026-01-01", "2027-01-01", -1.0)


def test_susun_rab_skenario_eskalasi_dan_harga_dasar() -> None:
    lines = estimate_material(100.0, 2)
    harga = _harga_lengkap()
    dasar, _ = susun_rab(lines, harga)
    hasil = susun_rab_skenario(
        lines,
        harga,
        variasi_persen=10.0,
        tanggal_rencana="2027-01-01",
        eskalasi_tahunan_persen=10.0,
    )
    faktor = 1.1 ** (365 / 365.25)
    assert hasil.total == pytest.approx(sum(r.subtotal for r in dasar) * faktor)
    assert hasil.eskalasi.diterapkan is True
    assert hasil.eskalasi.faktor_min == pytest.approx(faktor)
    assert hasil.rentang.total_maks == pytest.approx(hasil.total * 1.1)
    for line in hasil.lines:
        assert line.harga_dasar is not None
        assert line.harga == pytest.approx(line.harga_dasar * faktor)
        assert line.faktor_eskalasi == pytest.approx(faktor)
        assert line.durasi_eskalasi_hari == 365
        assert "Eskalasi majemuk" in line.asumsi


def test_peringatan_harga_contoh_dan_wilayah_campuran() -> None:
    lines = estimate_material(100.0, 2)
    contoh = susun_rab_skenario(lines, list(DEFAULT_PRICES), tanggal_rencana=None)
    assert any("Harga contoh" in item for item in contoh.peringatan)

    harga = _harga_lengkap()
    harga[0] = PriceItem(
        material="beton",
        satuan=KOEFISIEN["beton"].satuan,
        wilayah="Demak",
        harga=1_000_000.0,
        sumber="Survei",
        tanggal="2026-01-01",
    )
    campur = susun_rab_skenario(lines, harga)
    assert any("lebih dari satu wilayah" in item for item in campur.peringatan)


def test_peringatan_tanggal_lama_dan_eskalasi_nol() -> None:
    lines = estimate_material(100.0, 2)
    lama = (date(2026, 1, 1) - timedelta(days=400)).isoformat()
    harga = _harga_lengkap(tanggal=lama)
    hasil = susun_rab_skenario(
        lines,
        harga,
        tanggal_rencana="2026-01-01",
        eskalasi_tahunan_persen=0.0,
    )
    assert any("lebih dari 365 hari" in item for item in hasil.peringatan)
    assert any("eskalasi tahunan 0%" in item for item in hasil.peringatan)
    assert hasil.eskalasi.diterapkan is False


def test_peringatan_konsistensi_validasi_tanggal() -> None:
    lines = estimate_material(100.0, 1)
    rab, _ = susun_rab(lines, _harga_lengkap())
    assert isinstance(peringatan_konsistensi_rab(rab), list)
    with pytest.raises(ValueError):
        peringatan_konsistensi_rab(rab, "2026-99-99")
