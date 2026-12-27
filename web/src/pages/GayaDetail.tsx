import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { describeApiError, getGayaDetail } from "../api";
import type { ArchitectureStyleOut } from "../types";

const LABEL_KATEGORI: Record<string, string> = {
  tropis: "Tropis",
  modern: "Modern",
  nusantara: "Nusantara",
};

export default function GayaDetail() {
  const { slug } = useParams<{ slug: string }>();
  const [gaya, setGaya] = useState<ArchitectureStyleOut | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      if (!slug) {
        setError("Gaya arsitektur tidak ditemukan.");
        setLoading(false);
        return;
      }
      setLoading(true);
      setError(null);
      try {
        const data = await getGayaDetail(slug);
        if (!cancelled) {
          setGaya(data);
        }
      } catch (caught) {
        if (!cancelled) {
          setError(describeApiError(caught));
          setGaya(null);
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
  }, [slug]);

  return (
    <div className="dexter-page dexter-page-wide">
      <p>
        <Link to="/gaya" className="dexter-nav-link">
          Kembali ke galeri gaya
        </Link>
      </p>

      {error && (
        <div className="alert" role="alert">
          <strong>Perhatian.</strong> {error}
        </div>
      )}

      {loading ? (
        <p>Memuat detail gaya...</p>
      ) : gaya ? (
        <>
          <div className="dexter-hero">
            <p className="eyebrow">
              Gaya {LABEL_KATEGORI[gaya.kategori] ?? gaya.kategori}
            </p>
            <h2>{gaya.nama}</h2>
            <p className="lede">{gaya.ringkasan}</p>
          </div>

          <div className="gaya-detail-layout">
            <figure className="guide-figure">
              <img
                src={gaya.gambar_url}
                alt={`Ilustrasi skematis gaya ${gaya.nama}`}
              />
              <figcaption>
                Ilustrasi skematis, bukan gambar desain. Lisensi:{" "}
                {gaya.lisensi_gambar}.
              </figcaption>
            </figure>

            <div className="gaya-detail-text">
              <section className="panel">
                <h3>Sejarah singkat</h3>
                <p>{gaya.sejarah}</p>
              </section>
              <section className="panel">
                <h3>Ciri khas</h3>
                <ul>
                  {gaya.ciri_khas.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </section>
              <section className="panel">
                <h3>Material umum</h3>
                <ul>
                  {gaya.material_umum.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </section>
              <section className="panel">
                <h3>Tanggapan terhadap iklim</h3>
                <p>{gaya.respons_iklim}</p>
              </section>
            </div>
          </div>

          <section className="tanah-result-grid">
            <article className="dexter-card">
              <h3>Elemen dekoratif</h3>
              <p className="dexter-fieldset-note">
                Elemen hias atau penanda budaya; bukan pemikul beban utama.
              </p>
              <ul>
                {gaya.elemen_dekoratif.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </article>
            <article className="dexter-card">
              <h3>Elemen struktural</h3>
              <p className="dexter-fieldset-note">
                Elemen pemikul beban yang wajib dihitung insinyur struktur.
              </p>
              <ul>
                {gaya.elemen_struktural.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </article>
          </section>

          <p className="dexter-disclaimer">
            <strong>Catatan sumber.</strong> {gaya.sumber_catatan}
          </p>
          <p>
            <Link to="/rekomendasi" className="dexter-button">
              Gunakan gaya ini di rekomendasi
            </Link>
          </p>
        </>
      ) : null}
    </div>
  );
}
