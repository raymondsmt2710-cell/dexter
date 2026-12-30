"""Impor data uji tanah sederhana (sondir/CPT dan boring/SPT) dari CSV/Excel.

Format yang diterima: kolom ``titik,jenis,kedalaman_m,nilai`` (pemisah koma
atau titik koma untuk CSV). ``jenis`` berisi ``sondir``/``cpt`` atau
``boring``/``spt``. Kolom nilai boleh bernama ``qc_kg_cm2`` untuk sondir atau
``spt_n`` untuk boring. Impor hanya memvalidasi dan mengelompokkan bacaan;
tidak menyimpulkan jenis/dimensi pondasi.
"""

from __future__ import annotations

import csv
import io
import math
from dataclasses import dataclass
from typing import Any

_BATAS_TEKS = 200_000
_BATAS_XLSX = 2_000_000
_BATAS_BARIS = 2000
_CATATAN = (
    "Data ini milik pengguna dan belum diverifikasi. Kurva kedalaman hanya "
    "menampilkan bacaan mentah; Dexter tidak menyimpulkan jenis atau dimensi "
    "pondasi tanpa validasi ahli geoteknik."
)


@dataclass(frozen=True)
class BacaanTanah:
    """Satu bacaan tanah yang valid."""

    kedalaman_m: float
    nilai: float


@dataclass(frozen=True)
class SeriTanah:
    """Satu seri bacaan untuk satu titik dan satu jenis uji."""

    titik: str
    jenis: str
    satuan: str
    bacaan: tuple[BacaanTanah, ...]


@dataclass(frozen=True)
class BarisDitolak:
    """Satu baris CSV yang ditolak beserta alasannya."""

    baris: int
    alasan: str


@dataclass(frozen=True)
class HasilImporTanah:
    """Ringkasan hasil impor data tanah."""

    seri: tuple[SeriTanah, ...]
    ditolak: tuple[BarisDitolak, ...]
    jumlah_bacaan: int
    semua_valid: bool
    catatan: str = _CATATAN


def _teks_bersih(value: object, nama: str, *, maks: int = 60) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{nama} harus berupa teks.")
    bersih = value.strip()
    if not bersih:
        raise ValueError(f"{nama} wajib diisi.")
    if len(bersih) > maks:
        raise ValueError(f"{nama} maksimal {maks} karakter.")
    if any(ord(ch) < 32 or 127 <= ord(ch) <= 159 for ch in bersih):
        raise ValueError(f"{nama} mengandung karakter kontrol.")
    return bersih


