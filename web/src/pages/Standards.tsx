import { useEffect, useState } from "react";

import { getStandards } from "../api";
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
      <p className="eyebrow">Standar</p>
      <h2>Referensi SNI</h2>
      <p className="lede">
        Daftar standar yang menjadi rujukan. Status edisi ditampilkan apa
        adanya; angka standar tidak ditampilkan sebelum edisinya dikonfirmasi
        dari sumber resmi.
      </p>

      {error && (
        <div className="alert" role="alert">
          <strong>Perhatian.</strong> {error}
        </div>
      )}

      {loading ? (
        <p>Memuat standar…</p>
      ) : (
        <table className="dexter-table">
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
      )}
    </div>
  );
}
