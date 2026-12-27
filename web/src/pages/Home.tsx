import { Link } from "react-router-dom";

import PageHeader from "../components/PageHeader";

const LANGKAH: {
  nomor: string;
  judul: string;
  deskripsi: string;
  tautan: { to: string; label: string }[];
}[] = [
  {
    nomor: "01",
    judul: "Studi Kasus Rumah Saya",
    deskripsi:
      "Catat lokasi dan lahan rumah Anda, lalu lanjut ke denah, analisis, RAB, dan laporan pada tahap berikutnya.",
    tautan: [{ to: "/studi-kasus", label: "Mulai studi kasus" }],
  },
  {
    nomor: "02",
    judul: "Data proyek dan lokasi",
    deskripsi:
      "Isi fungsi bangunan, lokasi, luas, dan jumlah lantai untuk melihat komponen yang perlu diperhatikan.",
    tautan: [{ to: "/proyek", label: "Isi data proyek" }],
  },
  {
    nomor: "03",
    judul: "Tanah dan geologi",
    deskripsi:
      "Pilih perkiraan lokasi, catat data uji tanah dan status bahaya dari sumber resmi, lalu lihat skrining pondasi awal.",
    tautan: [{ to: "/tanah", label: "Skrining lokasi dan tanah" }],
  },
  {
    nomor: "04",
    judul: "Material dan gaya",
    deskripsi:
      "Bandingkan tujuh material bangunan dan jelajahi sembilan gaya arsitektur tropis, modern, dan Nusantara.",
    tautan: [
      { to: "/material", label: "Katalog material" },
      { to: "/gaya", label: "Galeri gaya" },
    ],
  },
  {
    nomor: "05",
    judul: "Rekomendasi awal",
    deskripsi:
      "Susun 2-3 opsi struktur, material, gaya, dan estimasi biaya lengkap dengan kelebihan, risiko, data hilang, dan tingkat keyakinan.",
    tautan: [{ to: "/rekomendasi", label: "Susun rekomendasi" }],
  },
  {
    nomor: "06",
    judul: "Biaya dan laporan",
    deskripsi:
      "Hitung volume material, susun RAB per daerah dengan jejak harga, lalu unduh laporan PDF dan Excel.",
    tautan: [
      { to: "/rab", label: "RAB per daerah" },
      { to: "/laporan", label: "Laporan PDF & Excel" },
    ],
  },
];

const ALAT: { to: string; title: string; description: string }[] = [
  {
    to: "/kalkulator",
    title: "Kalkulator Material",
    description:
      "Hitung volume beton, berat besi, jumlah bata, serta semen dan pasir dari dimensi Anda, lengkap dengan rumus dan asumsi.",
  },
  {
    to: "/estimasi",
    title: "Estimasi",
    description:
      "Dapatkan perkiraan awal volume material beserta rumus dan asumsinya.",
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
];

const BELAJAR: { to: string; title: string; description: string }[] = [
  {
    to: "/panduan",
    title: "Panduan Struktur",
    description:
      "Pondasi, sloof, kolom, balok, pelat, dan rangka atap lengkap dengan rumus, asumsi, dan satuan.",
  },
  {
    to: "/standar",
    title: "Standar",
    description: "Daftar referensi SNI yang dipakai beserta status verifikasinya.",
  },
  {
    to: "/konsultasi",
    title: "Konsultasi",
    description: "Kapan perlu insinyur sipil, dan hal apa saja yang wajib diperiksa.",
  },
  {
    to: "/tentang",
    title: "Tentang",
    description: "Batasan, sumber, dan lisensi Dexter.",
  },
];

export default function Home() {
  return (
    <div className="dexter-page dexter-page-wide home-page">
      <PageHeader
        eyebrow="Dexter"
        title="Belajar dan rencanakan struktur bangunan dengan benar"
        lede="Dexter membantu pemilik rumah, mahasiswa, kontraktor, mandor, dan konsultan kecil memahami komponen struktur, memperkirakan material, lalu menyiapkan laporan awal untuk diperiksa insinyur."
        notes={
          <p className="dexter-disclaimer">
            <strong>Perkiraan awal.</strong> Semua angka di Dexter adalah
            perkiraan awal dan tidak menggantikan perhitungan serta pengesahan
            insinyur sipil bersertifikat.
          </p>
        }
        actions={
          <>
            <Link to="/proyek" className="dexter-button">
              Mulai dari data proyek
            </Link>
            <Link to="/rekomendasi" className="dexter-button dexter-button-secondary">
              Susun rekomendasi awal
            </Link>
          </>
        }
      />

      <section className="home-section" aria-labelledby="judul-alur">
        <div className="section-heading">
          <p className="eyebrow">Alur perencanaan</p>
          <h2 id="judul-alur">Lima langkah dari data ke laporan</h2>
        </div>
        <ol className="home-steps">
          {LANGKAH.map((item) => (
            <li key={item.nomor} className="home-step">
              <span className="home-step-number" aria-hidden="true">
                {item.nomor}
              </span>
              <div className="home-step-body">
                <h3>{item.judul}</h3>
                <p>{item.deskripsi}</p>
                <div className="home-step-links">
                  {item.tautan.map((t) => (
                    <Link key={t.to} to={t.to} className="home-step-link">
                      {t.label} →
                    </Link>
                  ))}
                </div>
              </div>
            </li>
          ))}
        </ol>
      </section>

      <section className="home-section" aria-labelledby="judul-alat">
        <div className="section-heading">
          <p className="eyebrow">Alat hitung</p>
          <h2 id="judul-alat">Hitung volume, biaya, dan laporan</h2>
        </div>
        <div className="home-tools">
          {ALAT.map((item) => (
            <Link key={item.to} to={item.to} className="dexter-card home-tool-card">
              <h3>{item.title}</h3>
              <p>{item.description}</p>
              <span className="card-link-hint" aria-hidden="true">
                Buka →
              </span>
            </Link>
          ))}
        </div>
      </section>

      <section className="home-section" aria-labelledby="judul-belajar">
        <div className="section-heading">
          <p className="eyebrow">Belajar dan referensi</p>
          <h2 id="judul-belajar">Pahami sebelum membangun</h2>
        </div>
        <div className="home-learn">
          {BELAJAR.map((item) => (
            <Link key={item.to} to={item.to} className="dexter-card home-learn-card">
              <h3>{item.title}</h3>
              <p>{item.description}</p>
            </Link>
          ))}
        </div>
      </section>

      <p className="home-reminder">
        <strong>Perkiraan awal - wajib diperiksa insinyur.</strong> Semua hasil
        Dexter adalah perkiraan awal; dimensi, tulangan, dan keputusan desain
        wajib dihitung dan disahkan insinyur sipil berwenang.
      </p>
    </div>
  );
}