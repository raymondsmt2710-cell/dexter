"""Katalog perbandingan material bangunan Dexter.

Setiap atribut wajib menyebut sumbernya. Nilai kualitatif (tinggi/sedang/
rendah) adalah ringkasan edukatif untuk perbandingan awal, bukan angka desain.
Tidak ada harga lokal yang diklaim: ``harga_lokal`` selalu menyatakan bahwa
survei harga di wilayah proyek belum dilakukan.
"""

from __future__ import annotations

from dataclasses import dataclass

ATRIBUT_WAJIB: tuple[str, ...] = (
    "kekuatan",
    "berat",
    "ketahanan_kelembapan",
    "ketahanan_korosi",
    "ketahanan_rayap",
    "ketahanan_kebakaran",
    "perawatan",
    "harga_lokal",
    "dampak_lingkungan",
)

_ATRIBUT_LABEL: dict[str, str] = {
    "kekuatan": "Kekuatan",
    "berat": "Berat",
    "ketahanan_kelembapan": "Ketahanan kelembapan",
    "ketahanan_korosi": "Ketahanan korosi",
    "ketahanan_rayap": "Ketahanan rayap",
    "ketahanan_kebakaran": "Ketahanan kebakaran",
    "perawatan": "Perawatan",
    "harga_lokal": "Harga lokal",
    "dampak_lingkungan": "Dampak lingkungan",
}

_URL_BSN = "https://www.bsn.go.id/"
_URL_PUPR = "https://pu.go.id/"
_URL_WORLDSTEEL = "https://worldsteel.org/"
_URL_FAO = "https://www.fao.org/"
_URL_INBAR = "https://www.inbar.int/"
_URL_IEA = "https://www.iea.org/"
_URL_UNEP = "https://www.unep.org/"

_SNI_2847 = (
    "SNI 2847 - Persyaratan beton struktural untuk bangunan gedung (edisi perlu dikonfirmasi; BSN)."
)
_SNI_1729 = (
    "SNI 1729 - Spesifikasi untuk bangunan gedung baja struktural (edisi perlu dikonfirmasi; BSN)."
)
_SNI_KAYU = "SNI konstruksi kayu - nomor dan edisi perlu dikonfirmasi sebelum dipakai; BSN."
_SNI_BATA = "SNI bata merah dan mortar - nomor dan edisi perlu dikonfirmasi sebelum dipakai; BSN."
_SNI_AAC = "SNI bata ringan/AAC - nomor dan edisi perlu dikonfirmasi sebelum dipakai; BSN."
_HARGA_SUMBER = "Belum ada survei harga - masukan pengguna atau survei lapangan."


@dataclass(frozen=True)
class AtributMaterial:
    """Satu atribut material yang dapat ditelusuri sumbernya.

    Attributes:
        kunci: Salah satu ``ATRIBUT_WAJIB``.
        label: Label tampilan atribut.
        nilai: Ringkasan nilai/kategori kualitatif.
        keterangan: Penjelasan, asumsi, dan batasan.
        sumber: Nama/rujukan sumber; tidak boleh kosong.
        sumber_url: Tautan sumber resmi bila tersedia.
    """

    kunci: str
    label: str
    nilai: str
    keterangan: str
    sumber: str
    sumber_url: str | None = None


@dataclass(frozen=True)
class MaterialInfo:
    """Informasi satu material beserta sembilan atributnya.

    Attributes:
        slug: Kode unik material.
        nama: Nama tampilan material.
        kategori: Kelompok material.
        deskripsi: Ringkasan penggunaan.
        atribut: Sembilan atribut wajib, masing-masing bersumber.
    """

    slug: str
    nama: str
    kategori: str
    deskripsi: str
    atribut: tuple[AtributMaterial, ...]


