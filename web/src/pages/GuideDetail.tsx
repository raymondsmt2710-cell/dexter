import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { getGuideArticle } from "../api";
import Alert from "../components/Alert";
import PageHeader from "../components/PageHeader";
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
        <p className="empty-state">Memuat…</p>
      </div>
    );
  }

  if (error || !article) {
    return (
      <div className="dexter-page">
        <Alert>{error ?? "Komponen tidak ditemukan."}</Alert>
        <Link to="/panduan" className="back-link">
          ← Kembali ke daftar panduan
        </Link>
      </div>
    );
  }

  return (
    <div className="dexter-page">
      <Link to="/panduan" className="back-link">
        ← Kembali ke daftar panduan
      </Link>
      <PageHeader
        eyebrow="Panduan"
        title={article.judul}
        lede={article.ringkasan}
      />

      {article.gambar_url ? (
        <figure className="guide-figure">
          <img src={article.gambar_url} alt={`Ilustrasi skematis ${article.judul}`} />
          <figcaption>Ilustrasi skematis {article.judul.toLowerCase()}, bukan gambar desain.</figcaption>
        </figure>
      ) : null}

      <section className="panel">
        <h2>Fungsi</h2>
        <ul className="dexter-list-bullet">
          {article.fungsi.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </section>

      <section className="panel">
        <h2>Rumus</h2>
        <div className="dexter-table-wrap">
          <table className="dexter-table">
            <caption className="sr-only">Rumus {article.judul}</caption>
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
        </div>
      </section>

      <section className="panel">
        <h2>Asumsi</h2>
        <ul className="dexter-list-bullet">
          {article.asumsi.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </section>

      <section className="panel">
        <h2>Kesalahan umum</h2>
        <ul className="dexter-list-bullet">
          {article.kesalahan_umum.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </section>

      <section className="panel">
        <h2>Satuan</h2>
        <p>{article.satuan.join(", ")}</p>
      </section>

      <Link to="/panduan" className="back-link">
        ← Kembali ke daftar panduan
      </Link>
    </div>
  );
}
