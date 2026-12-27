import { Link } from "react-router-dom";

export default function Consult() {
  return (
    <div className="dexter-page">
      <p className="eyebrow">Konsultasi</p>
      <h2>Kapan perlu insinyur sipil?</h2>
      <p className="lede">
        Dexter adalah alat bantu perencanaan awal, bukan pengganti insinyur.
        Sebelum membangun, minta perhitungan dan pengesahan insinyur sipil
        berwenang.
      </p>

      <section>
        <h3>Anda perlu insinyur sipil bila</h3>
        <ul>
          <li>Bangunan lebih dari satu lantai atau bentangnya besar.</li>
          <li>Lokasi berada di daerah dengan risiko gempa signifikan.</li>
          <li>Tanahnya lunak atau belum diketahui daya dukungnya.</li>
          <li>Bangunan akan menerima beban berat atau khusus.</li>
          <li>Ada keraguan tentang dimensi, tulangan, atau detail sambungan.</li>
        </ul>
      </section>

      <section>
        <h3>Yang wajib diperiksa dan disahkan insinyur</h3>
        <ul>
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

      <p>
        <Link to="/standar">Lihat daftar standar</Link>
      </p>
    </div>
  );
}
