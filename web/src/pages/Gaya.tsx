import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { describeApiError, getGayaArsitektur } from "../api";
import Alert from "../components/Alert";
import PageHeader from "../components/PageHeader";
import type { ArchitectureStyleOut } from "../types";

const LABEL_KATEGORI: Record<string, string> = {
  tropis: "Tropis",
  modern: "Modern",
  nusantara: "Nusantara",
};

export default function Gaya() {
  const [gaya, setGaya] = useState<ArchitectureStyleOut[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      try {
        const data = await getGayaArsitektur();
        if (!cancelled) {
          setGaya(data);
        }
      } catch (caught) {
        if (!cancelled) {
          setError(describeApiError(caught));
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="dexter-page dexter-page-wide">
      <PageHeader
        eyebrow="Galeri Arsitektur"
        title="Gaya bangunan tropis, modern, dan Nusantara"
        lede="Sembilan gaya arsitektur dengan penjelasan sejarah, ciri khas, material umum, tanggapan terhadap iklim, serta pembedaan elemen dekoratif dan struktural."
        notes={
          <p className="dexter-disclaimer">
            <strong>Catatan.</strong> Uraian bersifat edukatif umum dan bukan
            panduan desain. Ilustrasi SVG adalah karya orisinal Dexter berlisensi
            CC0-1.0 dan hanya skematis. Detail sejarah, istilah daerah, dan
            penerapan struktur wajib diverifikasi ke literatur arsitektur atau
            ahli.
          </p>
        }
        actions={
          <>
            <Link to="/rekomendasi" className="dexter-button">
              Pilih gaya di rekomendasi
            </Link>
            <Link to="/material" className="dexter-button dexter-button-secondary">
              Lihat katalog material
            </Link>
          </>
        }
      />

      {error && <Alert>{error}</Alert>}

      {loading ? (
        <p className="empty-state">Memuat galeri gaya...</p>
      ) : gaya.length > 0 ? (
        <section className="gaya-grid" aria-label="Galeri gaya arsitektur">
          {gaya.map((item) => (
            <Link
              key={item.slug}
              to={`/gaya/${item.slug}`}
              className="dexter-card gaya-card"
            >
              <img
                src={item.gambar_url}
                alt={`Ilustrasi skematis gaya ${item.nama}`}
                loading="lazy"
              />
              <div className="gaya-card-body">
                <span className="gaya-kategori">
                  {LABEL_KATEGORI[item.kategori] ?? item.kategori}
                </span>
                <h3>{item.nama}</h3>
                <p>{item.ringkasan}</p>
                <small className="material-source">
                  Ilustrasi: {item.lisensi_gambar}
                </small>
              </div>
            </Link>
          ))}
        </section>
      ) : (
        !error && <p className="empty-state">Belum ada gaya arsitektur.</p>
      )}
    </div>
  );
}