def _a(
    kunci: str,
    nilai: str,
    keterangan: str,
    sumber: str,
    sumber_url: str | None = None,
) -> AtributMaterial:
    return AtributMaterial(
        kunci=kunci,
        label=_ATRIBUT_LABEL[kunci],
        nilai=nilai,
        keterangan=keterangan,
        sumber=sumber,
        sumber_url=sumber_url,
    )


def _harga_lokal(catatan: str) -> AtributMaterial:
    return _a(
        "harga_lokal",
        "Belum ada survei harga.",
        "Belum ada survei harga untuk material ini. "
        f"{catatan} Wajib survei harga lokal sesuai wilayah, mutu, volume, dan "
        "tanggal sebelum menyusun RAB.",
        _HARGA_SUMBER,
        None,
    )


_BETON = MaterialInfo(
    slug="beton",
    nama="Beton",
    kategori="Struktural",
    deskripsi=(
        "Campuran semen, agregat, air, dan aditif yang mengeras; dapat dicetak "
        "mengikuti bentuk elemen struktur."
    ),
    atribut=(
        _a(
            "kekuatan",
            "Dapat dirancang tinggi; sangat bergantung mutu campuran dan pelaksanaan.",
            "Kuat tekan beton ditentukan mix design, umur, pemadatan, dan curing. "
            "Angka desain wajib dihitung insinyur; tidak ada angka mutu di sini.",
            _SNI_2847,
            _URL_BSN,
        ),
        _a(
            "berat",
            "Berat (beton normal sekitar 2.400 kg/m³).",
            "Nilai tipikal praktik untuk beton normal; beton ringan/spesial dapat "
            "berbeda. Konfirmasi berat jenis rencana ke perencana.",
            _SNI_2847 + " Nilai tipikal praktik, bukan kutipan tabel.",
            _URL_BSN,
        ),
        _a(
            "ketahanan_kelembapan",
            "Baik bila padat dan kedap; tetap perlu drainase dan pelindung air.",
            "Beton berpori atau retak dapat meloloskan air dan memicu korosi "
            "tulangan. Kedap air dan detail sambungan wajib dirancang.",
            _SNI_2847,
            _URL_BSN,
        ),
        _a(
            "ketahanan_korosi",
            "Tulangan dilindungi bila selimut dan mutu beton memadai.",
            "Korosi baja tulangan dapat terjadi bila beton retak, tipis, atau "
            "terpapar klorida. Tebal selimut mengikuti perhitungan dan standar.",
            _SNI_2847,
            _URL_BSN,
        ),
        _a(
            "ketahanan_rayap",
            "Tidak dimakan rayap.",
            "Beton adalah material anorganik; rayap tidak menjadikannya sumber "
            "makanan. Material lain yang menempel tetap perlu ditinjau.",
            "Pengetahuan material anorganik; SNI 2847 untuk beton struktural "
            "(edisi perlu dikonfirmasi).",
            _URL_BSN,
        ),
        _a(
            "ketahanan_kebakaran",
            "Tidak terbakar; ketahanan api bergantung selimut beton dan suhu.",
            "Beton tidak menyumbang bahan bakar, tetapi kekuatan dapat turun pada "
            "suhu tinggi. Ketahanan api elemen wajib diverifikasi ahli.",
            "Pengetahuan proteksi kebakaran + SNI 2847 (edisi perlu dikonfirmasi).",
            _URL_BSN,
        ),
        _a(
            "perawatan",
            "Rendah sampai sedang bila dicor dan dirawat dengan baik.",
            "Inspeksi retak, rembesan, dan perlindungan tulangan tetap diperlukan. "
            "Perbaikan retak lebih sulit setelah bangunan beroperasi.",
            _SNI_2847,
            _URL_BSN,
        ),
        _harga_lokal(
            "Harga beton dipengaruhi mutu, lokasi batching plant, jarak kirim, "
            "metode pengecoran, dan volume."
        ),
        _a(
            "dampak_lingkungan",
            "Relatif tinggi dari semen dan agregat; dapat ditekan dengan mix efisien.",
            "Produksi semen intensif energi dan karbon; penambangan agregat "
            "berdampak pada lahan. Angka emisi spesifik wajib diverifikasi.",
            "UNEP/pengetahuan material semen - data emisi perlu verifikasi.",
            _URL_UNEP,
        ),
    ),
)

