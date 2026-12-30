/** Glosarium istilah teknik sipil dan Dexter dengan pencarian sederhana. */

export interface GlossaryEntry {
  id: string;
  istilah: string;
  kategori: string;
  definisi: string;
  rumus?: string;
  satuan?: string;
  terkait?: string[];
}

export const GLOSSARY: GlossaryEntry[] = [
  {
    id: "perkiraan-awal",
    istilah: "Perkiraan awal",
    kategori: "Dexter",
    definisi:
      "Label untuk semua hasil Dexter. Hasil belum terverifikasi insinyur sipil dan tidak boleh menjadi satu-satunya dasar keputusan desain atau keselamatan bangunan.",
  },
  {
    id: "rab",
    istilah: "RAB (Rencana Anggaran Biaya)",
    kategori: "Biaya",
    definisi:
      "Perkiraan biaya yang disusun dari volume material dikali harga satuan. Setiap harga wajib mencantumkan wilayah, sumber, dan tanggal agar dapat ditelusuri.",
    rumus: "Subtotal = volume × harga satuan",
    satuan: "Rp",
  },
  {
    id: "eskalasi",
    istilah: "Eskalasi harga",
    kategori: "Biaya",
    definisi:
      "Asumsi kenaikan harga majemuk dari tanggal harga ke tanggal rencana. Angka laju diisi pengguna, bukan ramalan harga pasar.",
    rumus: "Faktor = (1 + r)^(hari / 365,25)",
    satuan: "tahun dan persen",
    terkait: ["rentang-rab", "rab"],
  },
  {
    id: "rentang-rab",
    istilah: "Rentang RAB",
    kategori: "Biaya",
    definisi:
      "Batas bawah dan atas total RAB berdasarkan asumsi variasi harga satuan yang diisi pengguna (misalnya ±10%). Ini bukan interval kepercayaan statistik dan bukan jaminan biaya.",
    rumus: "Total minimum/maksimum = total × (1 ∓ variasi)",
    satuan: "Rp",
    terkait: ["eskalasi", "rab"],
  },
  {
    id: "sni",
    istilah: "SNI",
    kategori: "Standar",
    definisi:
      "Standar Nasional Indonesia. Dexter hanya menampilkan daftar rujukan; edisi dan pasal yang berlaku wajib dikonfirmasi pada sumber resmi. Cek awal Dexter bukan pernyataan kepatuhan.",
  },
  {
    id: "analisis-elastis-linier",
    istilah: "Analisis elastis linier",
    kategori: "Struktur",
    definisi:
      "Analisis rangka 3D dengan material elastis dan hubungan beban–peralihan linier. Tidak mencakup plastisitas, P-Delta, atau beban terbagi.",
    satuan: "m, kN, kN·m",
  },
  {
    id: "deformasi",
    istilah: "Deformasi",
    kategori: "Struktur",
    definisi:
      "Perubahan bentuk (perpindahan dan rotasi node) akibat beban. Gambar terdeformasi di kanvas diperbesar secara visual agar terlihat, bukan skala sebenarnya.",
    satuan: "m dan rad",
    terkait: ["analisis-elastis-linier"],
  },
  {
    id: "reaksi-tumpuan",
    istilah: "Reaksi tumpuan",
    kategori: "Struktur",
    definisi:
      "Gaya dan momen yang diberikan tumpuan untuk menyeimbangkan beban. Reaksi dasar yang ditampilkan adalah jumlah reaksi seluruh tumpuan.",
    satuan: "kN dan kN·m",
  },
  {
    id: "gaya-dalam",
    istilah: "Gaya dalam",
    kategori: "Struktur",
    definisi:
      "Gaya aksial, geser, momen, dan torsi di dalam elemen. Dexter belum menghitung atau menampilkan diagram gaya dalam elemen; angka yang tidak tersedia tidak dikarang.",
  },
  {
    id: "beban-gravitasi",
    istilah: "Beban gravitasi",
    kategori: "Struktur",
    definisi:
      "Beban vertikal ke bawah pada node lantai. Pada model Dexter, beban ini diisi sebagai gaya per node dan dibagi ke arah vertikal global.",
    satuan: "N",
  },
  {
    id: "beban-lateral",
    istilah: "Beban lateral",
    kategori: "Struktur",
    definisi:
      "Beban horizontal di puncak bangunan yang mewakili dorongan arah X atau Z. Besarnya diisi pengguna dan bukan penetapan beban gempa resmi.",
    satuan: "N",
  },
  {
    id: "sondir",
    istilah: "Sondir / CPT",
    kategori: "Tanah",
    definisi:
      "Uji penetrasi kerucut untuk membaca tahanan ujung (qc) terhadap kedalaman. Satu bacaan qc tidak cukup untuk menentukan jenis dan dimensi pondasi.",
    satuan: "kg/cm² dan m",
  },
  {
    id: "spt",
    istilah: "Boring / SPT",
    kategori: "Tanah",
    definisi:
      "Uji standard penetration test yang mencatat jumlah pukulan (N) pada interval kedalaman. Hasil ini tetap wajib ditafsirkan ahli geoteknik.",
    satuan: "pukulan dan m",
  },
  {
    id: "muka-air-tanah",
    istilah: "Muka air tanah",
    kategori: "Tanah",
    definisi:
      "Kedalaman permukaan air tanah dari muka tanah. Nilai ini memengaruhi tafsir daya dukung dan bahaya likuefaksi, tetapi tidak dihitung otomatis oleh Dexter.",
    satuan: "m",
  },
  {
    id: "likuefaksi",
    istilah: "Likuefaksi",
    kategori: "Tanah",
    definisi:
      "Fenomena hilangnya kekuatan tanah pasir jenuh air saat terguncang gempa. Dexter hanya mencatat status dari sumber resmi; tidak menetapkan tingkat bahaya dari koordinat.",
  },
  {
    id: "skrining-pondasi",
    istilah: "Skrining pondasi",
    kategori: "Tanah",
    definisi:
      "Indikasi awal jenis pondasi berdasarkan data pengguna. Tanpa data uji tanah, Dexter menyatakan data kurang dan tidak menentukan jenis, dimensi, atau tulangan pondasi.",
    terkait: ["sondir", "spt"],
  },
  {
    id: "guardrail",
    istilah: "Guardrail asisten",
    kategori: "Dexter",
    definisi:
      "Pemeriksa draf teks agar tidak mengarang angka, tanggal, nomor pasal, atau kesimpulan pondasi di luar data yang diberikan.",
  },
];

/** Cari glosarium berdasarkan istilah, definisi, atau kategori. */
export function cariGlosarium(
  query: string,
  entries: GlossaryEntry[] = GLOSSARY,
): GlossaryEntry[] {
  const tokens = query
    .toLocaleLowerCase("id-ID")
    .split(/\s+/)
    .map((item) => item.trim())
    .filter(Boolean);
  if (tokens.length === 0) {
    return entries;
  }
  return entries.filter((entry) => {
    const haystack = `${entry.istilah} ${entry.kategori} ${entry.definisi} ${
      entry.rumus ?? ""
    }`.toLocaleLowerCase("id-ID");
    return tokens.every((token) => haystack.includes(token));
  });
}

export function glossaryById(id: string): GlossaryEntry | undefined {
  return GLOSSARY.find((entry) => entry.id === id);
}
