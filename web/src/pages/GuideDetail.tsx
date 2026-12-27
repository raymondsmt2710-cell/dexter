import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { getGuideArticle } from "../api";
import { formatFormula } from "../guide";
import type { GuideOut } from "../types";

export default function GuideDetail() {
  const { slug } = useParams<{ slug: string }>();
  const [article, setArticle] = useState<GuideOut | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      if (!slug) {
        return;
      }
      setLoading(true);
      setError(null);
      try {
        const data = await getGuideArticle(slug);
        if (!cancelled) {
          setArticle(data);
        }
      } catch (caught) {
        if (!cancelled) {
          setError(caught instanceof Error ? caught.message : "Komponen tidak ditemukan.");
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

  if (loading) {
    return (
      <div className="dexter-page">
        <p>Memuat…</p>
      </div>
    );
  }

  if (error || !article) {
    return (
      <div className="dexter-page">
        <div className="alert" role="alert">
          <strong>Perhatian.</strong> {error ?? "Komponen tidak ditemukan."}
        </div>
        <p>
          <Link to="/panduan">Kembali ke daftar panduan</Link>
        </p>
      </div>
    );
  }

  return (
    <div className="dexter-page">
      <p className="eyebrow">Panduan</p>
      <h2>{article.judul}</h2>
      <p className="lede">{article.ringkasan}</p>

      {article.gambar_url ? (
        <figure className="guide-figure">
          <img src={article.gambar_url} alt={`Ilustrasi skematis ${article.judul}`} />
          <figcaption>Ilustrasi skematis {article.judul.toLowerCase()}, bukan gambar desain.</figcaption>
        </figure>
      ) : null}

      <section>
        <h3>Fungsi</h3>
        <ul>
          {article.fungsi.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </section>

      <section>
        <h3>Rumus</h3>
        <table className="dexter-table">
          <thead>
            <tr>
              <th>Rumus</th>
              <th>Keterangan</th>
            </tr>
          </thead>
          <tbody>
            {article.rumus.map((f) => (
              <tr key={f.name}>
                <td>{formatFormula(f)}</td>
                <td>{f.keterangan}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section>
        <h3>Asumsi</h3>
        <ul>
          {article.asumsi.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </section>

      <section>
        <h3>Kesalahan umum</h3>
        <ul>
          {article.kesalahan_umum.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </section>

      <section>
        <h3>Satuan</h3>
        <p>{article.satuan.join(", ")}</p>
      </section>

      <p>
        <Link to="/panduan">Kembali ke daftar panduan</Link>
      </p>
    </div>
  );
}
