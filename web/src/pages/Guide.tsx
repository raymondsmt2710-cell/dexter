import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { getGuide } from "../api";
import Alert from "../components/Alert";
import PageHeader from "../components/PageHeader";
import type { GuideSummaryOut } from "../types";

export default function Guide() {
  const [items, setItems] = useState<GuideSummaryOut[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      try {
        const data = await getGuide();
        if (!cancelled) {
          setItems(data);
        }
      } catch (caught) {
        if (!cancelled) {
          setError(caught instanceof Error ? caught.message : "Gagal memuat panduan.");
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
    <div className="dexter-page">
      <PageHeader
        eyebrow="Panduan Struktur"
        title="Komponen struktur bangunan"
        lede="Enam komponen utama yang perlu dipahami. Setiap artikel memuat fungsi, rumus, asumsi, dan satuan."
      />

      {error && <Alert>{error}</Alert>}

      {loading ? (
        <p className="empty-state">Memuat panduan…</p>
      ) : (
        <ul className="dexter-list">
          {items.map((item) => (
            <li key={item.slug} className="dexter-list-item">
              <Link to={`/panduan/${item.slug}`}>
                <h2>{item.judul}</h2>
                <p>{item.ringkasan}</p>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
