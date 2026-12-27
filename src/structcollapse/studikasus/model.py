from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass

ARAH_HADAP: tuple[str, ...] = (
    "utara",
    "timur_laut",
    "timur",
    "tenggara",
    "selatan",
    "barat_daya",
    "barat",
    "barat_laut",
    "lainnya",
)

KEMIRINGAN: tuple[str, ...] = ("datar", "landai", "sedang", "curam", "sangat_curam")

RIWAYAT_BANJIR: tuple[str, ...] = ("tidak_pernah", "pernah", "sering", "tidak_tahu")

SUMBER_KOORDINAT: tuple[str, ...] = ("ketik", "peta", "gps", "koreksi")

KETENTUAN_LOKAL_STATUS = "perlu_dicek_ke_dinas_terkait"
KETENTUAN_LOKAL_CATATAN = (
    "Dexter belum menyimpan data PBG, garis sempadan, atau KDB per daerah. "
    "Cek ke dinas terkait sebelum mengajukan PBG."
)
KETENTUAN_LOKAL: dict[str, str] = {
    "status": KETENTUAN_LOKAL_STATUS,
    "catatan": KETENTUAN_LOKAL_CATATAN,
}

_ALLOWED_FIELDS = frozenset(
    {
        "nama",
        "alamat",
        "catatan",
        "latitude",
        "longitude",
        "sumber_koordinat",
        "panjang_m",
        "lebar_m",
        "arah_hadap",
        "kemiringan",
        "riwayat_banjir",
    }
)


@dataclass(frozen=True)
class StudiKasusData:
    """Data studi kasus yang sudah tervalidasi."""

    nama: str
    alamat: str
    latitude: float | None
    longitude: float | None
    sumber_koordinat: str | None
    panjang_m: float
    lebar_m: float
    arah_hadap: str
    kemiringan: str
    riwayat_banjir: str
    catatan: str


def _ada_kontrol(teks: str) -> bool:
    return any(ord(ch) < 32 or ord(ch) == 127 for ch in teks)


def _teks(value: object, nama: str, *, wajib: bool, maks: int) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{nama} harus berupa teks.")
    bersih = value.strip()
    if _ada_kontrol(bersih):
        raise ValueError(f"{nama} tidak boleh berisi karakter kontrol.")
    if wajib and not bersih:
        raise ValueError(f"{nama} wajib diisi.")
    if len(bersih) > maks:
        raise ValueError(f"{nama} maksimal {maks} karakter.")
    return bersih


