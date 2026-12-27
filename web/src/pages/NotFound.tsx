import { Link } from "react-router-dom";

import PageHeader from "../components/PageHeader";

export default function NotFound() {
  return (
    <div className="dexter-page">
      <PageHeader
        eyebrow="404"
        title="Halaman tidak ditemukan"
        lede="Alamat yang Anda buka tidak ada di Dexter. Periksa kembali tautannya atau kembali ke beranda."
        actions={
          <Link to="/" className="dexter-button">
            Kembali ke beranda
          </Link>
        }
      />
    </div>
  );
}
