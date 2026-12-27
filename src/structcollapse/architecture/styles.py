"""Konten galeri gaya arsitektur Dexter.

Semua uraian bersifat edukatif umum dan bukan panduan desain. Detail sejarah,
istilah daerah, dan penerapan struktur wajib diverifikasi ke literatur
arsitektur atau ahli. Ilustrasi SVG adalah karya orisinal Dexter berlisensi
CC0-1.0 dan hanya bersifat skematis.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

KategoriGaya = Literal["tropis", "modern", "nusantara"]

_LISENSI = "CC0-1.0 (karya orisinal Dexter)"
_SUMBER = (
    "Ringkasan edukatif Dexter; detail sejarah, istilah budaya, dan penerapan "
    "struktur perlu diverifikasi ke literatur arsitektur atau ahli."
)


@dataclass(frozen=True)
class ArchitectureStyle:
    """Satu gaya arsitektur pada galeri Dexter.

    Attributes:
        slug: Kode unik gaya untuk URL dan nama file SVG.
        nama: Nama tampilan gaya.
        kategori: ``tropis``, ``modern``, atau ``nusantara``.
        ringkasan: Ringkasan singkat gaya.
        sejarah: Latar belakang sejarah secara umum (tanpa tanggal yang belum
            diverifikasi).
        ciri_khas: Ciri visual/arsitektural utama.
        material_umum: Material yang lazim dipakai.
        respons_iklim: Tanggapan gaya terhadap iklim setempat.
        elemen_dekoratif: Elemen hias/non-struktural yang khas.
        elemen_struktural: Elemen pemikul beban yang khas.
        lisensi_gambar: Lisensi ilustrasi (CC0-1.0 karya orisinal Dexter).
        sumber_catatan: Catatan sumber dan batas keandalan uraian.
    """

    slug: str
    nama: str
    kategori: KategoriGaya
    ringkasan: str
    sejarah: str
    ciri_khas: tuple[str, ...]
    material_umum: tuple[str, ...]
    respons_iklim: str
    elemen_dekoratif: tuple[str, ...]
    elemen_struktural: tuple[str, ...]
    lisensi_gambar: str = _LISENSI
    sumber_catatan: str = _SUMBER

    @property
    def gambar_url(self) -> str:
        """URL relatif ilustrasi SVG gaya ini."""
        return f"/gaya/{self.slug}.svg"


ARCHITECTURE_STYLES: tuple[ArchitectureStyle, ...] = (
    ArchitectureStyle(
        slug="tropis",
        nama="Tropis",
        kategori="tropis",
        ringkasan=(
            "Arsitektur yang menyesuaikan diri dengan iklim panas-lembap: atap "
            "lebar, bayangan, teras, dan ventilasi silang."
        ),
        sejarah=(
            "Berkembang dari praktik vernakular daerah beriklim panas-lembap dan "
            "kemudian diolah dalam arsitektur modern tropis. Bukan satu gaya "
            "tunggal; detail dan istilah regional perlu diverifikasi."
        ),
        ciri_khas=(
            "Atap lebar dengan overstek untuk hujan dan matahari",
            "Teras atau veranda sebagai ruang peralihan",
            "Bukaan besar dengan peneduh dan ventilasi silang",
            "Bentuk massa yang ringan dan menyatu dengan taman",
        ),
        material_umum=(
            "Kayu",
            "Bambu",
            "Beton dan plester",
            "Bata",
            "Genteng tanah liat atau atap logam",
        ),
        respons_iklim=(
            "Mengandalkan peneduhan, aliran udara silang, drainase atap yang baik, "
            "dan perlindungan dari hujan miring. Kinerja termal harus dihitung "
            "untuk tapak spesifik, bukan diasumsikan dari gaya."
        ),
        elemen_dekoratif=(
            "Kisi-kisi kayu atau bambu sebagai peneduh sekaligus hiasan",
            "Motif anyaman dan tekstur material alami",
            "Warna tanah/netral yang menyatu dengan lanskap",
            "Detail lisplang dan profil ujung atap",
        ),
        elemen_struktural=(
            "Rangka atap kayu atau baja ringan dengan overstek lebar",
            "Kolom, balok, dan teras beratap",
            "Pondasi sesuai hasil penyelidikan tanah (bukan ditentukan gaya)",
            "Rangka dinding dan bukaan besar dengan ambang lintel",
        ),
    ),
    ArchitectureStyle(
        slug="minimalis",
        nama="Minimalis",
        kategori="modern",
        ringkasan=(
            "Gaya modern yang menekankan fungsi, garis bersih, bentuk sederhana, "
            "dan pengurangan ornamen."
        ),
        sejarah=(
            "Berakar pada gerakan arsitektur modern abad ke-20 yang memprioritaskan "
            "fungsi, proporsi, dan kejujuran material. Variasi dan contoh lokal "
            "perlu diverifikasi."
        ),
        ciri_khas=(
            "Bentuk massa kubus dan garis atap sederhana",
            "Palet warna terbatas dan bidang polos",
            "Bukaan besar dengan detail rangka tipis",
            "Sedikit ornamen, fokus pada proporsi dan cahaya",
        ),
        material_umum=(
            "Beton ekspos atau plester halus",
            "Baja ringan dan kusen aluminium",
            "Kaca",
            "Kayu rekayasa",
            "Keramik dan batu alam terbatas",
        ),
        respons_iklim=(
            "Bukaan besar dan atap datar memerlukan peneduh, isolasi, dan drainase "
            "yang dirancang cermat di iklim tropis. Tanpa itu, gaya ini berisiko "
            "panas dan bocor."
        ),
        elemen_dekoratif=(
            "Permainan bidang, bayangan, dan garis arsitektural",
            "Tanpa ornamen ukir; aksen warna terbatas",
            "Pencahayaan tersembunyi dan detail sambungan rapi",
            "Tanaman dan lansekap sebagai aksen",
        ),
        elemen_struktural=(
            "Massa beton/kolom-balok dengan denah efisien",
            "Atap datar atau rendah dengan waterproofing dan drainase",
            "Bukaan besar dengan balok lintel dan kusen",
            "Pondasi dan struktur sesuai perhitungan insinyur",
        ),
    ),
    ArchitectureStyle(
        slug="industrial",
        nama="Industrial",
        kategori="modern",
        ringkasan=(
            "Gaya yang terinspirasi bangunan pabrik dan gudang: struktur dan "
            "material diekspos dengan jujur."
        ),
        sejarah=(
            "Terinspirasi arsitektur industri hasil industrialisasi, kemudian "
            "diadopsi untuk hunian dan ruang kreatif. Detail teknis dan contoh "
            "sejarah perlu diverifikasi."
        ),
        ciri_khas=(
            "Rangka baja dan sambungan terekspos",
            "Bata ekspos, beton ekspos, dan jendela pabrik",
            "Atap sawtooth atau bukaan cahaya industri",
            "Palet warna gelap dan material bertekstur",
        ),
        material_umum=(
            "Baja struktural",
            "Baja ringan",
            "Bata ekspos",
            "Beton ekspos",
            "Kaca dan kusen logam",
        ),
        respons_iklim=(
            "Bukaan dan material ekspos perlu perlindungan dari hujan, panas, dan "
            "korosi. Atap sawtooth di iklim tropis harus dirancang agar tidak "
            "menjadi jebakan panas atau kebocoran."
        ),
        elemen_dekoratif=(
            "Pipa, baut, dan rangka yang dipamerkan secara artistik",
            "Tekstur bata/beton ekspos dan bekas bekisting",
            "Lampu gantung bergaya utilitas",
            "Kontras material logam, kayu daur ulang, dan kaca",
        ),
        elemen_struktural=(
            "Rangka baja dengan sambungan baut/las",
            "Balok dan kolom baja yang terekspos",
            "Atap sawtooth atau rangka atap terbuka",
            "Pondasi dan pengaku sesuai perhitungan insinyur",
        ),
    ),
    ArchitectureStyle(
        slug="klasik",
        nama="Klasik",
        kategori="modern",
        ringkasan=(
            "Gaya yang merujuk tradisi klasik Eropa: simetri, kolom, proporsi, "
            "dan ornamen yang terkendali."
        ),
        sejarah=(
            "Merujuk tradisi arsitektur klasik Eropa yang menekankan simetri dan "
            "ornamen; penerapannya di Indonesia sering beradaptasi dengan iklim "
            "tropis. Detail periode dan gaya perlu diverifikasi."
        ),
        ciri_khas=(
            "Denah dan fasad simetris",
            "Kolom, pilaster, dan pedimen",
            "Profil moulding serta ornamen daun/geometris",
            "Jendela tinggi dan pintu berkusen tegas",
        ),
        material_umum=(
            "Batu alam atau beton berprofil",
            "Plester dan moulding",
            "Kayu untuk pintu, jendela, dan detail",
            "Baja untuk penguat dan kusen",
            "Keramik bermotif",
        ),
        respons_iklim=(
            "Kolom dan teras memberi bayangan, tetapi ornamen dan material berpori "
            "perlu perawatan terhadap kelembapan. Atap dan drainase harus "
            "disesuaikan dengan hujan tropis."
        ),
        elemen_dekoratif=(
            "Moulding, relief, dan ornamen daun",
            "Pedimen dan hiasan ujung atap",
            "Kusen berprofil dan panel pintu berukir",
            "Pola lantai dan lampu bergaya klasik",
        ),
        elemen_struktural=(
            "Kolom dan balok penopang rangka bangunan",
            "Rangka atap dan pedimen",
            "Dinding pemikul atau rangka dengan pengaku",
            "Pondasi sesuai perhitungan, bukan hanya mengikuti tampilan kolom",
        ),
    ),
    ArchitectureStyle(
        slug="kontemporer",
        nama="Kontemporer",
        kategori="modern",
        ringkasan=(
            "Pendekatan arsitektur masa kini yang eksperimental, dinamis, dan "
            "responsif terhadap tapak, teknologi, serta material."
        ),
        sejarah=(
            "Berkembang dari praktik arsitektur pascamodern hingga digital saat ini; "
            "tidak terikat satu gaya baku. Contoh dan klasifikasi perlu "
            "diverifikasi sesuai konteks."
        ),
        ciri_khas=(
            "Bentuk massa dinamis dan asimetris",
            "Kantilever, void, dan hubungan dalam-luar",
            "Kombinasi material kontras",
            "Integrasi cahaya alami dan teknologi bangunan",
        ),
        material_umum=(
            "Beton arsitektural",
            "Baja dan baja ringan",
            "Kaca dan panel komposit",
            "Kayu rekayasa",
            "Material daur ulang terpilih",
        ),
        respons_iklim=(
            "Bentuk dinamis dan kaca luas menuntut analisis matahari, angin, dan "
            "hujan. Peneduh, ventilasi, dan drainase wajib dirancang sejak awal, "
            "bukan ditempel setelah bentuk ditentukan."
        ),
        elemen_dekoratif=(
            "Kontras material dan tekstur",
            "Pencahayaan arsitektural dan permainan bayangan",
            "Taman, void, atau refleksi air sebagai elemen visual",
            "Detail sambungan dan panel yang ekspresif",
        ),
        elemen_struktural=(
            "Kantilever dengan balok/transfer yang dihitung khusus",
            "Rangka baja atau beton dengan bentang besar",
            "Dinding tirai/kaca dengan angkur dan pengaku",
            "Pondasi yang menanggapi beban dinamis dan hasil uji tanah",
        ),
    ),
    ArchitectureStyle(
        slug="batak",
        nama="Batak",
        kategori="nusantara",
        ringkasan=(
            "Rumah adat masyarakat Batak di Sumatera Utara: rumah panggung dengan "
            "atap melengkung khas dan ukiran gorga."
        ),
        sejarah=(
            "Rumah adat Batak memiliki variasi antar sub-suku (Toba, Karo, "
            "Mandailing, Pakpak, Simalungun, dan lainnya). Uraian ini ringkasan "
            "umum; istilah dan variasi daerah perlu diverifikasi."
        ),
        ciri_khas=(
            "Rumah panggung dengan kolong",
            "Atap melengkung dengan ujung terangkat",
            "Tiang dan balok kayu yang terekspos",
            "Ukiran gorga bermotif warna khas",
        ),
        material_umum=(
            "Kayu keras lokal",
            "Bambu dan ijuk/rumbia untuk atap tradisional",
            "Batu/umpak untuk tumpuan",
            "Tali/pengikat alami atau logam modern",
        ),
        respons_iklim=(
            "Rumah panggung mengurangi kelembapan tanah dan memanfaatkan aliran "
            "udara di kolong. Atap tinggi melindungi dari hujan; keawetan kayu "
            "sangat bergantung pengawetan dan perawatan."
        ),
        elemen_dekoratif=(
            "Ukiran gorga pada balok, dinding, dan bukaan",
            "Motif warna merah-hitam-putih tradisional",
            "Hiasan kepala atap dan detail bukaan",
            "Pola anyaman/bambu pada elemen tertentu",
        ),
        elemen_struktural=(
            "Tiang penyangga rumah panggung",
            "Balok lantai dan rangka atap melengkung",
            "Ikatan/pengaku untuk kestabilan atap",
            "Tangga dan lantai panggung",
        ),
    ),
    ArchitectureStyle(
        slug="melayu",
        nama="Melayu",
        kategori="nusantara",
        ringkasan=(
            "Rumah panggung Melayu dengan atap bertingkat, teras, dan ventilasi, "
            "berkembang di Sumatera dan Semenanjung Melayu."
        ),
        sejarah=(
            "Rumah Melayu memiliki variasi regional yang luas menurut lokasi, "
            "adat, dan pengaruh setempat. Ringkasan ini umum; istilah dan contoh "
            "daerah perlu diverifikasi."
        ),
        ciri_khas=(
            "Rumah panggung dengan kolong",
            "Atap bertingkat/limas dengan lisplang",
            "Teras dan anjung sebagai ruang peralihan",
            "Bukaan dan jendela berukir",
        ),
        material_umum=(
            "Kayu lokal",
            "Bambu dan daun rumbia/ijuk untuk atap tradisional",
            "Genteng atau atap logam untuk renovasi",
            "Batu/umpak dan pengikat",
        ),
        respons_iklim=(
            "Kolong dan ventilasi membantu aliran udara serta mengurangi lembap. "
            "Atap bertingkat dan teras memberi perlindungan hujan; kayu perlu "
            "pengawetan dan perawatan berkala."
        ),
        elemen_dekoratif=(
            "Ukiran papan, jendela, dan lisplang",
            "Motif tumbuhan dan geometris",
            "Hiasan kepala atap dan detail teras",
            "Warna kayu serta kontras kayu-anyaman",
        ),
        elemen_struktural=(
            "Tiang rumah panggung",
            "Rangka atap bertingkat/limas",
            "Balok lantai dan tangga",
            "Anjung dan teras sebagai bagian rangka",
        ),
    ),
    ArchitectureStyle(
        slug="minangkabau",
        nama="Minangkabau",
        kategori="nusantara",
        ringkasan=(
            "Rumah Gadang masyarakat Minangkabau dengan atap gonjong menyerupai "
            "tanduk dan denah memanjang."
        ),
        sejarah=(
            "Rumah Gadang adalah rumah adat Minangkabau di Sumatera Barat dengan "
            "variasi menurut daerah dan adat. Uraian ini ringkasan umum; detail "
            "istilah dan makna budaya perlu diverifikasi."
        ),
        ciri_khas=(
            "Atap gonjong runcing dan melengkung",
            "Rumah panggung dengan denah memanjang",
            "Dinding ukir dan bukaan berjajar",
            "Tiang dan balok kayu yang terekspos",
        ),
        material_umum=(
            "Kayu lokal",
            "Bambu",
            "Rumbia/ijuk atau atap logam untuk renovasi",
            "Batu/umpak dan pengikat",
        ),
        respons_iklim=(
            "Atap gonjong yang tinggi dan curam mempercepat aliran hujan, sedangkan "
            "kolong membantu ventilasi dan mengurangi kelembapan. Keawetan kayu "
            "dan sambungan atap tetap memerlukan perawatan."
        ),
        elemen_dekoratif=(
            "Ukiran motif alam pada dinding dan balok",
            "Hiasan gonjong dan ujung atap",
            "Panel ukir pada pintu dan jendela",
            "Warna dan motif kain pada elemen interior",
        ),
        elemen_struktural=(
            "Tiang dan rangka rumah panggung",
            "Rangka atap gonjong",
            "Balok lantai dan tangga",
            "Dinding pengisi pada rangka, bukan pemikul utama",
        ),
    ),
    ArchitectureStyle(
        slug="joglo",
        nama="Joglo",
        kategori="nusantara",
        ringkasan=(
            "Rumah tradisional Jawa dengan atap tajug bertingkat, tiang utama "
            "soko guru, dan pendopo terbuka."
        ),
        sejarah=(
            "Joglo berkembang dalam arsitektur tradisional Jawa dengan variasi "
            "menurut daerah dan kedudukan sosial pemiliknya. Ringkasan ini umum; "
            "istilah dan variasi perlu diverifikasi."
        ),
        ciri_khas=(
            "Atap tajug bertingkat dengan puncak",
            "Empat tiang utama (soko guru)",
            "Pendopo dan ruang terbuka beratap",
            "Ukiran kayu pada gebyok, pintu, dan balok",
        ),
        material_umum=(
            "Kayu keras/jati atau kayu lokal",
            "Genteng tanah liat",
            "Batu/umpak dan bata",
            "Bambu untuk elemen ringan",
        ),
        respons_iklim=(
            "Atap bertingkat dan ruang pendopo terbuka mendukung aliran udara dan "
            "perlindungan hujan, tetapi sambungan kayu-atap perlu perawatan. "
            "Kolong/umpak membantu kayu tidak langsung menyentuh tanah lembap."
        ),
        elemen_dekoratif=(
            "Ukiran gebyok dan pintu",
            "Hiasan pada tumpang sari dan balok",
            "Penataan warna serta profil umpak",
            "Kisi-kisi dan detail listplank atap",
        ),
        elemen_struktural=(
            "Soko guru (empat tiang utama)",
            "Rangka atap tajug bertingkat dan tumpang sari",
            "Balok blandar, pengeret, dan usuk",
            "Umpak serta lantai panggung",
        ),
    ),
)

_BY_SLUG: dict[str, ArchitectureStyle] = {s.slug: s for s in ARCHITECTURE_STYLES}


def list_styles() -> list[ArchitectureStyle]:
    """Kembalikan salinan daftar seluruh gaya arsitektur."""
    return list(ARCHITECTURE_STYLES)


def get_style(slug: str) -> ArchitectureStyle | None:
    """Ambil satu gaya berdasarkan slug, atau ``None`` bila tidak ada."""
    return _BY_SLUG.get(slug)


__all__ = [
    "ARCHITECTURE_STYLES",
    "ArchitectureStyle",
    "KategoriGaya",
    "get_style",
    "list_styles",
]
