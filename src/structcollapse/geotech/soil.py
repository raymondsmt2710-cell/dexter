"""Validasi data tanah dan skrining awal pondasi berbasis aturan Dexter.

Modul ini **tidak** menetapkan jenis atau dimensi pondasi. Tanpa data uji
tanah, hasil selalu ``data_tanah_kurang`` tanpa indikasi. Dengan data sondir
(CPT) dan/atau boring/SPT, hasil hanya berupa indikasi awal yang dapat
ditelusuri beserta ambang, asumsi, dan rujukannya. Ambang di sini adalah
penyaringan awal Dexter, bukan ketentuan SNI, dan wajib divalidasi ahli
geoteknik.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from structcollapse.geotech.hazard import STATUS_BAHAYA

_AMBANG_QC = (10.0, 25.0)
_AMBANG_SPT = (10, 30)
_AMBANG_MAT_DANGKAL_M = 1.5

_ASUMSI_AMBANG = (
    "Ambang qc < 10, 10-25, >= 25 kg/cm² dan SPT N < 10, 10-30, >= 30 "
    "adalah asumsi penyaringan awal Dexter, bukan ketentuan SNI."
)
_ASUMSI_HASIL = (
    "Hasil hanya indikasi awal. Jenis, dimensi, kedalaman, dan daya dukung "
    "pondasi wajib ditentukan ahli geoteknik dari penyelidikan tanah lengkap."
)
_ASUMSI_TANPA_DIMENSI = (
    "Dexter tidak menyimpulkan jenis atau dimensi pondasi tanpa data uji tanah "
    "yang lengkap dan validasi ahli geoteknik."
)
_RUJUKAN = (
    "SNI 8460 — Persyaratan perancangan geoteknik (edisi perlu dikonfirmasi; "
    "wajib divalidasi ahli geoteknik).",
    "SNI 1726 — Tata cara perencanaan ketahanan gempa untuk struktur bangunan "
    "gedung (edisi perlu dikonfirmasi) untuk parameter gempa dan likuefaksi.",
)


@dataclass(frozen=True)
class SondirData:
    """Satu bacaan sondir/CPT hasil input pengguna.

    Attributes:
        qc_kg_cm2: Tahanan ujung konus dalam kg/cm².
        kedalaman_m: Kedalaman bacaan dalam meter.
    """

    qc_kg_cm2: float
    kedalaman_m: float


@dataclass(frozen=True)
class BoringData:
    """Satu bacaan boring/SPT hasil input pengguna.

    Attributes:
        spt_n: Jumlah pukulan SPT (bilangan bulat non-negatif).
        kedalaman_m: Kedalaman bacaan dalam meter.
    """

    spt_n: int
    kedalaman_m: float


@dataclass(frozen=True)
class SoilTestData:
    """Data uji tanah yang sudah divalidasi.

    Attributes:
        sondir: Bacaan CPT, atau ``None`` bila belum ada.
        boring: Bacaan SPT, atau ``None`` bila belum ada.
        muka_air_tanah_m: Kedalaman muka air tanah dalam meter, atau ``None``.
    """

    sondir: SondirData | None = None
    boring: BoringData | None = None
    muka_air_tanah_m: float | None = None


@dataclass(frozen=True)
class FoundationScreening:
    """Hasil skrining pondasi yang dapat ditelusuri.

    Attributes:
        status: ``data_tanah_kurang`` bila tidak ada data uji tanah, atau
            ``indikasi_awal`` bila ada data (termasuk saat masih perlu
            verifikasi lanjutan).
        jenis_indikasi: Indikasi awal jenis pondasi, atau ``None`` bila belum
            dapat ditentukan. Tidak pernah berupa dimensi.
        dimensi_indikasi: Selalu ``None``; dimensi wajib dihitung ahli.
        alasan: Daftar alasan berbasis angka/threshold yang dipakai.
        asumsi: Daftar asumsi yang menyatakan ambang bukan ketentuan SNI.
        rujukan: Daftar rujukan dengan status edisi.
        data_hilang: Daftar data yang belum tersedia.
        keyakinan: ``rendah`` tanpa data tanah, ``sedang`` dengan data tanah.
    """

    status: str
    jenis_indikasi: str | None
    dimensi_indikasi: str | None
    alasan: tuple[str, ...]
    asumsi: tuple[str, ...]
    rujukan: tuple[str, ...]
    data_hilang: tuple[str, ...]
    keyakinan: str


def _angka_positif(value: object, nama: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{nama} harus berupa angka.")
    angka = float(value)
    if not math.isfinite(angka):
        raise ValueError(f"{nama} harus berupa angka hingga yang valid.")
    if angka <= 0.0:
        raise ValueError(f"{nama} harus lebih besar dari 0.")
    return angka


def _angka_tidak_negatif(value: object, nama: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{nama} harus berupa angka.")
    angka = float(value)
    if not math.isfinite(angka):
        raise ValueError(f"{nama} harus berupa angka hingga yang valid.")
    if angka < 0.0:
        raise ValueError(f"{nama} tidak boleh negatif.")
    return angka


def _ambil_field(data: object, nama: str) -> Mapping[str, Any]:
    if not isinstance(data, Mapping):
        raise ValueError(f"Data {nama} harus berupa objek.")
    return data


def _validasi_sondir(raw: object) -> SondirData | None:
    if raw is None:
        return None
    data = _ambil_field(raw, "sondir")
    if "qc_kg_cm2" not in data or "kedalaman_m" not in data:
        raise ValueError("Data sondir wajib memuat qc_kg_cm2 dan kedalaman_m.")
    return SondirData(
        qc_kg_cm2=_angka_positif(data["qc_kg_cm2"], "qc_kg_cm2"),
        kedalaman_m=_angka_positif(data["kedalaman_m"], "kedalaman_m sondir"),
    )


def _validasi_boring(raw: object) -> BoringData | None:
    if raw is None:
        return None
    data = _ambil_field(raw, "boring")
    if "spt_n" not in data or "kedalaman_m" not in data:
        raise ValueError("Data boring wajib memuat spt_n dan kedalaman_m.")
    spt = data["spt_n"]
    if isinstance(spt, bool) or not isinstance(spt, (int, float)):
        raise ValueError("spt_n harus berupa bilangan bulat non-negatif.")
    spt_float = float(spt)
    if not math.isfinite(spt_float) or not spt_float.is_integer() or spt_float < 0.0:
        raise ValueError("spt_n harus berupa bilangan bulat non-negatif.")
    return BoringData(
        spt_n=int(spt_float),
        kedalaman_m=_angka_positif(data["kedalaman_m"], "kedalaman_m boring"),
    )


def validate_soil_data(
    sondir: Mapping[str, Any] | None,
    boring: Mapping[str, Any] | None,
    muka_air_tanah_m: float | None,
) -> SoilTestData:
    """Validasi input uji tanah pengguna.

    Args:
        sondir: Dict dengan ``qc_kg_cm2`` dan ``kedalaman_m``, atau ``None``.
        boring: Dict dengan ``spt_n`` dan ``kedalaman_m``, atau ``None``.
        muka_air_tanah_m: Kedalaman muka air tanah (meter, >= 0), atau ``None``.

    Returns:
        ``SoilTestData`` yang sudah tervalidasi.

    Raises:
        ValueError: Bila ada nilai tidak hingga, negatif, nol pada kedalaman/qc,
            SPT bukan bilangan bulat, atau field wajib hilang.
    """
    mat: float | None = None
    if muka_air_tanah_m is not None:
        mat = _angka_tidak_negatif(muka_air_tanah_m, "muka_air_tanah_m")
    return SoilTestData(
        sondir=_validasi_sondir(sondir),
        boring=_validasi_boring(boring),
        muka_air_tanah_m=mat,
    )


def _kategori_qc(qc: float) -> str:
    if qc < _AMBANG_QC[0]:
        return "dalam"
    if qc < _AMBANG_QC[1]:
        return "antara"
    return "dangkal"


def _kategori_spt(spt: int) -> str:
    if spt < _AMBANG_SPT[0]:
        return "dalam"
    if spt < _AMBANG_SPT[1]:
        return "antara"
    return "dangkal"


def _data_hilang(soil: SoilTestData) -> tuple[str, ...]:
    hilang: list[str] = []
    if soil.sondir is None:
        hilang.append("Data sondir (CPT) belum ada; nilai qc belum dapat ditinjau.")
    if soil.boring is None:
        hilang.append("Data boring/SPT belum ada; nilai N belum dapat ditinjau.")
    if soil.muka_air_tanah_m is None:
        hilang.append("Muka air tanah belum ada; kedalaman air tanah belum dapat ditinjau.")
    return tuple(hilang)


def _gabung_kategori(kategori: list[str]) -> str:
    if "dalam" in kategori:
        return "dalam"
    if "antara" in kategori:
        return "antara"
    return "dangkal"


def _jenis_indikasi(kategori: str) -> str:
    if kategori == "dalam":
        return (
            "Indikasi awal: pondasi dalam perlu dipertimbangkan (mis. tiang "
            "pancang/bor); jenis dan dimensi belum ditentukan."
        )
    if kategori == "dangkal":
        return (
            "Indikasi awal: pondasi dangkal dapat dipertimbangkan; jenis dan "
            "dimensi belum ditentukan."
        )
    return (
        "Belum dapat ditentukan: perlu verifikasi lanjutan antara pondasi "
        "dangkal dan dalam oleh ahli geoteknik."
    )


def _alasan_khusus(soil: SoilTestData, status_likuefaksi: str | None) -> list[str]:
    alasan: list[str] = []
    if soil.muka_air_tanah_m is not None and soil.muka_air_tanah_m < _AMBANG_MAT_DANGKAL_M:
        alasan.append(
            f"Muka air tanah dangkal ({soil.muka_air_tanah_m:.2f} m < 1,5 m): "
            "pertimbangkan pengaruh air tanah pada galian, daya dukung, dan durabilitas."
        )
    if status_likuefaksi == "tinggi":
        alasan.append(
            "Status likuefaksi dari pengguna: tinggi — perlu kajian khusus "
            "likuefaksi oleh ahli geoteknik sebelum memilih pondasi."
        )
    return alasan


def _validasi_parameter_skrining(jumlah_lantai: int, status_likuefaksi: str | None) -> None:
    if isinstance(jumlah_lantai, bool) or not isinstance(jumlah_lantai, int):
        raise ValueError("jumlah_lantai harus berupa bilangan bulat.")
    if jumlah_lantai < 1:
        raise ValueError("jumlah_lantai minimal 1.")
    if status_likuefaksi is not None and status_likuefaksi not in STATUS_BAHAYA:
        raise ValueError("Status likuefaksi tidak dikenal.")


def skrining_pondasi(
    soil: SoilTestData,
    jumlah_lantai: int = 1,
    status_likuefaksi: str | None = None,
) -> FoundationScreening:
    """Skrining awal indikasi pondasi berdasarkan data tanah pengguna.

    Aturan transparan (asumsi penyaringan awal, bukan SNI):
      - qc < 10 kg/cm² atau SPT N < 10: indikasi awal pondasi dalam.
      - qc 10-25 kg/cm² atau SPT N 10-30: perlu verifikasi lanjutan.
      - qc >= 25 kg/cm² atau SPT N >= 30: indikasi awal pondasi dangkal.
      - Bila kedua data ada dan berbeda kategori, dipakai kategori paling
        konservatif (dalam > antara > dangkal).
      - Bangunan >= 3 lantai tidak langsung diindikasikan pondasi dangkal.
      - Muka air tanah < 1,5 m dan likuefaksi tinggi dicatat sebagai catatan.

    Tanpa data sondir maupun boring/SPT, fungsi tidak pernah mengisi
    ``jenis_indikasi`` atau ``dimensi_indikasi``. ``dimensi_indikasi`` selalu
    ``None`` karena dimensi pondasi wajib dihitung ahli geoteknik.

    Args:
        soil: Data tanah tervalidasi.
        jumlah_lantai: Jumlah lantai bangunan (>= 1).
        status_likuefaksi: Status bahaya likuefaksi pengguna, atau ``None``.

    Returns:
        ``FoundationScreening`` yang dapat ditelusuri.

    Raises:
        ValueError: Bila ``jumlah_lantai`` atau status likuefaksi tidak valid.
    """
    _validasi_parameter_skrining(jumlah_lantai, status_likuefaksi)
    hilang = _data_hilang(soil)
    asumsi = (_ASUMSI_AMBANG, _ASUMSI_HASIL, _ASUMSI_TANPA_DIMENSI)
    alasan: list[str] = []

    if soil.sondir is None and soil.boring is None:
        alasan.append("Tidak ada data sondir (qc) maupun boring/SPT (N) yang dapat ditinjau.")
        if soil.muka_air_tanah_m is not None:
            alasan.append(
                f"Muka air tanah tercatat {soil.muka_air_tanah_m:.2f} m, tetapi belum "
                "cukup untuk indikasi jenis pondasi."
            )
        alasan.extend(_alasan_khusus(soil, status_likuefaksi))
        return FoundationScreening(
            status="data_tanah_kurang",
            jenis_indikasi=None,
            dimensi_indikasi=None,
            alasan=tuple(alasan),
            asumsi=asumsi,
            rujukan=_RUJUKAN,
            data_hilang=hilang,
            keyakinan="rendah",
        )

    kategori: list[str] = []
    if soil.sondir is not None:
        qc = soil.sondir.qc_kg_cm2
        kategori.append(_kategori_qc(qc))
        alasan.append(
            f"Nilai qc = {qc:.2f} kg/cm² pada kedalaman {soil.sondir.kedalaman_m:.2f} m "
            "dibanding ambang penyaringan awal (< 10, 10-25, >= 25 kg/cm²)."
        )
    if soil.boring is not None:
        spt = soil.boring.spt_n
        kategori.append(_kategori_spt(spt))
        alasan.append(
            f"Nilai SPT N = {spt} pada kedalaman {soil.boring.kedalaman_m:.2f} m "
            "dibanding ambang penyaringan awal (< 10, 10-30, >= 30)."
        )
    if len(set(kategori)) > 1:
        alasan.append(
            "Data sondir dan SPT berbeda kategori; dipakai kategori paling "
            "konservatif (dalam > antara > dangkal)."
        )
    hasil_kategori = _gabung_kategori(kategori)

    if jumlah_lantai >= 3 and hasil_kategori == "dangkal":
        hasil_kategori = "antara"
        alasan.append(
            f"Jumlah lantai {jumlah_lantai} (>= 3): indikasi pondasi dangkal tidak "
            "langsung disimpulkan; perlu kajian pondasi dalam/dangkal oleh ahli."
        )
    elif jumlah_lantai >= 3:
        alasan.append(
            f"Jumlah lantai {jumlah_lantai} (>= 3): verifikasi pondasi lebih ketat "
            "tetap diperlukan."
        )
    alasan.extend(_alasan_khusus(soil, status_likuefaksi))

    return FoundationScreening(
        status="indikasi_awal",
        jenis_indikasi=_jenis_indikasi(hasil_kategori),
        dimensi_indikasi=None,
        alasan=tuple(alasan),
        asumsi=asumsi,
        rujukan=_RUJUKAN,
        data_hilang=hilang,
        keyakinan="sedang",
    )


__all__ = [
    "BoringData",
    "FoundationScreening",
    "SoilTestData",
    "SondirData",
    "skrining_pondasi",
    "validate_soil_data",
]
