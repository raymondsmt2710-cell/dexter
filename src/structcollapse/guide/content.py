"""Konten panduan struktur 6 komponen untuk Dexter.

Isi hanya penjelasan kualitatif dan rumus geometri/volume dasar. Tidak ada
angka SNI, dimensi, atau tulangan yang diclaim di sini — desain wajib dihitung
dan disahkan insinyur sipil berwenang.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

ComponentSlug = Literal["pondasi", "sloof", "kolom", "balok", "pelat", "atap"]

_ASUMSI_BEBAN = "Beban mengikuti SNI 1727 — edisi perlu dikonfirmasi."
_ASUMSI_DESAIN = "Dimensi dan tulangan ditentukan insinyur sipil berwenang."


@dataclass(frozen=True)
class Formula:
    """Satu rumus dasar yang ditampilkan di panduan.

    Attributes:
        name: Nama singkat rumus, mis. ``"Volume beton"``.
        ekspresi: Rumus dalam bentuk teks, mis. ``"V = p x l x t"``.
        satuan: Satuan hasil rumus, mis. ``"m³"``.
        keterangan: Penjelasan singkat simbol.
    """

    name: str
    ekspresi: str
    satuan: str
    keterangan: str


@dataclass(frozen=True)
class GuideArticle:
    """Satu artikel panduan untuk satu komponen struktur."""

    slug: ComponentSlug
    judul: str
    ringkasan: str
    fungsi: list[str]
    rumus: list[Formula]
    asumsi: list[str]
    kesalahan_umum: list[str]
    satuan: list[str]

    @property
    def gambar_url(self) -> str:
        """URL gambar skematis komponen (SVG statis di ``web/public/panduan``)."""
        return f"/panduan/{self.slug}.svg"


GUIDE_ARTICLES: tuple[GuideArticle, ...] = (
    GuideArticle(
        slug="pondasi",
        judul="Pondasi",
        ringkasan=(
            "Pondasi menyalurkan beban bangunan ke tanah. Jenis dan dimensinya "
            "ditentukan dari daya dukung tanah dan beban yang dihitung insinyur."
        ),
        fungsi=[
            "Menyalurkan beban kolom dan dinding ke tanah.",
            "Mencegah penurunan tidak merata yang merusak struktur di atasnya.",
        ],
        rumus=[
            Formula(
                name="Volume beton",
                ekspresi="V = p x l x t",
                satuan="m³",
                keterangan="p = panjang, l = lebar, t = tebal/tinggi pondasi (m).",
            ),
        ],
        asumsi=[
            _ASUMSI_DESAIN,
            "Daya dukung tanah harus dari penyelidikan tanah (bukan asumsi).",
        ],
        kesalahan_umum=[
            "Menebak daya dukung tanah tanpa penyelidikan tanah.",
            "Menganggap pondasi seragam untuk semua jenis tanah.",
        ],
        satuan=["m", "m²", "m³"],
    ),
    GuideArticle(
        slug="sloof",
        judul="Sloof",
        ringkasan=(
            "Sloof menghubungkan pondasi dan kolom, menahan dinding serta "
            "mengikat sistem struktur di bagian bawah."
        ),
        fungsi=[
            "Mengikat pondasi dan kolom menjadi satu kesatuan.",
            "Menahan beban dinding di atasnya.",
        ],
        rumus=[
            Formula(
                name="Volume beton",
                ekspresi="V = b x h x L",
                satuan="m³",
                keterangan="b = lebar, h = tinggi, L = panjang total sloof (m).",
            ),
        ],
        asumsi=[
            _ASUMSI_DESAIN,
            "Panjang total L dihitung dari denah, termasuk pertemuan.",
        ],
        kesalahan_umum=[
            "Menghitung panjang tanpa memperhitungkan pertemuan antar sloof.",
            "Mengabaikan pembesian pada sambungan.",
        ],
        satuan=["m", "m²", "m³"],
    ),
    GuideArticle(
        slug="kolom",
        judul="Kolom",
        ringkasan=(
            "Kolom adalah elemen vertikal yang menerima beban aksial dan lentur. "
            "Dimensi dan tulangannya wajib dihitung insinyur."
        ),
        fungsi=[
            "Meneruskan beban lantai dan atap ke pondasi.",
            "Menahan momen dari beban lateral (gempa, angin).",
        ],
        rumus=[
            Formula(
                name="Luas penampang",
                ekspresi="A = b x h",
                satuan="m²",
                keterangan="b = lebar, h = tinggi penampang kolom (m).",
            ),
        ],
        asumsi=[
            _ASUMSI_DESAIN,
            _ASUMSI_BEBAN,
            "Beban gempa mengikuti SNI 1726 — edisi perlu dikonfirmasi.",
        ],
        kesalahan_umum=[
            "Memperbesar dimensi tanpa memperhitungkan tulangan.",
            "Mengabaikan efek beban lateral.",
        ],
        satuan=["m", "m²"],
    ),
    GuideArticle(
        slug="balok",
        judul="Balok",
        ringkasan=(
            "Balok memikul beban lantai dan atap lalu menyalurkannya ke kolom. "
            "Dimensi dan tulangan wajib dihitung insinyur."
        ),
        fungsi=[
            "Menahan beban lentur dari pelat dan dinding.",
            "Menyalurkan beban ke kolom.",
        ],
        rumus=[
            Formula(
                name="Volume beton",
                ekspresi="V = b x h x L",
                satuan="m³",
                keterangan="b = lebar, h = tinggi balok, L = panjang bentang (m).",
            ),
        ],
        asumsi=[
            _ASUMSI_DESAIN,
            "Panjang L adalah bentang bersih atau panjang total sesuai gambar.",
        ],
        kesalahan_umum=[
            "Menganggap balok memikul beban tanpa memperhitungkan pelat.",
            "Mengabaikan tumpuan jepit/sendi saat menghitung momen.",
        ],
        satuan=["m", "m²", "m³"],
    ),
    GuideArticle(
        slug="pelat",
        judul="Pelat",
        ringkasan=(
            "Pelat adalah lantai (atau atap datar) yang memikul beban lalu "
            "menyalurkannya ke balok. Ketebalan dan tulangan wajib dihitung."
        ),
        fungsi=[
            "Memikul beban hidup dan beban mati lantai.",
            "Menyalurkan beban ke balok penyangga.",
        ],
        rumus=[
            Formula(
                name="Volume beton",
                ekspresi="V = A x t",
                satuan="m³",
                keterangan="A = luas pelat, t = ketebalan pelat (m).",
            ),
        ],
        asumsi=[
            _ASUMSI_DESAIN,
            _ASUMSI_BEBAN,
            "Beban hidup mengikuti SNI 1727 — edisi perlu dikonfirmasi.",
        ],
        kesalahan_umum=[
            "Menganggap pelat aman tanpa memeriksa lendutan.",
            "Mengabaikan penulangan dua arah pada pelat dua arah.",
        ],
        satuan=["m", "m²", "m³"],
    ),
    GuideArticle(
        slug="atap",
        judul="Rangka Atap",
        ringkasan=(
            "Rangka atap memikul beban atap dan beban angin. Kemiringan dan "
            "dimensi kuda-kuda wajib dihitung insinyur."
        ),
        fungsi=[
            "Menopang penutup atap dan memikul beban angin.",
            "Menghubungkan dinding/kolom di bagian atas struktur.",
        ],
        rumus=[
            Formula(
                name="Panjang miring",
                ekspresi="L_miring = L_horizontal / cos(alpha)",
                satuan="m",
                keterangan="alpha = sudut kemiringan atap, L_horizontal = proyeksi datar (m).",
            ),
        ],
        asumsi=[
            _ASUMSI_DESAIN,
            "Beban angin mengikuti SNI 1727 — edisi perlu dikonfirmasi.",
        ],
        kesalahan_umum=[
            "Menghitung panjang material dari proyeksi datar, bukan panjang miring.",
            "Mengabaikan beban angin pada kemiringan atap.",
        ],
        satuan=["m", "m²"],
    ),
)


def get_article(slug: str) -> GuideArticle | None:
    """Cari artikel berdasar slug; ``None`` bila tidak ditemukan."""
    for article in GUIDE_ARTICLES:
        if article.slug == slug:
            return article
    return None


def list_articles() -> list[GuideArticle]:
    """Kembalikan daftar artikel dalam urutan tetap."""
    return list(GUIDE_ARTICLES)


__all__ = [
    "GUIDE_ARTICLES",
    "ComponentSlug",
    "Formula",
    "GuideArticle",
    "get_article",
    "list_articles",
]
