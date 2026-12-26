import { Link } from "react-router-dom";

export default function NotFound() {
  return (
    <div className="dexter-page">
      <p className="eyebrow">404</p>
      <h2>Halaman tidak ditemukan</h2>
      <p className="lede">
        Alamat yang Anda buka tidak ada di Dexter. Periksa kembali tautannya
        atau kembali ke beranda.
      </p>
      <p>
        <Link to="/">Kembali ke beranda</Link>
      </p>
    </div>
  );
}
