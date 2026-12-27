import { Link } from "react-router-dom";

import PageHeader from "../components/PageHeader";

export default function Consult() {
  return (
    <div className="dexter-page">
      <PageHeader
        eyebrow="Konsultasi"
        title="Kapan perlu insinyur sipil?"
        lede="Dexter adalah alat bantu perencanaan awal, bukan pengganti insinyur. Sebelum membangun, minta perhitungan dan pengesahan insinyur sipil berwenang."
      />

      <section className="panel">
        <h2>Anda perlu insinyur sipil bila</h2>
        <ul className="dexter-list-bullet">
          <li>Bangunan lebih dari satu lantai atau bentangnya besar.</li>
          <li>Lokasi berada di daerah dengan risiko gempa signifikan.</li>
          <li>Tanahnya lunak atau belum diketahui daya dukungnya.</li>
          <li>Bangunan akan menerima beban berat atau khusus.</li>
          <li>Ada keraguan tentang dimensi, tulangan, atau detail sambungan.</li>
        </ul>
      </section>

      <section className="panel">
        <h2>Yang wajib diperiksa dan disahkan insinyur</h2>
        <ul className="dexter-list-bullet">
          <li>Dimensi dan tulangan pondasi, kolom, balok, dan pelat.</li>
          <li>Beban yang dipakai (beban mati, hidup, gempa, angin).</li>
          <li>Detail sambungan dan penyaluran beban.</li>
          <li>Stabilitas dan kenyamanan (lendutan) struktur.</li>
        </ul>
      </section>

      <p className="dexter-disclaimer">
        <strong>Catatan.</strong> Dexter tidak menggantikan perhitungan dan
        pengesahan insinyur sipil bersertifikat.
      </p>

      <Link to="/standar" className="dexter-button dexter-button-secondary">
        Lihat daftar standar
      </Link>
    </div>
  );
}
