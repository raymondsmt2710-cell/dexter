"""Impor harga satuan daerah dari CSV atau Excel (.xlsx).

Setiap baris wajib memuat material, satuan, wilayah, harga, sumber, dan
tanggal. Validasi memakai :func:`structcollapse.estimate.prices.validate_price`
sehingga tidak ada harga tanpa jejak asal. Baris yang gagal dilaporkan beserta
alasannya; impor hanya berhasil bila ada minimal satu baris valid.
"""

from __future__ import annotations

import csv
import io
import math
import re
from dataclasses import dataclass
from typing import Any

from structcollapse.estimate.prices import PriceItem, validate_price

_BATAS_TEKS = 200_000
_BATAS_XLSX = 2_000_000
_BATAS_BARIS = 1000
_KOLOM_WAJIB = ("material", "satuan", "wilayah", "harga", "sumber", "tanggal")

_POLA_RIBUAN = re.compile(r"^\d{1,3}(\.\d{3})+(,\d+)?$")
_POLA_KOMA = re.compile(r"^\d+(,\d+)?$")


@dataclass(frozen=True)
class BarisHargaDitolak:
    """Satu baris impor yang ditolak beserta nomor baris dan alasannya."""

    baris: int
    alasan: str


@dataclass(frozen=True)
class HasilImporHarga:
    """Hasil impor harga yang sudah tervalidasi."""

    prices: tuple[PriceItem, ...]
    ditolak: tuple[BarisHargaDitolak, ...]
    jumlah_baris: int
    semua_valid: bool

    @property
    def jumlah_valid(self) -> int:
        """Banyaknya harga valid."""
        return len(self.prices)


def _teks_header(nilai: object) -> str:
    return str(nilai).strip().lower() if nilai is not None else ""


def _parse_harga(value: object) -> float:
    """Ubah teks/angka harga menjadi float tanpa menerima nilai tak hingga."""
    if isinstance(value, bool):
        raise ValueError("harga harus angka berhingga lebih dari 0.")
    if isinstance(value, (int, float)):
        angka = float(value)
        if not math.isfinite(angka) or angka <= 0:
            raise ValueError("harga harus angka berhingga lebih dari 0.")
        return angka
    if not isinstance(value, str):
        raise ValueError("harga harus angka berhingga lebih dari 0.")
    teks = value.strip()
    if teks.lower().startswith("rp"):
        teks = teks[2:].strip()
    teks = teks.replace(" ", "")
    if not teks:
        raise ValueError("harga wajib diisi.")
    try:
        if _POLA_RIBUAN.match(teks):
            angka = float(teks.replace(".", "").replace(",", "."))
        elif _POLA_KOMA.match(teks):
            angka = float(teks.replace(",", "."))
        else:
            angka = float(teks)
    except ValueError as exc:
        raise ValueError("harga harus angka yang valid, mis. 1200000 atau 1.200.000.") from exc
    if not math.isfinite(angka) or angka <= 0:
        raise ValueError("harga harus angka berhingga lebih dari 0.")
    return angka


def _baris_ke_harga(row: dict[str, object]) -> PriceItem:
    data: dict[str, object] = {
        "material": str(row.get("material") or "").strip().lower(),
        "satuan": str(row.get("satuan") or "").strip(),
        "wilayah": str(row.get("wilayah") or "").strip(),
        "harga": _parse_harga(row.get("harga")),
        "sumber": str(row.get("sumber") or "").strip(),
        "tanggal": str(row.get("tanggal") or "").strip(),
    }
    return validate_price(data)


def _proses_baris(
    rows: list[tuple[int, dict[str, object]]],
) -> HasilImporHarga:
    prices: list[PriceItem] = []
    ditolak: list[BarisHargaDitolak] = []
    terlihat: set[tuple[str, str, str, str]] = set()
    for nomor, row in rows:
        if not any(str(value).strip() for value in row.values() if value is not None):
            continue
        try:
            item = _baris_ke_harga(row)
            kunci = (item.material, item.wilayah, item.sumber, item.tanggal)
            if kunci in terlihat:
                raise ValueError(
                    f"duplikat harga {item.material} wilayah {item.wilayah} "
                    f"sumber {item.sumber} tanggal {item.tanggal}."
                )
            terlihat.add(kunci)
            prices.append(item)
        except ValueError as exc:
            ditolak.append(BarisHargaDitolak(baris=nomor, alasan=str(exc)))
    if not prices:
        if ditolak:
            raise ValueError(
                f"Tidak ada harga valid. Baris {ditolak[0].baris}: {ditolak[0].alasan}"
            )
        raise ValueError("Tidak ada baris harga yang dapat diimpor.")
    return HasilImporHarga(
        prices=tuple(prices),
        ditolak=tuple(ditolak),
        jumlah_baris=len(prices) + len(ditolak),
        semua_valid=not ditolak,
    )


