"""Komposer rekomendasi 2-3 opsi Dexter.

Setiap opsi memadukan struktur, material, gaya arsitektur, indikasi pondasi
dari skrining tanah, dan estimasi biaya berbasis RAB yang dapat ditelusuri.
Semua hasil adalah **perkiraan awal**; Dexter tidak pernah memberi tingkat
keyakinan tinggi karena belum ada validasi ahli geoteknik/insinyur struktur.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from structcollapse.architecture.styles import ArchitectureStyle, get_style
from structcollapse.estimate.estimate import PERKIRAAN_AWAL, estimate_material
from structcollapse.estimate.prices import DEFAULT_PRICES, PriceItem, validate_price
from structcollapse.estimate.rab import RabLine, susun_rab
from structcollapse.geotech.hazard import validate_status_bahaya
from structcollapse.geotech.soil import (
    FoundationScreening,
    SoilTestData,
    skrining_pondasi,
    validate_soil_data,
)
from structcollapse.materials.catalog import get_material

_DEFAULT_GAYA: tuple[str, ...] = ("tropis", "minimalis", "industrial")
_DISCLAIMER = (
    "Semua hasil adalah perkiraan awal untuk edukasi. Rekomendasi ini bukan "
    "pengganti penyelidikan tanah, perhitungan struktur, desain arsitektur, "
    "atau pengesahan insinyur sipil/ahli geoteknik. Tanpa data uji tanah, "
    "jenis dan dimensi pondasi tidak ditentukan."
)
_PESAN_HARGA_CONTOH = "Harga satuan masih memakai harga contoh; belum ada survei harga lokal."
_PESAN_VALIDASI = "Belum ada validasi ahli geoteknik dan insinyur struktur."
_PESAN_BELUM_PONDASI = (
    "Belum dapat ditentukan tanpa data uji tanah; wajib penyelidikan tanah "
    "dan validasi ahli geoteknik."
)
_PESAN_DATA_TANAH_KURANG = (
    "Keyakinan rendah: belum ada data uji tanah (sondir/boring) sehingga jenis "
    "dan dimensi pondasi belum dapat ditentukan; bukan hasil validasi ahli."
)
_PESAN_DATA_TANAH_ADA = (
    "Keyakinan sedang: data uji tanah tersedia untuk skrining awal, tetapi "
    "belum divalidasi ahli geoteknik; Dexter tidak memberi keyakinan tinggi."
)


@dataclass(frozen=True)
class RecommendationRequest:
    """Permintaan rekomendasi awal.

    Attributes:
        luas_m2: Luas lantai per lantai (m²), harus > 0.
        jumlah_lantai: Jumlah lantai, bilangan bulat >= 1.
        provinsi: Nama provinsi (wajib).
        kabupaten: Nama kabupaten/kota (wajib).
        tinggi_lantai_m: Tinggi lantai asumsi (m), harus > 0. Saat ini hanya
            dicatat sebagai asumsi; RAB Dexter memakai koefisien per m² lantai.
        fungsi: Fungsi bangunan, mis. ``rumah_tinggal``.
        soil: ``SoilTestData``, mapping data tanah, atau ``None``.
        status_bahaya: Peta status bahaya pengguna, atau ``None``.
        preferensi_gaya: Urutan slug gaya arsitektur yang disukai.
        preferensi_material: Urutan slug material yang disukai.
        prices: Daftar ``PriceItem``/mapping harga; ``None`` memakai harga contoh.
    """

    luas_m2: float
    jumlah_lantai: int
    provinsi: str
    kabupaten: str
    tinggi_lantai_m: float = 3.2
    fungsi: str = "rumah_tinggal"
    soil: SoilTestData | Mapping[str, Any] | None = None
    status_bahaya: Mapping[str, str] | None = None
    preferensi_gaya: Sequence[str] = ()
    preferensi_material: Sequence[str] = ()
    prices: Sequence[PriceItem | Mapping[str, object]] | None = None


@dataclass(frozen=True)
class RecommendationOption:
    """Satu opsi rekomendasi yang dapat ditelusuri."""

    kode: str
    judul: str
    struktur: str
    material: str
    gaya: str
    gaya_nama: str
    pondasi_indikasi: str
    estimasi_biaya: float
    faktor_biaya: float
    kelebihan: list[str]
    risiko: list[str]
    alasan: list[str]
    data_hilang: list[str]
    tingkat_keyakinan: str
    alasan_keyakinan: str


@dataclass(frozen=True)
class RecommendationResult:
    """Hasil komposer: 2-3 opsi dan dasar RAB yang dipakai."""

    lokasi: str
    opsi: list[RecommendationOption]
    skrining_pondasi: FoundationScreening
    rab_dasar: list[RabLine]
    total_rab_dasar: float
    data_hilang_umum: list[str]
    disclaimer: str
    perkiraan_awal: bool = True
    label: str = PERKIRAAN_AWAL


@dataclass(frozen=True)
class _InputDasar:
    luas_m2: float
    jumlah_lantai: int
    tinggi_lantai_m: float
    provinsi: str
    kabupaten: str
    fungsi: str


@dataclass(frozen=True)
class _Konteks:
    input: _InputDasar
    pref_gaya: tuple[ArchitectureStyle, ...]
    pref_material: tuple[str, ...]
    total_rab: float
    skrining: FoundationScreening
    keyakinan: str
    alasan_keyakinan: str
    pakai_harga_contoh: bool


@dataclass(frozen=True)
class _SpekOpsi:
    kode: str
    judul: str
    struktur: str
    material: str
    faktor_biaya: float
    kelebihan: tuple[str, ...]
    risiko: tuple[str, ...]
    data_hilang_tambahan: tuple[str, ...]


_SPEK_BETON_BATA = _SpekOpsi(
    kode="beton_bata",
    judul="Beton + bata merah",
    struktur="Rangka beton bertulang (kolom, balok, pelat) dengan dinding bata merah.",
    material="Beton bertulang + bata merah",
    faktor_biaya=1.00,
    kelebihan=(
        "Teknologi beton dan bata merah mudah ditemukan di banyak daerah.",
        "Bata merah tidak dimakan rayap dan relatif tahan api.",
        "Dapat dirancang untuk berbagai jumlah lantai oleh insinyur struktur.",
    ),
    risiko=(
        "Dinding bata merah relatif berat sehingga menambah beban gempa.",
        "Mutu beton sangat bergantung pelaksanaan, curing, dan pengawasan.",
        "Harga semen dan bata berfluktuasi; wajib survei harga lokal.",
    ),
    data_hilang_tambahan=(
        "Dimensi dan tulangan beton belum dihitung insinyur struktur.",
        "Mutu bata merah dan mortar belum diverifikasi.",
    ),
)

_SPEK_BETON_BATA_RINGAN = _SpekOpsi(
    kode="beton_bata_ringan",
    judul="Beton + bata ringan",
    struktur="Rangka beton bertulang (kolom, balok, pelat) dengan dinding bata ringan.",
    material="Beton bertulang + bata ringan (AAC)",
    faktor_biaya=1.05,
    kelebihan=(
        "Dinding bata ringan lebih ringan daripada bata merah.",
        "Bata ringan tidak dimakan rayap dan mudah dipasang.",
        "Rangka beton tetap familiar bagi banyak kontraktor.",
    ),
    risiko=(
        "Bata ringan menyerap air bila plester dan kedap air kurang memadai.",
        "Kualitas dan harga AAC bervariasi antar merek dan wilayah.",
        "Retak rambut pada sambungan/plester perlu perawatan.",
    ),
    data_hilang_tambahan=(
        "Dimensi dan tulangan beton belum dihitung insinyur struktur.",
        "Mutu bata ringan dan sistem plester belum diverifikasi.",
    ),
)

_SPEK_BAJA_BATA_RINGAN = _SpekOpsi(
    kode="baja_bata_ringan",
    judul="Baja + bata ringan",
    struktur="Rangka baja struktural dengan dinding bata ringan.",
    material="Baja struktural + bata ringan (AAC)",
    faktor_biaya=1.20,
    kelebihan=(
        "Rangka baja dapat dipasang relatif cepat dan ringan untuk bentang tertentu.",
        "Bata ringan mengurangi beban dinding dibanding bata merah.",
        "Cocok untuk prefabrikasi dengan kendali mutu bengkel.",
    ),
    risiko=(
        "Baja rentan korosi dan kehilangan kekuatan pada suhu tinggi.",
        "Sambungan dan stabilitas rangka baja wajib dihitung ahli.",
        "Harga baja fluktuatif dan pelapisan perlu perawatan berkala.",
    ),
    data_hilang_tambahan=(
        "Perhitungan sambungan baja dan proteksi kebakaran belum ada.",
        "Mutu bata ringan dan sistem plester belum diverifikasi.",
    ),
)

_SPEK_KAYU = _SpekOpsi(
    kode="kayu_bata_ringan",
    judul="Kayu + bata ringan",
    struktur=(
        "Rangka kayu untuk bangunan sampai 2 lantai dengan dinding bata ringan; "
        "sambungan dan proteksi kebakaran wajib dihitung ahli."
    ),
    material="Kayu + bata ringan (AAC)",
    faktor_biaya=0.95,
    kelebihan=(
        "Kayu adalah material terbarukan bila bersumber lestari.",
        "Ringan dan mudah dikerjakan untuk bangunan sampai 2 lantai.",
        "Bata ringan mengurangi beban dinding.",
    ),
    risiko=(
        "Kayu rentan rayap, jamur, dan kebakaran tanpa pengawetan/proteksi.",
        "Kekuatan kayu bervariasi menurut jenis, kelas mutu, dan kadar air.",
        "Perawatan berkala diperlukan, terutama pada sambungan dan paparan air.",
    ),
    data_hilang_tambahan=(
        "Kelas mutu, kadar air, sambungan, dan pengawetan kayu belum diverifikasi ahli.",
    ),
)

_SPEK_BAMBU = _SpekOpsi(
    kode="bambu_bata_ringan",
    judul="Bambu + bata ringan",
    struktur=(
        "Rangka bambu terkonsep untuk bangunan sampai 2 lantai dengan dinding "
        "bata ringan; kekuatan, sambungan, dan pengawetan wajib diuji/dihitung ahli."
    ),
    material="Bambu + bata ringan (AAC)",
    faktor_biaya=0.95,
    kelebihan=(
        "Bambu cepat tumbuh dan dapat diperbarui bila dikelola lestari.",
        "Sangat ringan dan memiliki rasio kekuatan terhadap berat yang baik.",
        "Bata ringan mengurangi beban dinding.",
    ),
    risiko=(
        "Bambu rentan rayap, jamur, dan kebakaran tanpa pengawetan/proteksi.",
        "Variasi kekuatan antar batang dan sambungan cukup besar.",
        "Perawatan dan penggantian elemen berkala perlu direncanakan.",
    ),
    data_hilang_tambahan=(
        "Kekuatan batang, sambungan, dan pengawetan bambu belum diuji/diverifikasi ahli.",
    ),
)


def _angka_positif(value: object, nama: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{nama} harus berupa angka.")
    angka = float(value)
    if not math.isfinite(angka) or angka <= 0.0:
        raise ValueError(f"{nama} harus angka berhingga lebih dari 0.")
    return angka


def _teks_wajib(value: object, nama: str, maks: int = 120) -> str:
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


def _validasi_input(req: RecommendationRequest) -> _InputDasar:
    luas = _angka_positif(req.luas_m2, "luas_m2")
    if (
        isinstance(req.jumlah_lantai, bool)
        or not isinstance(req.jumlah_lantai, int)
        or req.jumlah_lantai < 1
    ):
        raise ValueError("jumlah_lantai harus bilangan bulat minimal 1.")
    tinggi = _angka_positif(req.tinggi_lantai_m, "tinggi_lantai_m")
    return _InputDasar(
        luas_m2=luas,
        jumlah_lantai=req.jumlah_lantai,
        tinggi_lantai_m=tinggi,
        provinsi=_teks_wajib(req.provinsi, "Provinsi"),
        kabupaten=_teks_wajib(req.kabupaten, "Kabupaten/kota"),
        fungsi=_teks_wajib(req.fungsi, "Fungsi bangunan"),
    )


def _iter_pref(pref: object) -> tuple[object, ...]:
    if pref is None:
        return ()
    if isinstance(pref, str):
        return (pref,)
    if isinstance(pref, Sequence):
        return tuple(pref)
    raise ValueError("Preferensi harus berupa daftar teks.")


def _normalisasi_gaya(pref: Sequence[str] | None) -> tuple[ArchitectureStyle, ...]:
    hasil: list[ArchitectureStyle] = []
    terlihat: set[str] = set()
    for raw in _iter_pref(pref):
        if not isinstance(raw, str) or not raw.strip():
            raise ValueError("Preferensi gaya tidak valid.")
        slug = raw.strip()
        if slug in terlihat:
            continue
        style = get_style(slug)
        if style is None:
            raise ValueError(f"Gaya preferensi tidak dikenal: {slug}.")
        terlihat.add(slug)
        hasil.append(style)
    return tuple(hasil)


def _normalisasi_material(pref: Sequence[str] | None) -> tuple[str, ...]:
    hasil: list[str] = []
    terlihat: set[str] = set()
    for raw in _iter_pref(pref):
        if not isinstance(raw, str) or not raw.strip():
            raise ValueError("Preferensi material tidak valid.")
        slug = raw.strip()
        if slug in terlihat:
            continue
        if get_material(slug) is None:
            raise ValueError(f"Material preferensi tidak dikenal: {slug}.")
        terlihat.add(slug)
        hasil.append(slug)
    return tuple(hasil)


def _normalisasi_soil(
    raw: SoilTestData | Mapping[str, Any] | None,
) -> SoilTestData | None:
    if raw is None:
        return None
    if isinstance(raw, SoilTestData):
        sondir = (
            None
            if raw.sondir is None
            else {"qc_kg_cm2": raw.sondir.qc_kg_cm2, "kedalaman_m": raw.sondir.kedalaman_m}
        )
        boring = (
            None
            if raw.boring is None
            else {"spt_n": raw.boring.spt_n, "kedalaman_m": raw.boring.kedalaman_m}
        )
        return validate_soil_data(sondir, boring, raw.muka_air_tanah_m)
    if isinstance(raw, Mapping):
        return validate_soil_data(
            raw.get("sondir"),
            raw.get("boring"),
            raw.get("muka_air_tanah_m"),
        )
    raise ValueError("Data tanah harus berupa SoilTestData atau objek.")


def _normalisasi_harga(
    prices: Sequence[PriceItem | Mapping[str, object]] | None,
) -> tuple[list[PriceItem], bool]:
    if prices is None:
        return list(DEFAULT_PRICES), True
    if isinstance(prices, (str, bytes)) or not isinstance(prices, Sequence):
        raise ValueError("Daftar harga harus berupa urutan harga satuan.")
    items: list[PriceItem] = []
    for raw in prices:
        if isinstance(raw, PriceItem):
            items.append(
                validate_price(
                    {
                        "material": raw.material,
                        "satuan": raw.satuan,
                        "wilayah": raw.wilayah,
                        "harga": raw.harga,
                        "sumber": raw.sumber,
                        "tanggal": raw.tanggal,
                    }
                )
            )
        elif isinstance(raw, Mapping):
            items.append(validate_price(dict(raw)))
        else:
            raise ValueError("Format harga satuan tidak valid.")
    return items, False


def _unik(items: list[str]) -> list[str]:
    terlihat: set[str] = set()
    hasil: list[str] = []
    for item in items:
        if item not in terlihat:
            terlihat.add(item)
            hasil.append(item)
    return hasil


def _spek_opsi(jumlah_lantai: int, pref_material: tuple[str, ...]) -> list[_SpekOpsi]:
    opsi = [_SPEK_BETON_BATA, _SPEK_BETON_BATA_RINGAN, _SPEK_BAJA_BATA_RINGAN]
    wood = next((m for m in pref_material if m in {"kayu", "bambu"}), None)
    if wood is not None and jumlah_lantai <= 2:
        opsi[2] = _SPEK_KAYU if wood == "kayu" else _SPEK_BAMBU
    return opsi


def _pilih_gaya(indeks: int, pref: tuple[ArchitectureStyle, ...]) -> ArchitectureStyle:
    if pref:
        return pref[indeks % len(pref)]
    style = get_style(_DEFAULT_GAYA[indeks % len(_DEFAULT_GAYA)])
    if style is None:  # pragma: no cover - katalog bawaan selalu lengkap
        raise RuntimeError("Gaya default Dexter hilang.")
    return style


_MATERIAL_OPSI_KODE: dict[str, tuple[str, ...]] = {
    "beton": ("beton_bata", "beton_bata_ringan"),
    "baja": ("baja_bata_ringan",),
    "baja_ringan": (),
    "kayu": ("kayu_bata_ringan",),
    "bambu": ("bambu_bata_ringan",),
    "bata": ("beton_bata",),
    "bata_ringan": (
        "beton_bata_ringan",
        "baja_bata_ringan",
        "kayu_bata_ringan",
        "bambu_bata_ringan",
    ),
}


def _nama_material(slug: str) -> str:
    info = get_material(slug)
    return info.nama if info is not None else slug


def _pesan_preferensi_material(
    pref_material: tuple[str, ...],
    jumlah_lantai: int,
) -> list[str]:
    if not pref_material:
        return []
    spek = _spek_opsi(jumlah_lantai, pref_material)
    kode_terpilih = {s.kode for s in spek}
    judul = {s.kode: s.judul for s in spek}
    pesan: list[str] = []
    for slug in pref_material:
        nama = _nama_material(slug)
        kode_opsi = [k for k in _MATERIAL_OPSI_KODE.get(slug, ()) if k in kode_terpilih]
        if kode_opsi:
            daftar = ", ".join(judul[k] for k in kode_opsi)
            pesan.append(f"Preferensi material {nama} terwakili pada opsi: {daftar}.")
        elif slug in {"kayu", "bambu"} and jumlah_lantai > 2:
            pesan.append(
                f"Preferensi material {nama} belum dapat dijadikan opsi karena "
                f"jumlah lantai {jumlah_lantai} > 2; perlu kajian khusus."
            )
        elif slug in {"kayu", "bambu"}:
            pesan.append(
                f"Preferensi material {nama} belum dapat dijadikan opsi karena "
                "hanya satu opsi kayu/bambu yang disediakan; perlu kajian khusus."
            )
        else:
            pesan.append(
                f"Preferensi material {nama} belum dapat dijadikan opsi tersendiri "
                "di luar tiga opsi pembanding awal; perlu kajian khusus."
            )
    return pesan


def _alasan_opsi(
    spek: _SpekOpsi,
    style: ArchitectureStyle,
    ctx: _Konteks,
    biaya: float,
) -> list[str]:
    inp = ctx.input
    alasan = [
        (
            f"Opsi {spek.judul} memadukan {spek.material} untuk bangunan "
            f"{inp.jumlah_lantai} lantai dengan luas {inp.luas_m2:.2f} m² per lantai."
        ),
        (
            f"Estimasi biaya = total RAB dasar Rp{ctx.total_rab:,.0f} x faktor "
            f"pembanding {spek.faktor_biaya:.2f} = Rp{biaya:,.0f}. Faktor "
            f"{spek.faktor_biaya:.2f} adalah asumsi pembanding awal Dexter, bukan "
            "harga penawaran."
        ),
        (
            "Estimasi RAB memakai koefisien per m² lantai; tinggi lantai input "
            f"{inp.tinggi_lantai_m:.2f} m belum dimodelkan terpisah."
        ),
    ]
    if ctx.pref_gaya:
        alasan.append(f"Gaya {style.nama} mengikuti preferensi pengguna.")
    else:
        alasan.append(
            f"Gaya {style.nama} dipilih dari urutan default Dexter (tropis, minimalis, industrial)."
        )
    if _opsi_kayu_terpilih(spek, inp.jumlah_lantai):
        bahan = "kayu" if "kayu" in spek.kode else "bambu"
        alasan.append(
            f"Opsi {bahan} ditampilkan karena preferensi pengguna dan jumlah "
            f"lantai {inp.jumlah_lantai} <= 2; tetap memerlukan desain ahli."
        )
    alasan.extend(_pesan_preferensi_material(ctx.pref_material, inp.jumlah_lantai))
    return alasan


def _opsi_kayu_terpilih(spek: _SpekOpsi, jumlah_lantai: int) -> bool:
    if jumlah_lantai > 2:
        return False
    return spek.kode in {"kayu_bata_ringan", "bambu_bata_ringan"}


def _data_hilang_opsi(spek: _SpekOpsi, ctx: _Konteks) -> list[str]:
    items = list(ctx.skrining.data_hilang)
    if ctx.pakai_harga_contoh:
        items.append(_PESAN_HARGA_CONTOH)
    items.extend(spek.data_hilang_tambahan)
    items.append(_PESAN_VALIDASI)
    return _unik(items)


def _buat_opsi(
    spek: _SpekOpsi,
    indeks: int,
    ctx: _Konteks,
) -> RecommendationOption:
    style = _pilih_gaya(indeks, ctx.pref_gaya)
    biaya = ctx.total_rab * spek.faktor_biaya
    if not math.isfinite(biaya):
        raise ValueError("Estimasi biaya terlalu besar atau tidak valid; periksa luas dan harga.")
    indikasi = ctx.skrining.jenis_indikasi or _PESAN_BELUM_PONDASI
    return RecommendationOption(
        kode=spek.kode,
        judul=spek.judul,
        struktur=spek.struktur,
        material=spek.material,
        gaya=style.slug,
        gaya_nama=style.nama,
        pondasi_indikasi=indikasi,
        estimasi_biaya=biaya,
        faktor_biaya=spek.faktor_biaya,
        kelebihan=list(spek.kelebihan),
        risiko=list(spek.risiko),
        alasan=_alasan_opsi(spek, style, ctx, biaya),
        data_hilang=_data_hilang_opsi(spek, ctx),
        tingkat_keyakinan=ctx.keyakinan,
        alasan_keyakinan=ctx.alasan_keyakinan,
    )


def susun_rekomendasi(req: RecommendationRequest) -> RecommendationResult:
    """Susun 2-3 opsi rekomendasi awal dari input pengguna.

    Aturan:
      - Default tiga opsi: beton+bata, beton+bata ringan, baja+bata ringan.
      - Preferensi kayu/bambu hanya menggantikan opsi ketiga bila jumlah
        lantai <= 2; untuk lebih dari 2 lantai preferensi dicatat sebagai data
        yang belum dapat dipenuhi.
      - Biaya tiap opsi = total RAB dasar x faktor pembanding awal
        (1,00 / 1,05 / 1,20 / 0,95).
      - Keyakinan ``rendah`` tanpa data uji tanah, ``sedang`` dengan data uji
        tanah; tidak pernah ``tinggi`` karena belum divalidasi ahli.
      - Tanpa data tanah, ``pondasi_indikasi`` selalu menyatakan belum dapat
        ditentukan dan tidak memuat dimensi.

    Args:
        req: Permintaan rekomendasi.

    Returns:
        ``RecommendationResult`` berisi opsi, skrining, dan RAB dasar.

    Raises:
        ValueError: Bila input, preferensi, status bahaya, tanah, atau harga
            tidak valid.
    """
    dasar = _validasi_input(req)
    pref_gaya = _normalisasi_gaya(req.preferensi_gaya)
    pref_material = _normalisasi_material(req.preferensi_material)
    soil = _normalisasi_soil(req.soil)
    status_bahaya, _ = validate_status_bahaya(req.status_bahaya, None)
    prices, pakai_harga_contoh = _normalisasi_harga(req.prices)

    skrining = skrining_pondasi(
        soil if soil is not None else SoilTestData(),
        jumlah_lantai=dasar.jumlah_lantai,
        status_likuefaksi=status_bahaya.get("likuefaksi"),
    )
    lines = estimate_material(dasar.luas_m2, dasar.jumlah_lantai)
    rab, total = susun_rab(lines, prices)

    ada_data_tanah = soil is not None and (soil.sondir is not None or soil.boring is not None)
    keyakinan = "sedang" if ada_data_tanah else "rendah"
    alasan_keyakinan = _PESAN_DATA_TANAH_ADA if ada_data_tanah else _PESAN_DATA_TANAH_KURANG

    ctx = _Konteks(
        input=dasar,
        pref_gaya=pref_gaya,
        pref_material=pref_material,
        total_rab=total,
        skrining=skrining,
        keyakinan=keyakinan,
        alasan_keyakinan=alasan_keyakinan,
        pakai_harga_contoh=pakai_harga_contoh,
    )
    spek = _spek_opsi(dasar.jumlah_lantai, pref_material)
    opsi = [_buat_opsi(s, i, ctx) for i, s in enumerate(spek)]

    data_hilang_umum = list(skrining.data_hilang)
    if pakai_harga_contoh:
        data_hilang_umum.append(_PESAN_HARGA_CONTOH)
    data_hilang_umum.append(_PESAN_VALIDASI)
    pref_wood = [m for m in pref_material if m in {"kayu", "bambu"}]
    if pref_wood and dasar.jumlah_lantai > 2:
        data_hilang_umum.append(
            f"Preferensi material {', '.join(pref_wood)} belum dapat dijadikan "
            f"opsi karena jumlah lantai {dasar.jumlah_lantai} > 2; perlu kajian khusus."
        )

    return RecommendationResult(
        lokasi=f"{dasar.kabupaten}, {dasar.provinsi}",
        opsi=opsi,
        skrining_pondasi=skrining,
        rab_dasar=rab,
        total_rab_dasar=total,
        data_hilang_umum=_unik(data_hilang_umum),
        disclaimer=_DISCLAIMER,
        perkiraan_awal=True,
        label=PERKIRAAN_AWAL,
    )


__all__ = [
    "RecommendationOption",
    "RecommendationRequest",
    "RecommendationResult",
    "susun_rekomendasi",
]
