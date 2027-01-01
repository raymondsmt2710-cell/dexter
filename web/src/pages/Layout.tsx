import { useEffect, useRef, useState, type ReactNode } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";

import { describeApiError } from "../api";
import { useAuth } from "../auth";
import Alert from "../components/Alert";
import CommandPalette from "../components/CommandPalette";
import ErrorBoundary from "../components/ErrorBoundary";
import FieldModeToggle, {
  readFieldMode,
  writeFieldMode,
} from "../components/FieldModeToggle";
import {
  HOME_LINK,
  NAV_GROUPS,
  groupAktif,
  isNavLinkActive,
  type NavGroup,
} from "../navigation";

const DISCLAIMER =
  "Alat bantu analisis awal. Tidak menggantikan perhitungan dan pengesahan " +
  "insinyur sipil bersertifikat. Dexter ditujukan untuk edukasi dan " +
  "perencanaan awal; jangan gunakan hasil ini sebagai satu-satunya dasar " +
  "keputusan desain atau keselamatan bangunan.";

function navLinkClass(active: boolean): string {
  return active ? "site-nav-link is-active" : "site-nav-link";
}

function panelLinkClass(active: boolean): string {
  return active ? "nav-panel-link is-active" : "nav-panel-link";
}

function mobileLinkClass(active: boolean): string {
  return active ? "mobile-nav-link is-active" : "mobile-nav-link";
}

interface DesktopNavProps {
  pathname: string;
  openGroup: string | null;
  onOpenGroup: (id: string | null) => void;
}

function DesktopNav({ pathname, openGroup, onOpenGroup }: DesktopNavProps) {
  const groupRefs = useRef<Record<string, HTMLDivElement | null>>({});
  const buttonRefs = useRef<Record<string, HTMLButtonElement | null>>({});

  useEffect(() => {
    if (openGroup === null) {
      return;
    }
    const handlePointer = (event: MouseEvent) => {
      const target = event.target as Node | null;
      if (!target) {
        return;
      }
      const ref = groupRefs.current[openGroup];
      if (ref && !ref.contains(target)) {
        onOpenGroup(null);
      }
    };
    const handleKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        onOpenGroup(null);
        buttonRefs.current[openGroup]?.focus();
      }
    };
    document.addEventListener("mousedown", handlePointer);
    document.addEventListener("keydown", handleKey);
    return () => {
      document.removeEventListener("mousedown", handlePointer);
      document.removeEventListener("keydown", handleKey);
    };
  }, [openGroup, onOpenGroup]);

  return (
    <nav className="site-nav" aria-label="Navigasi utama">
      <Link
        to={HOME_LINK.to}
        className={navLinkClass(isNavLinkActive(pathname, HOME_LINK.to))}
        aria-current={isNavLinkActive(pathname, HOME_LINK.to) ? "page" : undefined}
      >
        {HOME_LINK.label}
      </Link>
      {NAV_GROUPS.map((group: NavGroup) => {
        const panelId = `nav-panel-${group.id}`;
        const isOpen = openGroup === group.id;
        const isActiveGroup = groupAktif(pathname) === group.id;
        return (
          <div
            key={group.id}
            className="nav-group"
            ref={(node) => {
              groupRefs.current[group.id] = node;
            }}
          >
            <button
              type="button"
              className={
                isActiveGroup
                  ? "nav-group-button is-active-group"
                  : "nav-group-button"
              }
              aria-expanded={isOpen}
              aria-controls={panelId}
              aria-haspopup="true"
              ref={(node) => {
                buttonRefs.current[group.id] = node;
              }}
              onClick={() => onOpenGroup(isOpen ? null : group.id)}
            >
              {group.label}
              <span className="nav-caret" aria-hidden="true">
                ▾
              </span>
            </button>
            <div id={panelId} className="nav-panel" hidden={!isOpen}>
              {group.items.map((item) => {
                const active = isNavLinkActive(pathname, item.to);
                return (
                  <Link
                    key={item.to}
                    to={item.to}
                    className={panelLinkClass(active)}
                    aria-current={active ? "page" : undefined}
                    tabIndex={isOpen ? 0 : -1}
                    onClick={() => onOpenGroup(null)}
                  >
                    {item.label}
                  </Link>
                );
              })}
            </div>
          </div>
        );
      })}
    </nav>
  );
}

interface MobileNavProps {
  pathname: string;
  open: boolean;
  onToggle: () => void;
  onClose: () => void;
}

