"""Rute API perluasan Dexter: geologi/tanah, material, arsitektur, rekomendasi."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from structcollapse.api.dexter import PriceIn, RabLineOut
from structcollapse.architecture.styles import (
    ArchitectureStyle,
    get_style,
    list_styles,
)
from structcollapse.estimate.rab import RabLine
from structcollapse.geotech.hazard import (
    HAZARD_KINDS,
    HazardCard,
    buat_kartu_bahaya,
    validate_status_bahaya,
)
from structcollapse.geotech.official_sources import OfficialSource, list_sources
from structcollapse.geotech.soil import (
    FoundationScreening,
    skrining_pondasi,
    validate_soil_data,
)
from structcollapse.materials.catalog import list_materials
from structcollapse.recommendation.composer import (
    RecommendationRequest,
    susun_rekomendasi,
)

router = APIRouter(prefix="/api", tags=["perluasan"])

_DISCLAIMER_GEO = (
    "Hasil ini perkiraan awal untuk edukasi dan penyaringan lokasi, bukan "
    "penetapan tingkat bahaya resmi dan bukan pengganti penyelidikan tanah, "
    "peta resmi, atau kajian ahli geoteknik."
)


class _StrictModel(BaseModel):
    """Model dasar yang menolak field tak dikenal dan angka tak hingga."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


def _teks_wajib(value: str, nama: str, maks: int = 120) -> str:
    bersih = value.strip()
    if not bersih:
        raise ValueError(f"{nama} wajib diisi.")
    if len(bersih) > maks:
        raise ValueError(f"{nama} maksimal {maks} karakter.")
    if any(ord(ch) < 32 or 127 <= ord(ch) <= 159 for ch in bersih):
        raise ValueError(f"{nama} mengandung karakter kontrol.")
    return bersih


class SourceOut(_StrictModel):
    """Satu sumber resmi geologi/bahaya."""

    id: str
    nama: str
    institusi: str
    url: str
    jenis: list[str]
    kegunaan: str
    izin_penggunaan: str
    catatan: str


class MaterialAttributeOut(_StrictModel):
    """Satu atribut material beserta sumbernya."""

    kunci: str
    label: str
    nilai: str
    keterangan: str
    sumber: str
    sumber_url: str | None = None


class MaterialOut(_StrictModel):
    """Satu material pada katalog perbandingan."""

    slug: str
    nama: str
    kategori: str
    deskripsi: str
    atribut: list[MaterialAttributeOut]


class ArchitectureStyleOut(_StrictModel):
    """Satu gaya arsitektur beserta ilustrasi berlisensi."""

    slug: str
    nama: str
    kategori: str
    ringkasan: str
    sejarah: str
    ciri_khas: list[str]
    material_umum: list[str]
    respons_iklim: str
    elemen_dekoratif: list[str]
    elemen_struktural: list[str]
    lisensi_gambar: str
    gambar_url: str
    sumber_catatan: str


class SondirIn(_StrictModel):
    """Input satu bacaan sondir (CPT)."""

    qc_kg_cm2: float = Field(gt=0.0)
    kedalaman_m: float = Field(gt=0.0)


class BoringIn(_StrictModel):
    """Input satu bacaan boring (SPT)."""

    spt_n: int = Field(ge=0)
    kedalaman_m: float = Field(gt=0.0)


class RekomendasiIn(_StrictModel):
    """Input komposer rekomendasi 2-3 opsi."""

    luas_m2: float = Field(gt=0.0)
    jumlah_lantai: int = Field(ge=1)
    tinggi_lantai_m: float = Field(default=3.2, gt=0.0)
    provinsi: str
    kabupaten: str
    fungsi: str = "rumah_tinggal"
    sondir: SondirIn | None = None
    boring: BoringIn | None = None
    muka_air_tanah_m: float | None = Field(default=None, ge=0.0)
    status_bahaya: dict[str, str] | None = None
    preferensi_gaya: list[str] = Field(default_factory=list)
    preferensi_material: list[str] = Field(default_factory=list)
    prices: list[PriceIn] | None = None


class KoordinatOut(_StrictModel):
    """Koordinat lokasi yang dicatat pengguna."""

    latitude: float
    longitude: float


class HazardCardOut(_StrictModel):
    """Kartu bahaya berisi status pengguna dan tautan sumber resmi."""

    jenis: str
    judul: str
    status_pengguna: str
    catatan_pengguna: str
    sumber_resmi: list[SourceOut]
    peringatan: str


class FoundationScreeningOut(_StrictModel):
    """Hasil skrining awal pondasi."""

    status: str
    jenis_indikasi: str | None
    dimensi_indikasi: str | None
    alasan: list[str]
    asumsi: list[str]
    rujukan: list[str]
    data_hilang: list[str]
    keyakinan: str


class GeotechScreeningOut(_StrictModel):
    """Respons skrining geologi/tanah."""

    lokasi: str
    koordinat: KoordinatOut | None
    kartu_bahaya: list[HazardCardOut]
    skrining_pondasi: FoundationScreeningOut
    data_hilang: list[str]
    disclaimer: str
    perkiraan_awal: bool
    label: str


