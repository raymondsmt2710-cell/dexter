import { useState, type ReactNode } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";

import { describeApiError } from "../api";
import { useAuth } from "../auth";

const DISCLAIMER =
  "Alat bantu analisis awal. Tidak menggantikan perhitungan dan pengesahan " +
  "insinyur sipil bersertifikat. Dexter ditujukan untuk edukasi dan " +
  "perencanaan awal; jangan gunakan hasil ini sebagai satu-satunya dasar " +
  "keputusan desain atau keselamatan bangunan.";

const NAV_ITEMS: { to: string; label: string }[] = [
  { to: "/", label: "Beranda" },
  { to: "/panduan", label: "Panduan" },
  { to: "/proyek", label: "Proyek" },
  { to: "/kalkulator", label: "Kalkulator" },
  { to: "/tanah", label: "Tanah" },
  { to: "/material", label: "Material" },
  { to: "/gaya", label: "Gaya" },
  { to: "/rekomendasi", label: "Rekomendasi" },
  { to: "/estimasi", label: "Estimasi" },
  { to: "/rab", label: "RAB" },
  { to: "/laporan", label: "Laporan" },
  { to: "/standar", label: "Standar" },
  { to: "/konsultasi", label: "Konsultasi" },
];

interface LayoutProps {
  children: ReactNode;
}

export default function Layout({ children }: LayoutProps) {
  const navigate = useNavigate();
  const { user, loading, logout } = useAuth();
  const [logoutError, setLogoutError] = useState<string | null>(null);

  const handleLogout = async () => {
    setLogoutError(null);
    try {
      await logout();
      navigate("/");
    } catch (caught) {
      setLogoutError(describeApiError(caught));
    }
  };

  return (
    <div className="app-shell">
      <header className="dexter-header">
        <div className="dexter-brand">
          <Link to="/" className="dexter-brand-link">
            <span className="eyebrow">Dexter</span>
            <h1>Panduan &amp; Perencanaan Struktur</h1>
          </Link>
        </div>
        <nav className="dexter-nav" aria-label="Navigasi utama">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              className={({ isActive }) =>
                isActive ? "dexter-nav-link is-active" : "dexter-nav-link"
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
        <div className="dexter-account" aria-label="Akun pengguna">
          {loading ? null : user ? (
            <>
              <span className="dexter-account-name">Halo, {user.nama}</span>
              <button
                type="button"
                className="dexter-button-secondary"
                onClick={() => void handleLogout()}
              >
                Keluar
              </button>
            </>
          ) : (
            <>
              <Link className="dexter-nav-link" to="/masuk">
                Masuk
              </Link>
              <Link className="dexter-nav-link" to="/daftar">
                Daftar
              </Link>
            </>
          )}
        </div>
      </header>

      {logoutError && (
        <div className="alert" role="alert">
          <strong>Gagal keluar.</strong> {logoutError}
        </div>
      )}

      <main className="dexter-main">{children}</main>

      <footer className="app-footer">
        <p>{DISCLAIMER}</p>
        <p className="footer-note">
          Hasil adalah perkiraan awal. Dimensi, tulangan, dan keputusan desain
          wajib dihitung dan disahkan insinyur sipil berwenang.
        </p>
      </footer>
    </div>
  );
}