_BAJA = MaterialInfo(
    slug="baja",
    nama="Baja",
    kategori="Struktural",
    deskripsi=("Profil baja struktural untuk rangka, balok, kolom, dan sambungan las atau baut."),
    atribut=(
        _a(
            "kekuatan",
            "Tinggi dan daktail; kekuatan sangat dipengaruhi mutu dan sambungan.",
            "Kekuatan profil, tekuk lokal, dan sambungan harus dihitung. Nilai "
            "desain mengikuti standar baja dan verifikasi perencana.",
            _SNI_1729,
            _URL_BSN,
        ),
        _a(
            "berat",
            "Berat (berat jenis baja sekitar 7.850 kg/m³).",
            "Nilai tipikal baja struktural; pemilihan profil ringan/efficient "
            "dapat menurunkan berat total elemen.",
            _SNI_1729 + " Nilai tipikal praktik, bukan kutipan tabel.",
            _URL_BSN,
        ),
        _a(
            "ketahanan_kelembapan",
            "Rentan korosi bila lembap tanpa proteksi memadai.",
            "Air, uap, dan garam mempercepat korosi. Detail drainase dan "
            "pelapisan wajib sesuai lingkungan paparan.",
            _SNI_1729 + " Ditambah pengetahuan proteksi korosi; verifikasi ahli.",
            _URL_BSN,
        ),
        _a(
            "ketahanan_korosi",
            "Perlu proteksi (cat, galvanis, atau sistem setara).",
            "Ketahanan korosi bukan sifat bawaan semua baja; pilihan pelapisan "
            "bergantung lingkungan dan umur layan yang direncanakan.",
            _SNI_1729 + " Ditambah pengetahuan proteksi korosi; verifikasi ahli.",
            _URL_BSN,
        ),
        _a(
            "ketahanan_rayap",
            "Tidak dimakan rayap.",
            "Rayap tidak memakan baja; risiko utama adalah korosi dan kebakaran.",
            "Pengetahuan material logam; SNI 1729 untuk baja struktural "
            "(edisi perlu dikonfirmasi).",
            _URL_BSN,
        ),
        _a(
            "ketahanan_kebakaran",
            "Tidak terbakar, tetapi cepat kehilangan kekuatan pada suhu tinggi.",
            "Proteksi kebakaran (intumescent, semprotan, atau selubung) dan "
            "perhitungan ketahanan api wajib ditentukan ahli.",
            "Pengetahuan proteksi kebakaran + SNI 1729 (edisi perlu dikonfirmasi).",
            _URL_BSN,
        ),
        _a(
            "perawatan",
            "Sedang sampai tinggi; inspeksi sambungan dan pelapisan berkala.",
            "Cat perlu diperbarui, baut/las diperiksa, dan korosi lokal segera "
            "ditangani. Biaya perawatan sepanjang umur layan perlu dihitung.",
            _SNI_1729 + " Ditambah pengetahuan pemeliharaan; verifikasi ahli.",
            _URL_BSN,
        ),
        _harga_lokal(
            "Harga baja dipengaruhi ukuran profil, mutu, fluktuasi pasar, dan jarak pengiriman."
        ),
        _a(
            "dampak_lingkungan",
            "Dapat didaur ulang tinggi, tetapi produksi intensif energi dan karbon.",
            "Nilai daur ulang bergantung skema pengumpulan dan proses produksi. "
            "Data emisi siklus hidup perlu diverifikasi untuk klaim hijau.",
            "World Steel Association / pengetahuan umum industri baja - data perlu verifikasi.",
            _URL_WORLDSTEEL,
        ),
    ),
)