def _angka(value: object, nama: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{nama} harus berupa angka.")
    if isinstance(value, str):
        teks = value.strip()
        if not teks:
            raise ValueError(f"{nama} harus berupa angka.")
        try:
            angka = float(teks.replace(",", "."))
        except ValueError as exc:
            raise ValueError(f"{nama} harus berupa angka.") from exc
    elif isinstance(value, (int, float)):
        angka = float(value)
    else:
        raise ValueError(f"{nama} harus berupa angka.")
    if not math.isfinite(angka):
        raise ValueError(f"{nama} harus berhingga.")
    return angka


def _normalisasi_jenis(raw: str) -> str:
    jenis = raw.strip().lower()
    if jenis in {"sondir", "cpt"}:
        return "sondir"
    if jenis in {"boring", "spt"}:
        return "boring"
    raise ValueError("jenis harus sondir/cpt atau boring/spt.")


def _nilai_dari_baris(row: dict[str, object], jenis: str) -> object:
    if "nilai" in row and str(row["nilai"]).strip() != "":
        return row["nilai"]
    if jenis == "sondir" and "qc_kg_cm2" in row:
        return row["qc_kg_cm2"]
    if jenis == "boring" and "spt_n" in row:
        return row["spt_n"]
    raise ValueError("kolom nilai (atau qc_kg_cm2/spt_n) wajib diisi.")


def _proses_baris(
    rows: list[tuple[int, dict[str, object]]],
) -> HasilImporTanah:
    kelompok: dict[tuple[str, str], list[BacaanTanah]] = {}
    terlihat: set[tuple[str, str, float]] = set()
    ditolak: list[BarisDitolak] = []
    jumlah_valid = 0
    for index, row in rows:
        if not any(str(value).strip() for value in row.values() if value is not None):
            continue
        try:
            titik = _teks_bersih(row.get("titik", ""), "titik")
            jenis = _normalisasi_jenis(str(row.get("jenis", "")))
            kedalaman = _angka(row.get("kedalaman_m", ""), "kedalaman_m")
            if kedalaman <= 0.0:
                raise ValueError("kedalaman_m harus lebih dari 0.")
            nilai = _angka(_nilai_dari_baris(row, jenis), "nilai")
            if jenis == "sondir":
                if nilai <= 0.0:
                    raise ValueError("nilai qc sondir harus lebih dari 0.")
                satuan = "kg/cm2"
            else:
                if nilai < 0.0 or not float(nilai).is_integer():
                    raise ValueError("nilai SPT harus bilangan bulat >= 0.")
                satuan = "N"
            kunci = (titik, jenis, kedalaman)
            if kunci in terlihat:
                raise ValueError(
                    f"bacaan ganda untuk titik {titik}, {jenis}, kedalaman {kedalaman:g} m."
                )
            terlihat.add(kunci)
            kelompok.setdefault((titik, jenis), []).append(
                BacaanTanah(kedalaman_m=kedalaman, nilai=nilai)
            )
            jumlah_valid += 1
        except ValueError as exc:
            ditolak.append(BarisDitolak(baris=index, alasan=str(exc)))
    if jumlah_valid == 0:
        if ditolak:
            raise ValueError(
                f"Tidak ada baris valid. Baris {ditolak[0].baris}: {ditolak[0].alasan}"
            )
        raise ValueError("Tidak ada baris data yang dapat diimpor.")

    seri: list[SeriTanah] = []
    for (titik, jenis), bacaan in sorted(kelompok.items()):
        satuan = "kg/cm2" if jenis == "sondir" else "N"
        seri.append(
            SeriTanah(
                titik=titik,
                jenis=jenis,
                satuan=satuan,
                bacaan=tuple(sorted(bacaan, key=lambda item: item.kedalaman_m)),
            )
        )
    return HasilImporTanah(
        seri=tuple(seri),
        ditolak=tuple(ditolak),
        jumlah_bacaan=jumlah_valid,
        semua_valid=not ditolak,
    )


def parse_csv_tanah(teks: str) -> HasilImporTanah:
    """Validasi dan kelompokkan CSV bacaan tanah.

    Raises:
        ValueError: Bila teks kosong/terlalu besar, header tidak lengkap, atau
            tidak ada baris data.
    """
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
    headers = [name.strip().lower() for name in reader.fieldnames]
    reader.fieldnames = headers
    required_base = {"titik", "jenis", "kedalaman_m"}
    if not required_base <= set(headers):
        raise ValueError(
            "Header wajib: titik, jenis, kedalaman_m, dan nilai (atau qc_kg_cm2/spt_n)."
        )
    if "nilai" not in headers and "qc_kg_cm2" not in headers and "spt_n" not in headers:
        raise ValueError("Header wajib memuat nilai, qc_kg_cm2, atau spt_n.")

    rows: list[tuple[int, dict[str, object]]] = []
    for index, raw in enumerate(reader, start=2):
        if raw is None:
            continue
        rows.append(
            (
                index,
                {
                    key: (value if isinstance(value, str) else "")
                    for key, value in raw.items()
                    if key is not None
                },
            )
        )
    return _proses_baris(rows)


def parse_xlsx_tanah(contents: bytes) -> HasilImporTanah:
    """Validasi dan kelompokkan bacaan tanah dari berkas Excel (.xlsx)."""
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
        raw_rows = list(sheet.iter_rows(values_only=True))
    finally:
        workbook.close()
    if len(raw_rows) < 2:
        raise ValueError("Excel harus memiliki header dan minimal satu baris data.")
    if len(raw_rows) - 1 > _BATAS_BARIS:
        raise ValueError(f"Excel maksimal {_BATAS_BARIS} baris data.")
    header = [str(value).strip().lower() if value is not None else "" for value in raw_rows[0]]
    required_base = {"titik", "jenis", "kedalaman_m"}
    if not required_base <= set(header):
        raise ValueError(
            "Header wajib: titik, jenis, kedalaman_m, dan nilai (atau qc_kg_cm2/spt_n)."
        )
    if "nilai" not in header and "qc_kg_cm2" not in header and "spt_n" not in header:
        raise ValueError("Header wajib memuat nilai, qc_kg_cm2, atau spt_n.")
    rows: list[tuple[int, dict[str, object]]] = []
    for index, values in enumerate(raw_rows[1:], start=2):
        row: dict[str, object] = {}
        for col, key in enumerate(header):
            if key and col < len(values):
                row[key] = values[col]
        rows.append((index, row))
    return _proses_baris(rows)


def parse_tanah(
    *,
    format: str,
    teks: str | None = None,
    xlsx_base64: str | None = None,
) -> HasilImporTanah:
    """Dispatchers impor tanah berdasarkan format ``csv`` atau ``xlsx``."""
    bentuk = format.strip().lower()
    if bentuk == "csv":
        if teks is None:
            raise ValueError("Isi CSV wajib diberikan untuk format csv.")
        return parse_csv_tanah(teks)
    if bentuk == "xlsx":
        if xlsx_base64 is None:
            raise ValueError("Isi xlsx_base64 wajib diberikan untuk format xlsx.")
        import base64
        import binascii

        try:
            contents = base64.b64decode(xlsx_base64, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise ValueError("Isi xlsx_base64 bukan base64 yang valid.") from exc
        return parse_xlsx_tanah(contents)
    raise ValueError("format harus 'csv' atau 'xlsx'.")


def soil_rows_for_display(hasil: HasilImporTanah) -> list[dict[str, Any]]:
    """Representasi JSON untuk respons API."""
    return [
        {
            "titik": seri.titik,
            "jenis": seri.jenis,
            "satuan": seri.satuan,
            "bacaan": [
                {"kedalaman_m": bacaan.kedalaman_m, "nilai": bacaan.nilai} for bacaan in seri.bacaan
            ],
        }
        for seri in hasil.seri
    ]


__all__ = [
    "BacaanTanah",
    "BarisDitolak",
    "HasilImporTanah",
    "SeriTanah",
    "parse_csv_tanah",
    "parse_tanah",
    "parse_xlsx_tanah",
    "soil_rows_for_display",
]