class RecommendationOptionOut(_StrictModel):
    """Satu opsi rekomendasi beserta alasan, risiko, dan keyakinan."""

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


class RecommendationOut(_StrictModel):
    """Respons rekomendasi: 2-3 opsi, skrining tanah, dan RAB dasar."""

    lokasi: str
    opsi: list[RecommendationOptionOut]
    skrining_pondasi: FoundationScreeningOut
    rab_dasar: list[RabLineOut]
    total_rab_dasar: float
    data_hilang_umum: list[str]
    disclaimer: str
    perkiraan_awal: bool
    label: str


class GeotechScreeningIn(_StrictModel):
    """Input skrining geologi/tanah dari lokasi dan data pengguna."""

    provinsi: str
    kabupaten: str
    latitude: float | None = Field(default=None, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    jumlah_lantai: int = Field(default=1, ge=1)
    sondir: SondirIn | None = None
    boring: BoringIn | None = None
    muka_air_tanah_m: float | None = Field(default=None, ge=0.0)
    status_bahaya: dict[str, str] | None = None
    catatan_bahaya: dict[str, str] | None = None

    @field_validator("provinsi")
    @classmethod
    def _cek_provinsi(cls, value: str) -> str:
        return _teks_wajib(value, "Provinsi")

    @field_validator("kabupaten")
    @classmethod
    def _cek_kabupaten(cls, value: str) -> str:
        return _teks_wajib(value, "Kabupaten/kota")

    @model_validator(mode="after")
    def _cek_koordinat(self) -> GeotechScreeningIn:
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Isi latitude dan longitude berpasangan atau kosongkan keduanya.")
        return self


def _source_out(source: OfficialSource) -> SourceOut:
    return SourceOut(
        id=source.id,
        nama=source.nama,
        institusi=source.institusi,
        url=source.url,
        jenis=list(source.jenis),
        kegunaan=source.kegunaan,
        izin_penggunaan=source.izin_penggunaan,
        catatan=source.catatan,
    )


def _style_out(style: ArchitectureStyle) -> ArchitectureStyleOut:
    return ArchitectureStyleOut(
        slug=style.slug,
        nama=style.nama,
        kategori=style.kategori,
        ringkasan=style.ringkasan,
        sejarah=style.sejarah,
        ciri_khas=list(style.ciri_khas),
        material_umum=list(style.material_umum),
        respons_iklim=style.respons_iklim,
        elemen_dekoratif=list(style.elemen_dekoratif),
        elemen_struktural=list(style.elemen_struktural),
        lisensi_gambar=style.lisensi_gambar,
        gambar_url=style.gambar_url,
        sumber_catatan=style.sumber_catatan,
    )


def _kartu_out(kartu: HazardCard) -> HazardCardOut:
    return HazardCardOut(
        jenis=kartu.jenis,
        judul=kartu.judul,
        status_pengguna=kartu.status_pengguna,
        catatan_pengguna=kartu.catatan_pengguna,
        sumber_resmi=[_source_out(s) for s in kartu.sumber_resmi],
        peringatan=kartu.peringatan,
    )


def _skrining_out(hasil: FoundationScreening) -> FoundationScreeningOut:
    return FoundationScreeningOut(
        status=hasil.status,
        jenis_indikasi=hasil.jenis_indikasi,
        dimensi_indikasi=hasil.dimensi_indikasi,
        alasan=list(hasil.alasan),
        asumsi=list(hasil.asumsi),
        rujukan=list(hasil.rujukan),
        data_hilang=list(hasil.data_hilang),
        keyakinan=hasil.keyakinan,
    )


def _rab_out(line: RabLine) -> RabLineOut:
    return RabLineOut(
        material=line.material,
        volume=line.volume,
        satuan=line.satuan,
        harga=line.harga,
        subtotal=line.subtotal,
        sumber=line.sumber,
        wilayah=line.wilayah,
        tanggal=line.tanggal,
        rumus=line.rumus,
        asumsi=line.asumsi,
    )


@router.get("/geologi/sumber", response_model=list[SourceOut])
def get_geologi_sumber() -> list[SourceOut]:
    """Daftar tautan sumber resmi geologi dan bahaya beserta status izinnya."""
    return [_source_out(s) for s in list_sources()]


@router.get("/material/katalog", response_model=list[MaterialOut])
def get_material_katalog() -> list[MaterialOut]:
    """Katalog tujuh material dengan sumber pada setiap atributnya."""
    return [
        MaterialOut(
            slug=m.slug,
            nama=m.nama,
            kategori=m.kategori,
            deskripsi=m.deskripsi,
            atribut=[
                MaterialAttributeOut(
                    kunci=a.kunci,
                    label=a.label,
                    nilai=a.nilai,
                    keterangan=a.keterangan,
                    sumber=a.sumber,
                    sumber_url=a.sumber_url,
                )
                for a in m.atribut
            ],
        )
        for m in list_materials()
    ]


@router.get("/arsitektur/gaya", response_model=list[ArchitectureStyleOut])
def get_arsitektur_gaya() -> list[ArchitectureStyleOut]:
    """Galeri sembilan gaya arsitektur dengan ilustrasi CC0."""
    return [_style_out(s) for s in list_styles()]


@router.get("/arsitektur/gaya/{slug}", response_model=ArchitectureStyleOut)
def get_arsitektur_gaya_detail(slug: str) -> ArchitectureStyleOut:
    """Detail satu gaya arsitektur berdasarkan slug."""
    style = get_style(slug)
    if style is None:
        raise HTTPException(status_code=404, detail="Gaya arsitektur tidak ditemukan.")
    return _style_out(style)


@router.post("/geologi/skrining", response_model=GeotechScreeningOut)
def post_geologi_skrining(payload: GeotechScreeningIn) -> GeotechScreeningOut:
    """Skrining awal lokasi: kartu bahaya pengguna dan indikasi pondasi.

    Endpoint tidak menetapkan tingkat bahaya dari koordinat; status bahaya
    berasal dari catatan pengguna atas sumber resmi. Tanpa data uji tanah,
    tidak ada jenis/dimensi pondasi yang disimpulkan.
    """
    try:
        soil = validate_soil_data(
            payload.sondir.model_dump() if payload.sondir is not None else None,
            payload.boring.model_dump() if payload.boring is not None else None,
            payload.muka_air_tanah_m,
        )
        status_bersih, catatan_bersih = validate_status_bahaya(
            payload.status_bahaya,
            payload.catatan_bahaya,
        )
        kartu = buat_kartu_bahaya(status_bersih, catatan_bersih)
        skrining = skrining_pondasi(
            soil,
            jumlah_lantai=payload.jumlah_lantai,
            status_likuefaksi=status_bersih.get("likuefaksi"),
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    data_hilang = list(skrining.data_hilang)
    for jenis in HAZARD_KINDS:
        if status_bersih.get(jenis, "belum_dicek") == "belum_dicek":
            data_hilang.append(f"Status bahaya {jenis} belum dicek di sumber resmi.")

    koordinat: KoordinatOut | None = None
    if payload.latitude is not None and payload.longitude is not None:
        koordinat = KoordinatOut(latitude=payload.latitude, longitude=payload.longitude)

    return GeotechScreeningOut(
        lokasi=f"{payload.kabupaten}, {payload.provinsi}",
        koordinat=koordinat,
        kartu_bahaya=[_kartu_out(k) for k in kartu],
        skrining_pondasi=_skrining_out(skrining),
        data_hilang=data_hilang,
        disclaimer=_DISCLAIMER_GEO,
        perkiraan_awal=True,
        label="perkiraan awal",
    )


@router.post("/rekomendasi", response_model=RecommendationOut)
def post_rekomendasi(payload: RekomendasiIn) -> RecommendationOut:
    """Susun 2-3 opsi rekomendasi awal dari lokasi, tanah, dan preferensi."""
    try:
        soil = validate_soil_data(
            payload.sondir.model_dump() if payload.sondir is not None else None,
            payload.boring.model_dump() if payload.boring is not None else None,
            payload.muka_air_tanah_m,
        )
        prices = (
            [price.model_dump() for price in payload.prices] if payload.prices is not None else None
        )
        hasil = susun_rekomendasi(
            RecommendationRequest(
                luas_m2=payload.luas_m2,
                jumlah_lantai=payload.jumlah_lantai,
                provinsi=payload.provinsi,
                kabupaten=payload.kabupaten,
                tinggi_lantai_m=payload.tinggi_lantai_m,
                fungsi=payload.fungsi,
                soil=soil,
                status_bahaya=payload.status_bahaya,
                preferensi_gaya=tuple(payload.preferensi_gaya),
                preferensi_material=tuple(payload.preferensi_material),
                prices=prices,
            )
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return RecommendationOut(
        lokasi=hasil.lokasi,
        opsi=[
            RecommendationOptionOut(
                kode=o.kode,
                judul=o.judul,
                struktur=o.struktur,
                material=o.material,
                gaya=o.gaya,
                gaya_nama=o.gaya_nama,
                pondasi_indikasi=o.pondasi_indikasi,
                estimasi_biaya=o.estimasi_biaya,
                faktor_biaya=o.faktor_biaya,
                kelebihan=o.kelebihan,
                risiko=o.risiko,
                alasan=o.alasan,
                data_hilang=o.data_hilang,
                tingkat_keyakinan=o.tingkat_keyakinan,
                alasan_keyakinan=o.alasan_keyakinan,
            )
            for o in hasil.opsi
        ],
        skrining_pondasi=_skrining_out(hasil.skrining_pondasi),
        rab_dasar=[_rab_out(line) for line in hasil.rab_dasar],
        total_rab_dasar=hasil.total_rab_dasar,
        data_hilang_umum=hasil.data_hilang_umum,
        disclaimer=hasil.disclaimer,
        perkiraan_awal=hasil.perkiraan_awal,
        label=hasil.label,
    )


__all__ = ["router"]