_BAJA_RINGAN = MaterialInfo(
    slug="baja_ringan",
    nama="Baja Ringan",
    kategori="Rangka ringan",
    deskripsi=(
        "Profil baja canai dingin berpenampang tipis untuk rangka atap, partisi, "
        "dan sistem ringan lain."
    ),
    atribut=(
        _a(
            "kekuatan",
            "Sedang; cocok untuk sistem ringan dengan desain dan sambungan khusus.",
            "Penampang tipis rentan tekuk lokal dan sambungan sekrup perlu "
            "diperiksa. Bukan pengganti profil baja berat tanpa perhitungan.",
            "SNI 1729 untuk prinsip baja (edisi perlu dikonfirmasi); standar "
            "baja ringan khusus perlu dikonfirmasi ke BSN.",
            _URL_BSN,
        ),
        _a(
            "berat",
            "Sangat ringan; rasio kekuatan terhadap berat baik.",
            "Profil tipis mengurangi beban mati rangka atap dibanding profil "
            "berat, tetapi kekakuan dan stabilitas tetap harus dihitung.",
            "SNI 1729 untuk prinsip baja (edisi perlu dikonfirmasi); pengetahuan "
            "profil canai dingin.",
            _URL_BSN,
        ),
        _a(
            "ketahanan_kelembapan",
            "Rentan korosi bila lapisan pelindung tipis atau tergores.",
            "Lapisan galvanis dapat melindungi terbatas; lingkungan lembap, "
            "garam, atau kontak air perlu detail dan pelapisan tambahan.",
            "SNI 1729 untuk prinsip baja (edisi perlu dikonfirmasi) + pengetahuan "
            "proteksi korosi; verifikasi ahli.",
            _URL_BSN,
        ),
        _a(
            "ketahanan_korosi",
            "Bergantung mutu pelapisan; perlu inspeksi titik sambungan.",
            "Sekrup, potongan, dan sambungan adalah titik rawan korosi. Pilih "
            "sistem pelapisan sesuai lingkungan paparan.",
            "SNI 1729 untuk prinsip baja (edisi perlu dikonfirmasi) + pengetahuan "
            "proteksi korosi; verifikasi ahli.",
            _URL_BSN,
        ),
        _a(
            "ketahanan_rayap",
            "Tidak dimakan rayap.",
            "Rayap tidak memakan logam; risiko utama tetap korosi dan sambungan.",
            "Pengetahuan material logam; SNI 1729 untuk prinsip baja (edisi perlu dikonfirmasi).",
            _URL_BSN,
        ),
        _a(
            "ketahanan_kebakaran",
            "Tidak terbakar, tetapi profil tipis cepat panas dan melemah.",
            "Ketahanan api sistem rangka perlu dinilai utuh, termasuk penutup "
            "dan sambungan; jangan mengandalkan profil tipis tanpa proteksi.",
            "Pengetahuan proteksi kebakaran + SNI 1729 (edisi perlu dikonfirmasi).",
            _URL_BSN,
        ),
        _a(
            "perawatan",
            "Rendah sampai sedang; periksa sekrup, korosi, dan lapisan pelindung.",
            "Pemeriksaan berkala penting setelah kebocoran atap atau perubahan "
            "lingkungan. Perbaikan sambungan harus mengikuti desain.",
            "SNI 1729 untuk prinsip baja (edisi perlu dikonfirmasi) + pengetahuan "
            "pemeliharaan; verifikasi ahli.",
            _URL_BSN,
        ),
        _harga_lokal(
            "Harga baja ringan dipengaruhi tebal profil, mutu lapisan, bentuk "
            "rangka, dan wilayah pemasangan."
        ),
        _a(
            "dampak_lingkungan",
            "Ringan mengurangi beban struktur; produksi baja tetap intensif energi.",
            "Nilai daur ulang dan umur pakai perlu dihitung siklus hidup. Data "
            "emisi produk spesifik wajib diverifikasi.",
            "World Steel Association / pengetahuan umum industri baja - data perlu verifikasi.",
            _URL_WORLDSTEEL,
        ),
    ),
)

