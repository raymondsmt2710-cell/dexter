import PageHeader from "../components/PageHeader";

export default function About() {
  return (
    <div className="dexter-page">
      <PageHeader eyebrow="Tentang" title="Tentang Dexter" />

      <section className="panel">
        <h2>Batasan</h2>
        <ul className="dexter-list-bullet">
          <li>Semua hasil adalah perkiraan awal, bukan desain final.</li>
          <li>
            Estimasi material memakai koefisien yang bisa diubah, bukan angka
            SNI yang disahkan.
          </li>
          <li>
            Edisi standar SNI yang berlaku belum diverifikasi; statusnya
            ditampilkan apa adanya.
          </li>
          <li>
            Analisis 3D adalah elastis linier; tidak ada nonlinearitas,
            P-Delta, atau diafragma pelat.
          </li>
        </ul>
      </section>

      <section className="panel">
        <h2>Sumber</h2>
        <ul className="dexter-list-bullet">
          <li>
            Referensi standar: SNI 1727, SNI 1726, SNI 2847, SNI 1729, dan
            SNI 8460 (edisi masih perlu dikonfirmasi).
          </li>
          <li>
            Konfirmasi edisi standar ke BSN (bsn.go.id) atau Kementerian PUPR.
          </li>
        </ul>
      </section>

      <section className="panel">
        <h2>Lisensi</h2>
        <p>
          Lihat berkas LICENSES.md dan DEPENDENCY_LICENSES.md di repositori
          untuk rincian lisensi dependensi.
        </p>
      </section>

      <p className="dexter-disclaimer">
        <strong>Perkiraan awal.</strong> Dexter tidak menggantikan perhitungan
        dan pengesahan insinyur sipil bersertifikat.
      </p>
    </div>
  );
}
