import { useEffect, useState } from "react";

import { getStandards } from "../api";
import Alert from "../components/Alert";
import PageHeader from "../components/PageHeader";
import type { StandardOut } from "../types";

export default function Standards() {
  const [items, setItems] = useState<StandardOut[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      try {
        const data = await getStandards();
        if (!cancelled) {
          setItems(data);
        }
      } catch (caught) {
        if (!cancelled) {
          setError(caught instanceof Error ? caught.message : "Gagal memuat standar.");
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
        eyebrow="Standar"
        title="Referensi SNI"
        lede="Daftar standar yang menjadi rujukan. Status edisi ditampilkan apa adanya; angka standar tidak ditampilkan sebelum edisinya dikonfirmasi dari sumber resmi."
      />

      {error && <Alert>{error}</Alert>}

      {loading ? (
        <p className="empty-state">Memuat standar…</p>
      ) : (
        <div className="dexter-table-wrap">
          <table className="dexter-table">
            <caption className="sr-only">Daftar referensi SNI dan status verifikasi</caption>
            <thead>
              <tr>
                <th>Kode</th>
                <th>Judul</th>
                <th>Edisi</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr key={item.kode}>
                  <td>{item.kode}</td>
                  <td>{item.judul}</td>
                  <td>{item.edisi}</td>
                  <td>
                    <span className="status-pill status-warn">{item.status_verifikasi}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