_KAYU = MaterialInfo(
    slug="kayu",
    nama="Kayu",
    kategori="Alami",
    deskripsi=(
        "Material alami dari pohon untuk struktur, rangka atap, kusen, dan elemen arsitektur."
    ),
    atribut=(
        _a(
            "kekuatan",
            "Kuat searah serat; sangat bergantung jenis, kelas mutu, dan kadar air.",
            "Kekuatan tarik/tekan berbeda arah serat dan dipengaruhi cacat kayu. "
            "Kelas mutu dan sambungan wajib dihitung perencana.",
            _SNI_KAYU,
            _URL_BSN,
        ),
        _a(
            "berat",
            "Ringan; berat jenis bervariasi menurut jenis dan kadar air.",
            "Kayu lebih ringan dari beton/baja untuk volume setara, tetapi "
            "kepadatan tiap jenis berbeda. Nilai rencana perlu verifikasi.",
            _SNI_KAYU,
            _URL_BSN,
        ),
        _a(
            "ketahanan_kelembapan",
            "Dimensi berubah dan rentan jamur bila lembap terus-menerus.",
            "Kadar air tinggi menurunkan kekuatan dan memicu pelapukan. Perlu "
            "pengeringan, ventilasi, dan perlindungan air.",
            _SNI_KAYU + " Ditambah pengetahuan sifat higroskopis kayu.",
            _URL_BSN,
        ),
        _a(
            "ketahanan_korosi",
            "Tidak mengalami korosi logam, tetapi dapat lapuk dan berjamur.",
            "Risiko utama adalah pelapukan biologis/kelembapan, bukan korosi. "
            "Sambungan logam tetap perlu proteksi korosi.",
            _SNI_KAYU + " Ditambah pengetahuan material kayu.",
            _URL_BSN,
        ),
        _a(
            "ketahanan_rayap",
            "Rentan rayap dan serangga; perlu pengawetan atau jenis tahan.",
            "Ketahanan berbeda antar jenis kayu dan bagian kayu (gubal/teras). "
            "Pengawetan dan detail konstruksi kering penting.",
            _SNI_KAYU + " Ditambah pengetahuan hama kayu; verifikasi ahli.",
            _URL_BSN,
        ),
        _a(
            "ketahanan_kebakaran",
            "Dapat terbakar; laju pembakaran dipengaruhi dimensi dan pengawet.",
            "Kayu padat memiliki perilaku char yang dapat dihitung, tetapi "
            "proteksi kebakaran dan detail sambungan tetap wajib dirancang.",
            "Pengetahuan proteksi kebakaran + " + _SNI_KAYU,
            _URL_BSN,
        ),
        _a(
            "perawatan",
            "Sedang; pelapis, pengawet, dan pemeriksaan kadar air berkala.",
            "Perawatan dipengaruhi paparan hujan/matahari. Sambungan dan ujung "
            "kayu yang menyentuh tanah/air perlu perhatian khusus.",
            _SNI_KAYU + " Ditambah pengetahuan pemeliharaan kayu.",
            _URL_BSN,
        ),
        _harga_lokal(
            "Harga kayu sangat bervariasi menurut jenis, kelas mutu, kelegalan "
            "sumber, dan jarak kirim."
        ),
        _a(
            "dampak_lingkungan",
            "Dapat diperbarui dan menyimpan karbon bila sumber lestari.",
            "Dampak bergantung kelestarian hutan, legalitas kayu, dan rantai "
            "pasok. Kayu non-lestari dapat memicu deforestasi.",
            "FAO / pengetahuan kehutanan lestari - status sertifikasi perlu verifikasi.",
            _URL_FAO,
        ),
    ),
)

