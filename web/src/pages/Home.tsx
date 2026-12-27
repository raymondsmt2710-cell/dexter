import { Link } from "react-router-dom";

const MENU: { to: string; title: string; description: string }[] = [
  {
    to: "/panduan",
    title: "Panduan Struktur",
    description:
      "Pelajari pondasi, sloof, kolom, balok, pelat, dan rangka atap — lengkap dengan rumus, asumsi, dan satuan.",
  },
  {
    to: "/proyek",
    title: "Data Proyek",
    description:
      "Isi fungsi bangunan, lokasi, luas, dan jumlah lantai untuk melihat komponen yang perlu diperhatikan.",
  },
  {
    to: "/tanah",
    title: "Tanah & Geologi",
    description:
      "Pilih lokasi di peta skematis, catat data uji tanah dan status bahaya dari sumber resmi, lalu lihat skrining pondasi awal.",
  },
  {
    to: "/material",
    title: "Katalog Material",
    description:
      "Bandingkan tujuh material bangunan pada sembilan atribut, lengkap dengan sumber data dan catatan harga lokal.",
  },
  {
    to: "/gaya",
    title: "Galeri Gaya Arsitektur",
    description:
      "Jelajahi gaya tropis, modern, dan Nusantara beserta sejarah, ciri khas, material, dan tanggapan terhadap iklim.",
  },
  {
    to: "/rekomendasi",
    title: "Rekomendasi Awal",
    description:
      "Susun 2-3 opsi struktur, material, gaya, dan estimasi biaya lengkap dengan kelebihan, risiko, data hilang, dan tingkat keyakinan.",
  },
  {
    to: "/estimasi",
    title: "Estimasi",
    description:
      "Dapatkan perkiraan awal volume material beserta rumus dan asumsinya.",
  },
  {
    to: "/kalkulator",
    title: "Kalkulator Material",
    description:
      "Hitung volume beton, berat besi, jumlah bata, serta semen dan pasir dari dimensi Anda, lengkap dengan rumus dan asumsi.",
  },
  {
    to: "/rab",
    title: "RAB per Daerah",
    description:
      "Susun rencana anggaran biaya awal dari estimasi material dan harga satuan berjejak wilayah, sumber, serta tanggal.",
  },
  {
    to: "/laporan",
    title: "Laporan PDF & Excel",
    description:
      "Unduh laporan proyek berisi data, estimasi material, RAB perkiraan awal, dan disclaimer untuk diperiksa insinyur.",
  },
  {
    to: "/standar",
    title: "Standar",
    description:
      "Daftar referensi SNI yang dipakai, beserta status verifikasinya.",
  },
  {
    to: "/konsultasi",
    title: "Konsultasi",
    description:
      "Kapan perlu insinyur sipil, dan hal apa saja yang wajib diperiksa.",
  },
];

export default function Home() {
  return (
    <div className="dexter-page">
      <section className="dexter-hero">
        <p className="eyebrow">Dexter</p>
        <h2>Belajar dan rencanakan struktur bangunan dengan benar</h2>
        <p className="lede">
          Dexter membantu pemilik rumah, mahasiswa, kontraktor, mandor, dan
          konsultan kecil memahami komponen struktur, memperkirakan material,
          lalu menyiapkan laporan awal untuk diperiksa insinyur.
        </p>
        <p className="dexter-disclaimer">
          <strong>Perkiraan awal.</strong> Semua angka di Dexter adalah
          perkiraan awal dan tidak menggantikan perhitungan serta pengesahan
          insinyur sipil bersertifikat.
        </p>
        <Link to="/proyek" className="dexter-button">
          Mulai proyek
        </Link>
      </section>

      <section className="dexter-menu" aria-label="Menu Dexter">
        {MENU.map((item) => (
          <Link key={item.to} to={item.to} className="dexter-card">
            <h3>{item.title}</h3>
            <p>{item.description}</p>
          </Link>
        ))}
      </section>
    </div>
  );
}