def _angka(value: object, nama: str, minimal: float, maksimal: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{nama} harus berupa angka.")
    angka = float(value)
    if not math.isfinite(angka):
        raise ValueError(f"{nama} harus angka yang valid (bukan NaN/Infinity).")
    if angka < minimal or angka > maksimal:
        raise ValueError(f"{nama} harus angka antara {minimal} dan {maksimal}.")
    return angka


def _enum(value: object, nama: str, pilihan: tuple[str, ...]) -> str:
    if not isinstance(value, str) or value not in pilihan:
        raise ValueError(f"{nama} tidak dikenal. Pilih salah satu dari: {', '.join(pilihan)}.")
    return value


def _cek_kunci(raw: Mapping[str, object]) -> None:
    asing = sorted(set(raw) - _ALLOWED_FIELDS)
    if asing:
        raise ValueError(f"Field tidak dikenal: {', '.join(asing)}.")


def _koordinat(raw: Mapping[str, object]) -> tuple[float | None, float | None]:
    if "latitude" not in raw and "longitude" not in raw:
        return None, None
    lat_raw = raw.get("latitude")
    lon_raw = raw.get("longitude")
    if (lat_raw is None) != (lon_raw is None):
        raise ValueError("Isi latitude dan longitude berpasangan atau kosongkan keduanya.")
    if lat_raw is None and lon_raw is None:
        return None, None
    return (
        _angka(lat_raw, "Latitude", -90.0, 90.0),
        _angka(lon_raw, "Longitude", -180.0, 180.0),
    )


def _sumber_koordinat(
    raw: Mapping[str, object],
    *,
    latitude: float | None,
    longitude: float | None,
) -> str | None:
    sumber_raw = raw.get("sumber_koordinat")
    if latitude is None and longitude is None:
        if sumber_raw not in (None, ""):
            raise ValueError("Sumber koordinat harus kosong bila koordinat kosong.")
        return None
    if sumber_raw in (None, ""):
        return "ketik"
    return _enum(sumber_raw, "Sumber koordinat", SUMBER_KOORDINAT)


def validate_studi_kasus(raw: Mapping[str, object]) -> StudiKasusData:
    """Validasi payload lengkap studi kasus; ``ValueError`` bila tidak valid."""
    if not isinstance(raw, Mapping):
        raise ValueError("Data studi kasus harus berupa objek.")
    _cek_kunci(raw)

    nama = _teks(raw.get("nama"), "Nama", wajib=True, maks=120)
    alamat = _teks(raw.get("alamat", ""), "Alamat", wajib=False, maks=300)
    catatan = _teks(raw.get("catatan", ""), "Catatan", wajib=False, maks=2000)

    latitude, longitude = _koordinat(raw)
    sumber = _sumber_koordinat(raw, latitude=latitude, longitude=longitude)

    panjang = _angka(raw.get("panjang_m"), "Panjang", 1.0, 1000.0)
    lebar = _angka(raw.get("lebar_m"), "Lebar", 1.0, 1000.0)
    arah = _enum(raw.get("arah_hadap"), "Arah hadap", ARAH_HADAP)
    kemiringan = _enum(raw.get("kemiringan"), "Kemiringan", KEMIRINGAN)
    riwayat = _enum(raw.get("riwayat_banjir", "tidak_tahu"), "Riwayat banjir", RIWAYAT_BANJIR)

    return StudiKasusData(
        nama=nama,
        alamat=alamat,
        latitude=latitude,
        longitude=longitude,
        sumber_koordinat=sumber,
        panjang_m=panjang,
        lebar_m=lebar,
        arah_hadap=arah,
        kemiringan=kemiringan,
        riwayat_banjir=riwayat,
        catatan=catatan,
    )


def validate_patch_studi_kasus(raw: Mapping[str, object]) -> dict[str, object]:
    """Validasi subset perubahan studi kasus.

    Hanya kunci yang dikirim yang dikembalikan. ``latitude``/``longitude``
    boleh dikirim ``None`` berpasangan untuk menghapus koordinat; server yang
    menentukan ``sumber_koordinat``.
    """
    if not isinstance(raw, Mapping):
        raise ValueError("Data perubahan studi kasus harus berupa objek.")
    if not raw:
        raise ValueError("Tidak ada field yang diubah.")
    _cek_kunci(raw)
    if "sumber_koordinat" in raw:
        raise ValueError("Sumber koordinat ditentukan server; jangan dikirim.")

    patch: dict[str, object] = {}
    if "nama" in raw:
        patch["nama"] = _teks(raw["nama"], "Nama", wajib=True, maks=120)
    if "alamat" in raw:
        patch["alamat"] = _teks(raw["alamat"], "Alamat", wajib=False, maks=300)
    if "catatan" in raw:
        patch["catatan"] = _teks(raw["catatan"], "Catatan", wajib=False, maks=2000)
    if "panjang_m" in raw:
        patch["panjang_m"] = _angka(raw["panjang_m"], "Panjang", 1.0, 1000.0)
    if "lebar_m" in raw:
        patch["lebar_m"] = _angka(raw["lebar_m"], "Lebar", 1.0, 1000.0)
    if "arah_hadap" in raw:
        patch["arah_hadap"] = _enum(raw["arah_hadap"], "Arah hadap", ARAH_HADAP)
    if "kemiringan" in raw:
        patch["kemiringan"] = _enum(raw["kemiringan"], "Kemiringan", KEMIRINGAN)
    if "riwayat_banjir" in raw:
        patch["riwayat_banjir"] = _enum(raw["riwayat_banjir"], "Riwayat banjir", RIWAYAT_BANJIR)
    patch.update(_patch_koordinat(raw))
    return patch


def _patch_koordinat(raw: Mapping[str, object]) -> dict[str, object]:
    if "latitude" not in raw and "longitude" not in raw:
        return {}
    if "latitude" not in raw or "longitude" not in raw:
        raise ValueError("Isi latitude dan longitude berpasangan atau kosongkan keduanya.")
    lat_raw = raw["latitude"]
    lon_raw = raw["longitude"]
    if (lat_raw is None) != (lon_raw is None):
        raise ValueError("Isi latitude dan longitude berpasangan atau kosongkan keduanya.")
    if lat_raw is None:
        return {"latitude": None, "longitude": None}
    return {
        "latitude": _angka(lat_raw, "Latitude", -90.0, 90.0),
        "longitude": _angka(lon_raw, "Longitude", -180.0, 180.0),
    }