_BAMBU = MaterialInfo(
    slug="bambu",
    nama="Bambu",
    kategori="Alami",
    deskripsi=(
        "Batang bambu sebagai material alami cepat tumbuh untuk struktur ringan, "
        "dinding, dan elemen arsitektur Nusantara."
    ),
    atribut=(
        _a(
            "kekuatan",
            "Kuat tarik searah serat tinggi; variasi batang dan sambungan besar.",
            "Kekuatan bergantung jenis, umur panen, kelembapan, dan detail "
            "sambungan. Nilai desain memerlukan pengujian dan validasi ahli.",
            "INBAR - pengetahuan rekayasa bambu; standar desain perlu dikonfirmasi.",
            _URL_INBAR,
        ),
        _a(
            "berat",
            "Sangat ringan; rasio kekuatan terhadap berat baik.",
            "Berat per batang rendah memudahkan transportasi dan pemasangan, "
            "tetapi dinding pengisi tetap menambah beban.",
            "INBAR - pengetahuan rekayasa bambu; nilai spesifik perlu verifikasi.",
            _URL_INBAR,
        ),
        _a(
            "ketahanan_kelembapan",
            "Perlu pengawetan dan perlindungan dari kelembapan tanah/atap bocor.",
            "Bambu menyerap air dan dapat retak/berjamur. Detail atap, drainase, "
            "dan lapisan pelindung sangat menentukan umur pakai.",
            "INBAR - pengetahuan pengawetan bambu; verifikasi metode dan bahan.",
            _URL_INBAR,
        ),
        _a(
            "ketahanan_korosi",
            "Tidak korosi logam, tetapi dapat lapuk dan berjamur.",
            "Risiko utama adalah pelapukan biologis; sambungan logam pada bambu "
            "tetap harus dilindungi dari korosi.",
            "INBAR - pengetahuan material bambu; verifikasi detail sambungan.",
            _URL_INBAR,
        ),
        _a(
            "ketahanan_rayap",
            "Rentan rayap dan penggerek; perlu pengawetan dan perawatan.",
            "Ketahanan alami bervariasi menurut jenis dan kadar air. Pengawetan "
            "yang tepat dan konstruksi kering mengurangi risiko.",
            "INBAR - pengetahuan hama bambu; verifikasi bahan pengawet.",
            _URL_INBAR,
        ),
        _a(
            "ketahanan_kebakaran",
            "Mudah terbakar; perlu perlindungan dan detail kebakaran.",
            "Bambu kering menyala cepat. Proteksi kebakaran dan jarak aman perlu "
            "dinilai ahli, terutama pada bangunan hunian.",
            "Pengetahuan proteksi kebakaran + INBAR; verifikasi standar yang berlaku.",
            _URL_INBAR,
        ),
        _a(
            "perawatan",
            "Cukup tinggi; periksa retak, jamur, sambungan, dan lapisan pelindung.",
            "Paparan hujan dan tanah mempercepat kerusakan. Perawatan berkala dan "
            "penggantian elemen perlu direncanakan.",
            "INBAR - pengetahuan pemeliharaan bambu; verifikasi praktik lokal.",
            _URL_INBAR,
        ),
        _harga_lokal(
            "Harga bambu dipengaruhi jenis, diameter, panjang, pengawetan, dan ketersediaan lokal."
        ),
        _a(
            "dampak_lingkungan",
            "Cepat tumbuh dan dapat diperbarui; perlu pengelolaan lestari.",
            "Dampak bergantung pengelolaan rumpun dan bahan pengawet. Pilih "
            "pengawetan rendah racun dan sumber yang lestari.",
            "INBAR - pengetahuan bambu lestari; klaim spesifik perlu verifikasi.",
            _URL_INBAR,
        ),
    ),
)