def parse_harga_csv(teks: str) -> HasilImporHarga:
    """Validasi dan ubah CSV harga menjadi daftar ``PriceItem``."""
    if not isinstance(teks, str):
        raise ValueError("Isi CSV harus berupa teks.")
    if len(teks.encode("utf-8")) > _BATAS_TEKS:
        raise ValueError("CSV terlalu besar; maksimal 200 KB.")
    bersih = teks.lstrip("\ufeff").strip()
    if not bersih:
        raise ValueError("CSV kosong.")
    baris_mentah = bersih.splitlines()
    if len(baris_mentah) < 2:
        raise ValueError("CSV harus memiliki header dan minimal satu baris data.")
    if len(baris_mentah) - 1 > _BATAS_BARIS:
        raise ValueError(f"CSV maksimal {_BATAS_BARIS} baris data.")
    header_line = baris_mentah[0]
    delimiter = ";" if ";" in header_line and "," not in header_line else ","
    reader = csv.DictReader(io.StringIO("\n".join(baris_mentah)), delimiter=delimiter)
    if reader.fieldnames is None:
        raise ValueError("Header CSV tidak ditemukan.")
    headers = [_teks_header(name) for name in reader.fieldnames]
    reader.fieldnames = headers
    if not set(_KOLOM_WAJIB) <= set(headers):
        raise ValueError("Header wajib: material, satuan, wilayah, harga, sumber, tanggal.")
    rows: list[tuple[int, dict[str, object]]] = []
    for nomor, raw in enumerate(reader, start=2):
        if raw is None:
            continue
        rows.append(
            (
                nomor,
                {
                    key: (value if isinstance(value, str) else "")
                    for key, value in raw.items()
                    if key
                },
            )
        )
    return _proses_baris(rows)


def _baca_xlsx(contents: bytes) -> tuple[list[str], list[tuple[int, list[object]]]]:
    if not isinstance(contents, (bytes, bytearray)):
        raise ValueError("Isi Excel harus berupa byte.")
    if len(contents) > _BATAS_XLSX:
        raise ValueError("Berkas Excel terlalu besar; maksimal 2 MB.")
    if not contents:
        raise ValueError("Berkas Excel kosong.")
    from openpyxl import load_workbook

    try:
        workbook = load_workbook(
            io.BytesIO(bytes(contents)),
            read_only=True,
            data_only=True,
        )
    except Exception as exc:  # pragma: no cover - pesan library bervariasi
        raise ValueError("Berkas Excel tidak dapat dibaca.") from exc
    try:
        sheet = workbook.active
        rows = list(sheet.iter_rows(values_only=True))
    finally:
        workbook.close()
    if not rows:
        raise ValueError("Spreadsheet kosong.")
    header = [_teks_header(value) for value in rows[0]]
    data: list[tuple[int, list[object]]] = []
    for nomor, values in enumerate(rows[1:], start=2):
        if any(value is not None and str(value).strip() != "" for value in values):
            data.append((nomor, list(values)))
    return header, data


def parse_harga_xlsx(contents: bytes) -> HasilImporHarga:
    """Validasi dan ubah berkas Excel harga menjadi daftar ``PriceItem``."""
    header, data = _baca_xlsx(contents)
    if not set(_KOLOM_WAJIB) <= set(header):
        raise ValueError("Header wajib: material, satuan, wilayah, harga, sumber, tanggal.")
    if len(data) > _BATAS_BARIS:
        raise ValueError(f"Excel maksimal {_BATAS_BARIS} baris data.")
    rows: list[tuple[int, dict[str, object]]] = []
    for nomor, values in data:
        row: dict[str, object] = {}
        for index, key in enumerate(header):
            if key and index < len(values):
                row[key] = values[index]
        rows.append((nomor, row))
    if not rows:
        raise ValueError("Tidak ada baris data yang dapat diimpor.")
    return _proses_baris(rows)


def parse_harga(
    *,
    format: str,
    teks: str | None = None,
    xlsx_base64: str | None = None,
) -> HasilImporHarga:
    """Dispatchers impor harga berdasarkan format ``csv`` atau ``xlsx``."""
    bentuk = format.strip().lower()
    if bentuk == "csv":
        if teks is None:
            raise ValueError("Isi CSV wajib diberikan untuk format csv.")
        return parse_harga_csv(teks)
    if bentuk == "xlsx":
        if xlsx_base64 is None:
            raise ValueError("Isi xlsx_base64 wajib diberikan untuk format xlsx.")
        import base64
        import binascii

        try:
            contents = base64.b64decode(xlsx_base64, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise ValueError("Isi xlsx_base64 bukan base64 yang valid.") from exc
        return parse_harga_xlsx(contents)
    raise ValueError("format harus 'csv' atau 'xlsx'.")


def price_rows_for_display(hasil: HasilImporHarga) -> list[dict[str, Any]]:
    """Representasi ringkas untuk respons API."""
    return [
        {
            "material": price.material,
            "satuan": price.satuan,
            "wilayah": price.wilayah,
            "harga": price.harga,
            "sumber": price.sumber,
            "tanggal": price.tanggal,
        }
        for price in hasil.prices
    ]


__all__ = [
    "BarisHargaDitolak",
    "HasilImporHarga",
    "parse_harga",
    "parse_harga_csv",
    "parse_harga_xlsx",
    "price_rows_for_display",
]
