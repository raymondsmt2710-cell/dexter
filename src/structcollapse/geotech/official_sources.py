"""Registry sumber resmi geologi, kegempaan, dan bahaya geologi.

Dexter **tidak** menyalin atau mengambil dataset bahaya dari sumber resmi.
Registry ini hanya menyimpan tautan, kegunaan, dan status izin penggunaan
yang jujur: ``belum terverifikasi`` sampai pemilik data memberi izin tertulis.
Pengguna wajib membuka sumber resmi dan mematuhi ketentuan penggunaannya.
"""

from __future__ import annotations

from dataclasses import dataclass

_CATATAN_IZIN = (
    "Status izin penggunaan belum diverifikasi. Buka situs resmi dan ikuti "
    "ketentuan penggunaan data sebelum mengutip, mengunduh, atau memakai ulang."
)


@dataclass(frozen=True)
class OfficialSource:
    """Satu sumber resmi yang dapat dirujuk pengguna.

    Attributes:
        id: Kode unik sumber.
        nama: Nama tampilan sumber.
        institusi: Instansi penerbit.
        url: Tautan resmi (HTTPS).
        jenis: Jenis bahaya/informasi yang dicakup.
        kegunaan: Untuk apa sumber ini dibuka pengguna.
        izin_penggunaan: Status izin; selalu ``belum terverifikasi``.
        catatan: Peringatan penggunaan.
    """

    id: str
    nama: str
    institusi: str
    url: str
    jenis: tuple[str, ...]
    kegunaan: str
    izin_penggunaan: str = "belum terverifikasi"
    catatan: str = _CATATAN_IZIN


OFFICIAL_SOURCES: tuple[OfficialSource, ...] = (
    OfficialSource(
        id="inarisk",
        nama="InaRISK BNPB",
        institusi="Badan Nasional Penanggulangan Bencana (BNPB)",
        url="https://inarisk.bnpb.go.id/",
        jenis=("gempa", "banjir", "longsor", "likuefaksi"),
        kegunaan=(
            "Peta indeks bahaya dan risiko bencana untuk penyaringan awal "
            "lokasi; bukan penetapan tingkat bahaya resmi untuk tapak Anda."
        ),
    ),
    OfficialSource(
        id="badan_geologi_geomap",
        nama="Badan Geologi GeoMap",
        institusi="Kementerian ESDM - Badan Geologi",
        url="https://geologi.esdm.go.id/geomap",
        jenis=("geologi", "gempa", "longsor", "likuefaksi"),
        kegunaan="Informasi geologi, litologi, struktur, dan bahaya geologi regional.",
    ),
    OfficialSource(
        id="portal_mbg",
        nama="Portal MBG Badan Geologi",
        institusi="Kementerian ESDM - Badan Geologi",
        url="https://vsi.esdm.go.id/portalmbg/",
        jenis=("geologi", "gempa", "longsor", "likuefaksi"),
        kegunaan=(
            "Peta gerakan tanah, KRB gempa, KRB likuefaksi, litologi/geostruktur, "
            "patahan aktif, tsunami, dan amblesan."
        ),
    ),
    OfficialSource(
        id="magma",
        nama="MAGMA Indonesia",
        institusi="Kementerian ESDM - Badan Geologi",
        url="https://magma.esdm.go.id/",
        jenis=("geologi", "gempa"),
        kegunaan="Informasi aktivitas gunung api dan kegempaan terkait.",
    ),
    OfficialSource(
        id="bmkg_gempa",
        nama="BMKG Gempa Bumi",
        institusi="Badan Meteorologi, Klimatologi, dan Geofisika (BMKG)",
        url="https://www.bmkg.go.id/gempabumi/",
        jenis=("gempa",),
        kegunaan="Informasi gempa terkini, parameter kegempaan, dan guncangan.",
    ),
    OfficialSource(
        id="patgtl",
        nama="PATGTL Badan Geologi",
        institusi="Kementerian ESDM - Badan Geologi",
        url="https://geologi.esdm.go.id/patgtl",
        jenis=("geologi",),
        kegunaan="Informasi air tanah dan geologi tata lingkungan.",
    ),
    OfficialSource(
        id="artesis",
        nama="ARTESIS Badan Geologi",
        institusi="Kementerian ESDM - Badan Geologi",
        url="https://geologi.esdm.go.id/artesis/",
        jenis=("geologi",),
        kegunaan="Informasi cekungan air tanah dan kondisi air tanah.",
    ),
)


def list_sources(jenis: str | None = None) -> list[OfficialSource]:
    """Kembalikan sumber resmi; bila ``jenis`` diisi, saring sesuai jenis."""
    if jenis is None:
        return list(OFFICIAL_SOURCES)
    return [s for s in OFFICIAL_SOURCES if jenis in s.jenis]


__all__ = ["OFFICIAL_SOURCES", "OfficialSource", "list_sources"]