function MobileNav({ pathname, open, onToggle, onClose }: MobileNavProps) {
  const toggleRef = useRef<HTMLButtonElement | null>(null);

  useEffect(() => {
    if (!open) {
      return;
    }
    const handleKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        onClose();
        toggleRef.current?.focus();
      }
    };
    document.addEventListener("keydown", handleKey);
    return () => {
      document.removeEventListener("keydown", handleKey);
    };
  }, [open, onClose]);

  return (
    <>
      <button
        type="button"
        className="nav-toggle"
        aria-expanded={open}
        aria-controls="mobile-nav-panel"
        aria-label="Menu navigasi"
        ref={toggleRef}
        onClick={onToggle}
      >
        <span className="nav-toggle-bars" aria-hidden="true">
          <span className="nav-toggle-bar" />
          <span className="nav-toggle-bar" />
          <span className="nav-toggle-bar" />
        </span>
        Menu
      </button>
      <nav
        id="mobile-nav-panel"
        className="mobile-nav"
        hidden={!open}
        aria-label="Navigasi utama (ponsel)"
      >
        <Link
          to={HOME_LINK.to}
          className={mobileLinkClass(isNavLinkActive(pathname, HOME_LINK.to))}
          onClick={onClose}
        >
          {HOME_LINK.label}
        </Link>
        <Link
          to="/kawasan"
          className={mobileLinkClass(isNavLinkActive(pathname, "/kawasan"))}
          aria-current={isNavLinkActive(pathname, "/kawasan") ? "page" : undefined}
          onClick={onClose}
        >
          Kawasan multi-unit
        </Link>
        {NAV_GROUPS.map((group) => (
          <div key={group.id}>
            <p className="mobile-nav-group-label">{group.label}</p>
            {group.items.map((item) => {
              const active = isNavLinkActive(pathname, item.to);
              return (
                <Link
                  key={item.to}
                  to={item.to}
                  className={mobileLinkClass(active)}
                  aria-current={active ? "page" : undefined}
                  onClick={onClose}
                >
                  {item.label}
                </Link>
              );
            })}
          </div>
        ))}
      </nav>
    </>
  );
}

interface LayoutProps {
  children: ReactNode;
}

export default function Layout({ children }: LayoutProps) {
  const navigate = useNavigate();
  const location = useLocation();
  const { user, loading, logout } = useAuth();
  const [logoutError, setLogoutError] = useState<string | null>(null);
  const [openGroup, setOpenGroup] = useState<string | null>(null);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [fieldMode, setFieldMode] = useState<boolean>(() => readFieldMode());
  const [paletteOpen, setPaletteOpen] = useState(false);

  const handleFieldMode = (next: boolean) => {
    setFieldMode(next);
    writeFieldMode(next);
    if (typeof document !== "undefined") {
      document.documentElement.classList.toggle("field-mode-root", next);
    }
  };

  useEffect(() => {
    setOpenGroup(null);
    setMobileOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    if (fieldMode && typeof document !== "undefined") {
      document.documentElement.classList.add("field-mode-root");
    }
    return () => {
      if (typeof document !== "undefined") {
        document.documentElement.classList.remove("field-mode-root");
      }
    };
  }, [fieldMode]);

  useEffect(() => {
    const handleKey = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setPaletteOpen((current) => !current);
      }
    };
    document.addEventListener("keydown", handleKey);
    return () => document.removeEventListener("keydown", handleKey);
  }, []);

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
    <div className={fieldMode ? "app-shell field-mode" : "app-shell"}>
      <a className="skip-link" href="#konten-utama">
        Lewati ke konten utama
      </a>
      <header className="site-header">
        <div className="site-header-main">
          <div className="dexter-brand">
            <Link to="/" className="dexter-brand-link">
              <span className="eyebrow">Dexter</span>
              <span className="dexter-brand-title">
                Panduan &amp; Perencanaan Struktur
              </span>
            </Link>
          </div>
          <div className="dexter-account" aria-label="Akun pengguna">
            <button
              type="button"
              className="dexter-nav-link command-trigger"
              aria-haspopup="dialog"
              aria-keyshortcuts="Control+K Meta+K"
              onClick={() => setPaletteOpen(true)}
            >
              Cari halaman… <kbd>Ctrl K</kbd>
            </button>
            <Link className="dexter-nav-link" to="/alur">
              Alur proyek
            </Link>
            <Link className="dexter-nav-link" to="/kawasan">
              Kawasan
            </Link>
            <Link className="dexter-nav-link" to="/glosarium">
              Glosarium
            </Link>
            <Link className="dexter-nav-link" to="/preferensi">
              Preferensi
            </Link>
            <FieldModeToggle active={fieldMode} onToggle={handleFieldMode} />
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
        </div>
        <div className="site-header-nav">
          <DesktopNav
            pathname={location.pathname}
            openGroup={openGroup}
            onOpenGroup={setOpenGroup}
          />
          <MobileNav
            pathname={location.pathname}
            open={mobileOpen}
            onToggle={() => setMobileOpen((prev) => !prev)}
            onClose={() => setMobileOpen(false)}
          />
        </div>
      </header>

      {logoutError && <Alert title="Gagal keluar">{logoutError}</Alert>}

      <main className="dexter-main" id="konten-utama" tabIndex={-1}>
        <ErrorBoundary>{children}</ErrorBoundary>
      </main>

      <CommandPalette open={paletteOpen} onClose={() => setPaletteOpen(false)} />

      <footer className="app-footer">
        <p>{DISCLAIMER}</p>
        <p className="footer-note">
          <Link to="/glosarium">Glosarium istilah</Link> ·{" "}
          <Link to="/alur">Alur proyek</Link> ·{" "}
          <Link to="/kawasan">Kawasan multi-unit</Link> ·{" "}
          <Link to="/preferensi">Preferensi tampilan</Link> ·{" "}
          <Link to="/tentang">Tentang Dexter</Link>
        </p>
        <p className="footer-note">
          Hasil adalah perkiraan awal. Dimensi, tulangan, dan keputusan desain
          wajib dihitung dan disahkan insinyur sipil berwenang.
        </p>
      </footer>
    </div>
  );
}
