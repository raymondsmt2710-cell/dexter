"""Rentang ketidakpastian RAB, eskalasi harga, dan peringatan konsistensi.

Semua asumsi ditulis eksplisit di respons. Rentang variasi harga adalah
asumsi pengguna (bawaan +/-10%), bukan interval kepercayaan statistik.
Eskalasi memakai faktor majemuk dari selisih hari dibagi 365,25 hari.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from structcollapse.estimate.estimate import EstimateLine
from structcollapse.estimate.prices import PriceItem
from structcollapse.estimate.rab import RabLine, susun_rab

_BATAS_VARIASI = 50.0
_BATAS_ESKALASI = 100.0


@dataclass(frozen=True)
class BarisRentang:
    """Rentang subtotal satu baris RAB."""

    material: str
    subtotal_min: float
    subtotal: float
    subtotal_maks: float


@dataclass(frozen=True)
class RentangRab:
    """Rentang total RAB berdasarkan asumsi variasi harga satuan."""

    total_min: float
    total: float
    total_maks: float
    variasi_persen: float
    baris: tuple[BarisRentang, ...]
    asumsi: str


@dataclass(frozen=True)
class EskalasiHarga:
    """Hasil eskalasi satu tanggal harga ke tanggal rencana."""

    tanggal_harga: str
    tanggal_rencana: str | None
    durasi_hari: int
    faktor: float
    asumsi: str


@dataclass(frozen=True)
class RingkasanEskalasi:
    """Ringkasan penerapan eskalasi pada seluruh baris RAB."""

    tanggal_rencana: str | None
    eskalasi_tahunan_persen: float
    diterapkan: bool
    faktor_min: float
    faktor_maks: float
    durasi_hari_maks: int
    asumsi: str


@dataclass(frozen=True)
class HasilRabLengkap:
    """Hasil penyusunan RAB beserta rentang, eskalasi, dan peringatan."""

    lines: list[RabLine]
    total: float
    rentang: RentangRab
    eskalasi: RingkasanEskalasi
    peringatan: list[str]


def _validasi_variasi(variasi_persen: float) -> float:
    if (
        isinstance(variasi_persen, bool)
        or not isinstance(variasi_persen, (int, float))
        or not math.isfinite(variasi_persen)
        or variasi_persen < 0.0
        or variasi_persen > _BATAS_VARIASI
    ):
        raise ValueError(f"variasi_persen harus angka 0 s.d. {_BATAS_VARIASI:g}.")
    return float(variasi_persen)


def _validasi_eskalasi(eskalasi_tahunan_persen: float) -> float:
    if (
        isinstance(eskalasi_tahunan_persen, bool)
        or not isinstance(eskalasi_tahunan_persen, (int, float))
        or not math.isfinite(eskalasi_tahunan_persen)
        or eskalasi_tahunan_persen < 0.0
        or eskalasi_tahunan_persen > _BATAS_ESKALASI
    ):
        raise ValueError(f"eskalasi_tahunan_persen harus angka 0 s.d. {_BATAS_ESKALASI:g}.")
    return float(eskalasi_tahunan_persen)


def _parse_tanggal(nilai: str, nama: str) -> date:
    if not isinstance(nilai, str) or len(nilai) != 10 or nilai[4] != "-" or nilai[7] != "-":
        raise ValueError(f"{nama} harus format YYYY-MM-DD yang valid.")
    try:
        return date.fromisoformat(nilai)
    except ValueError as exc:
        raise ValueError(f"{nama} harus format YYYY-MM-DD yang valid.") from exc


def hitung_rentang_rab(
    lines: Sequence[RabLine],
    variasi_persen: float = 10.0,
) -> RentangRab:
    """Hitung rentang total RAB dari asumsi variasi harga satuan.

    Args:
        lines: Baris RAB yang sudah dihitung.
        variasi_persen: Persentase variasi harga, 0..50. Bawaan 10.

    Returns:
        ``RentangRab`` dengan batas bawah/sama/atas dan asumsi tertulis.
    """
    variasi = _validasi_variasi(variasi_persen)
    fraksi = variasi / 100.0
    baris: list[BarisRentang] = []
    total = 0.0
    for line in lines:
        if not math.isfinite(line.subtotal) or line.subtotal < 0.0:
            raise ValueError(f"Subtotal RAB {line.material} tidak valid untuk rentang.")
        subtotal_min = line.subtotal * (1.0 - fraksi)
        subtotal_maks = line.subtotal * (1.0 + fraksi)
        total += line.subtotal
        baris.append(
            BarisRentang(
                material=line.material,
                subtotal_min=subtotal_min,
                subtotal=line.subtotal,
                subtotal_maks=subtotal_maks,
            )
        )
    return RentangRab(
        total_min=total * (1.0 - fraksi),
        total=total,
        total_maks=total * (1.0 + fraksi),
        variasi_persen=variasi,
        baris=tuple(baris),
        asumsi=(
            f"Rentang memakai asumsi variasi harga satuan +/-{variasi:g}% dari harga "
            "dasar. Ini skenario sensitivitas sederhana, bukan interval kepercayaan "
            "statistik dan bukan jaminan harga pasar."
        ),
    )


def hitung_eskalasi_harga(
    tanggal_harga: str,
    tanggal_rencana: str | None,
    eskalasi_tahunan_persen: float,
) -> EskalasiHarga:
    """Hitung faktor eskalasi harga dari tanggal harga ke tanggal rencana.

    Bila tanggal rencana kosong atau tidak setelah tanggal harga, faktor = 1.
    Faktor memakai asumsi majemuk ``(1 + r)^(hari / 365,25)`` dan bukan
    prediksi inflasi resmi.
    """
    laju = _validasi_eskalasi(eskalasi_tahunan_persen)
    harga = _parse_tanggal(tanggal_harga, "tanggal harga")
    if tanggal_rencana is None:
        return EskalasiHarga(
            tanggal_harga=tanggal_harga,
            tanggal_rencana=None,
            durasi_hari=0,
            faktor=1.0,
            asumsi="Eskalasi tidak diterapkan karena tanggal rencana belum diisi.",
        )
    rencana = _parse_tanggal(tanggal_rencana, "tanggal rencana")
    durasi = max((rencana - harga).days, 0)
    faktor = (1.0 + laju / 100.0) ** (durasi / 365.25) if durasi > 0 else 1.0
    asumsi = (
        f"Eskalasi majemuk {laju:g}%/tahun selama {durasi} hari "
        "(selisih hari / 365,25) dari tanggal harga ke tanggal rencana; asumsi "
        "pengguna, bukan prediksi inflasi resmi."
        if durasi > 0
        else "Tanggal rencana tidak setelah tanggal harga; faktor eskalasi 1,00."
    )
    return EskalasiHarga(
        tanggal_harga=tanggal_harga,
        tanggal_rencana=tanggal_rencana,
        durasi_hari=durasi,
        faktor=faktor,
        asumsi=asumsi,
    )


def _peringatan_untuk_baris(
    lines: Sequence[RabLine],
    tanggal_rencana: str | None,
    eskalasi_tahunan_persen: float,
) -> list[str]:
    peringatan: list[str] = []
    if any(line.wilayah.strip().lower() == "contoh" for line in lines):
        peringatan.append(
            "Harga contoh bawaan masih dipakai; ganti dengan harga survei wilayah Anda."
        )
    wilayah = {line.wilayah.strip() for line in lines if line.wilayah.strip()}
    if len(wilayah) > 1:
        peringatan.append(
            "Harga berasal dari lebih dari satu wilayah: " + ", ".join(sorted(wilayah)) + "."
        )
    acuan_iso = tanggal_rencana or date.today().isoformat()
    acuan = _parse_tanggal(acuan_iso, "tanggal acuan")
    harga_lama = []
    for line in lines:
        try:
            tgl = _parse_tanggal(line.tanggal, "tanggal harga")
        except ValueError:
            continue
        if (acuan - tgl).days > 365:
            harga_lama.append(line.material)
    if harga_lama:
        peringatan.append(
            "Tanggal harga lebih dari 365 hari sebelum "
            + ("tanggal rencana" if tanggal_rencana else "hari ini")
            + f" untuk: {', '.join(sorted(set(harga_lama)))}."
        )
    if tanggal_rencana is not None:
        rencana = _parse_tanggal(tanggal_rencana, "tanggal rencana")
        ada_yang_lebih_lama = any(
            rencana > _parse_tanggal(line.tanggal, "tanggal harga") for line in lines
        )
        if ada_yang_lebih_lama and eskalasi_tahunan_persen == 0.0:
            peringatan.append(
                "Tanggal rencana setelah tanggal harga, tetapi eskalasi tahunan 0%; "
                "harga dianggap tetap (asumsi tanpa kenaikan)."
            )
    return peringatan


def peringatan_konsistensi_rab(
    lines: Sequence[RabLine],
    tanggal_rencana: str | None = None,
    eskalasi_tahunan_persen: float = 0.0,
) -> list[str]:
    """Kumpulkan peringatan konsistensi yang dapat ditindaklanjuti."""
    _validasi_eskalasi(eskalasi_tahunan_persen)
    if tanggal_rencana is not None:
        _parse_tanggal(tanggal_rencana, "tanggal rencana")
    return _peringatan_untuk_baris(lines, tanggal_rencana, eskalasi_tahunan_persen)


def susun_rab_skenario(
    lines: Sequence[EstimateLine],
    prices: Sequence[PriceItem],
    *,
    variasi_persen: float = 10.0,
    tanggal_rencana: str | None = None,
    eskalasi_tahunan_persen: float = 0.0,
) -> HasilRabLengkap:
    """Susun RAB, terapkan eskalasi opsional, lalu hitung rentang dan peringatan."""
    variasi = _validasi_variasi(variasi_persen)
    laju = _validasi_eskalasi(eskalasi_tahunan_persen)
    if tanggal_rencana is not None:
        _parse_tanggal(tanggal_rencana, "tanggal rencana")
    dasar, _ = susun_rab(list(lines), list(prices))

    hasil: list[RabLine] = []
    faktor_terpakai: list[float] = []
    durasi_terpakai: list[int] = []
    for line in dasar:
        eskalasi = hitung_eskalasi_harga(line.tanggal, tanggal_rencana, laju)
        harga_dasar = line.harga
        harga = harga_dasar * eskalasi.faktor
        subtotal = line.volume * harga
        if not math.isfinite(subtotal):
            raise ValueError(
                f"Hasil RAB {line.material} setelah eskalasi tidak berhingga; periksa input."
            )
        faktor_terpakai.append(eskalasi.faktor)
        durasi_terpakai.append(eskalasi.durasi_hari)
        asumsi_tambahan = f" {eskalasi.asumsi}" if eskalasi.durasi_hari > 0 else ""
        hasil.append(
            RabLine(
                material=line.material,
                volume=line.volume,
                satuan=line.satuan,
                harga=harga,
                subtotal=subtotal,
                sumber=line.sumber,
                wilayah=line.wilayah,
                tanggal=line.tanggal,
                rumus=(
                    f"subtotal = volume x harga = {line.volume:.2f} {line.satuan} x "
                    f"Rp{harga:,.0f} = Rp{subtotal:,.0f}"
                ),
                asumsi=line.asumsi + asumsi_tambahan,
                harga_dasar=harga_dasar,
                faktor_eskalasi=eskalasi.faktor,
                durasi_eskalasi_hari=eskalasi.durasi_hari,
            )
        )
    total = sum(line.subtotal for line in hasil)
    if not math.isfinite(total):
        raise ValueError("Total RAB tidak berhingga; periksa input.")
    rentang = hitung_rentang_rab(hasil, variasi)
    diterapkan = (
        tanggal_rencana is not None and laju > 0.0 and any(durasi > 0 for durasi in durasi_terpakai)
    )
    ringkasan = RingkasanEskalasi(
        tanggal_rencana=tanggal_rencana,
        eskalasi_tahunan_persen=laju,
        diterapkan=diterapkan,
        faktor_min=min(faktor_terpakai) if faktor_terpakai else 1.0,
        faktor_maks=max(faktor_terpakai) if faktor_terpakai else 1.0,
        durasi_hari_maks=max(durasi_terpakai) if durasi_terpakai else 0,
        asumsi=(
            f"Eskalasi majemuk {laju:g}%/tahun dari tanggal tiap harga ke tanggal "
            "rencana; asumsi pengguna, bukan prediksi inflasi resmi."
            if tanggal_rencana is not None and laju > 0.0
            else "Eskalasi tidak diterapkan (tanggal rencana atau laju eskalasi kosong/0%)."
        ),
    )
    peringatan = _peringatan_untuk_baris(hasil, tanggal_rencana, laju)
    return HasilRabLengkap(
        lines=hasil,
        total=total,
        rentang=rentang,
        eskalasi=ringkasan,
        peringatan=peringatan,
    )


__all__ = [
    "BarisRentang",
    "EskalasiHarga",
    "HasilRabLengkap",
    "RentangRab",
    "RingkasanEskalasi",
    "hitung_eskalasi_harga",
    "hitung_rentang_rab",
    "peringatan_konsistensi_rab",
    "susun_rab_skenario",
]