_BATA = MaterialInfo(
    slug="bata",
    nama="Bata Merah / Bata Tanah Liat",
    kategori="Dinding",
    deskripsi=("Bata tanah liat bakar untuk dinding pasangan bermortar pada bangunan."),
    atribut=(
        _a(
            "kekuatan",
            "Sedang; tergantung mutu bata, mortar, dan pelaksanaan pasangan.",
            "Dinding bata bukan komponen struktur utama kecuali dihitung khusus. "
            "Kuat tekan bata dan mortar perlu diuji/diverifikasi.",
            _SNI_BATA,
            _URL_BSN,
        ),
        _a(
            "berat",
            "Berat; dinding bata membebani struktur dan fondasi.",
            "Berat dinding dapat signifikan terhadap beban gempa. Nilai berat "
            "satuan perlu dikonfirmasi dari produk dan desain.",
            _SNI_BATA + " Nilai berat satuan perlu verifikasi produk.",
            _URL_BSN,
        ),
        _a(
            "ketahanan_kelembapan",
            "Tahan air relatif baik bila padat; tetap dapat menyerap air.",
            "Rembesan terjadi lewat pori, retak, dan sambungan. Plester kedap, "
            "drainase, dan detail atap tetap diperlukan.",
            _SNI_BATA + " Ditambah pengetahuan material tanah liat bakar.",
            _URL_BSN,
        ),
        _a(
            "ketahanan_korosi",
            "Tidak korosi logam; tulangan dalam dinding tetap perlu perlindungan.",
            "Bata sendiri tidak mengalami korosi, tetapi angkur/tulangan di dalam "
            "atau terpapar lembap dapat berkarat.",
            _SNI_BATA + " Ditambah pengetahuan material bangunan.",
            _URL_BSN,
        ),
        _a(
            "ketahanan_rayap",
            "Tidak dimakan rayap.",
            "Bata tanah liat bakar tidak menjadi makanan rayap; komponen kayu "
            "yang menempel tetap perlu ditinjau.",
            "Pengetahuan material anorganik; " + _SNI_BATA,
            _URL_BSN,
        ),
        _a(
            "ketahanan_kebakaran",
            "Tidak terbakar; ketahanan api bergantung tebal dan plester.",
            "Pasangan bata umumnya tahan api, tetapi ketahanan elemen utuh perlu "
            "diverifikasi terhadap persyaratan bangunan.",
            "Pengetahuan proteksi kebakaran + " + _SNI_BATA,
            _URL_BSN,
        ),
        _a(
            "perawatan",
            "Rendah sampai sedang; cek retak, rembesan, dan plester.",
            "Retak rambut dan rembesan perlu segera ditangani agar tidak merusak "
            "finishing dan tulangan. Plester ulang kadang diperlukan.",
            _SNI_BATA + " Ditambah pengetahuan pemeliharaan dinding.",
            _URL_BSN,
        ),
        _harga_lokal(
            "Harga bata dipengaruhi lokasi pembakaran, mutu, ukuran, dan ongkos angkut ke lokasi."
        ),
        _a(
            "dampak_lingkungan",
            "Produksi membutuhkan energi pembakaran dan bahan tanah liat.",
            "Dampak dipengaruhi jenis bahan bakar, efisiensi tungku, dan asal "
            "tanah liat. Data emisi produk perlu diverifikasi.",
            "UNEP/pengetahuan material tanah liat - data emisi perlu verifikasi.",
            _URL_UNEP,
        ),
    ),
)

_BATA_RINGAN = MaterialInfo(
    slug="bata_ringan",
    nama="Bata Ringan (AAC)",
    kategori="Dinding",
    deskripsi=(
        "Blok beton aerasi (autoclaved aerated concrete/AAC) atau bata ringan "
        "sejenis untuk dinding dengan beban lebih ringan."
    ),
    atribut=(
        _a(
            "kekuatan",
            "Rendah sampai sedang; umumnya untuk dinding non-struktural.",
            "Kelas kuat tekan bervariasi antar produk. Penggunaan sebagai dinding "
            "pemikul beban memerlukan perhitungan dan persetujuan ahli.",
            _SNI_AAC,
            _URL_BSN,
        ),
        _a(
            "berat",
            "Ringan; lebih ringan daripada dinding bata tanah liat.",
            "Massa jenis bergantung produk. Pengurangan beban dinding dapat "
            "menguntungkan struktur, tetapi angka produk wajib diverifikasi.",
            _SNI_AAC + " Nilai massa jenis perlu verifikasi produk.",
            _URL_BSN,
        ),
        _a(
            "ketahanan_kelembapan",
            "Dapat menyerap air bila tanpa plester/kedap yang memadai.",
            "Blok berpori mudah menyerap air. Plester, cat/waterproofing, dan "
            "drainase yang baik wajib untuk mencegah rembesan.",
            _SNI_AAC + " Ditambah pengetahuan material AAC; verifikasi sistem.",
            _URL_BSN,
        ),
        _a(
            "ketahanan_korosi",
            "Tidak korosi logam; aksesori/sambungan tetap perlu sesuai sistem.",
            "AAC bersifat alkalis dan dapat memengaruhi sebagian aksesori atau "
            "angkur bila tidak sesuai. Ikuti rekomendasi pabrikan dan ahli.",
            _SNI_AAC + " Ditambah pengetahuan material AAC; verifikasi sistem.",
            _URL_BSN,
        ),
        _a(
            "ketahanan_rayap",
            "Tidak dimakan rayap.",
            "Blok mineral tidak menjadi makanan rayap; elemen kayu/aksesori "
            "lain tetap perlu ditinjau.",
            "Pengetahuan material anorganik; " + _SNI_AAC,
            _URL_BSN,
        ),
        _a(
            "ketahanan_kebakaran",
            "Tidak terbakar; kombinasi blok dan plester memberi ketahanan tertentu.",
            "Ketahanan api bergantung tebal blok, plester, dan sistem utuh. "
            "Nilai kelas ketahanan api produk perlu diverifikasi.",
            "Pengetahuan proteksi kebakaran + " + _SNI_AAC,
            _URL_BSN,
        ),
        _a(
            "perawatan",
            "Rendah sampai sedang; cek retak rambut dan rembesan.",
            "Retak rambut dapat muncul pada sambungan/plester. Perbaikan dan "
            "pengecatan ulang perlu mengikuti sistem produk.",
            _SNI_AAC + " Ditambah pengetahuan pemeliharaan dinding AAC.",
            _URL_BSN,
        ),
        _harga_lokal(
            "Harga bata ringan dipengaruhi merek, ketebalan, kelas mutu, dan biaya pengiriman."
        ),
        _a(
            "dampak_lingkungan",
            "Produksi autoklaf intensif energi; beban struktur lebih ringan.",
            "Dampak siklus hidup dipengaruhi bahan baku, energi proses, dan "
            "transportasi. Klaim ramah lingkungan perlu verifikasi data produk.",
            "UNEP/pengetahuan material AAC - data emisi perlu verifikasi.",
            _URL_UNEP,
        ),
    ),
)

MATERIALS: tuple[MaterialInfo, ...] = (
    _BETON,
    _BAJA,
    _BAJA_RINGAN,
    _KAYU,
    _BAMBU,
    _BATA,
    _BATA_RINGAN,
)

_BY_SLUG: dict[str, MaterialInfo] = {m.slug: m for m in MATERIALS}


def list_materials() -> list[MaterialInfo]:
    """Kembalikan salinan daftar seluruh material."""
    return list(MATERIALS)


def get_material(slug: str) -> MaterialInfo | None:
    """Ambil satu material berdasarkan slug, atau ``None`` bila tidak ada."""
    return _BY_SLUG.get(slug)


__all__ = [
    "ATRIBUT_WAJIB",
    "MATERIALS",
    "AtributMaterial",
    "MaterialInfo",
    "get_material",
    "list_materials",
]
