import { useState } from "react";

import { postEstimate } from "../api";
import Alert from "../components/Alert";
import PageHeader from "../components/PageHeader";
import type { EstimateOut } from "../types";

export default function Estimate() {
  const [luas, setLuas] = useState(100);
  const [lantai, setLantai] = useState(1);
  const [result, setResult] = useState<EstimateOut | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async () => {
    setError(null);
    setLoading(true);
    try {
      const data = await postEstimate({ luas_m2: luas, jumlah_lantai: lantai });
      setResult(data);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Gagal menghitung estimasi.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="dexter-page">
      <PageHeader
        eyebrow="Estimasi"
        title="Estimasi material (perkiraan awal)"
        lede="Volume material dihitung dari koefisien per m² lantai. Koefisien adalah parameter awal yang bisa diubah, bukan ketentuan SNI."
      />

      {error && <Alert>{error}</Alert>}

      <form
        className="dexter-form panel"
        onSubmit={(event) => {
          event.preventDefault();
          void handleSubmit();
        }}
      >
        <label>
          <span>Luas lantai (m²)</span>
          <input
            type="number"
            min={1}
            step={1}
            value={luas}
            onChange={(event) => setLuas(Number(event.target.value))}
          />
        </label>
        <label>
          <span>Jumlah lantai</span>
          <input
            type="number"
            min={1}
            step={1}
            value={lantai}
            onChange={(event) => setLantai(Number(event.target.value))}
          />
        </label>
        <button type="submit" disabled={loading}>
          {loading ? "Menghitung…" : "Hitung estimasi"}
        </button>
      </form>

      {result && (
        <section className="panel hasil-section">
          <h2>Hasil estimasi</h2>
          <p className="dexter-disclaimer">
            <strong>Perkiraan awal.</strong> {result.disclaimer}
          </p>
          <div className="dexter-table-wrap">
            <table className="dexter-table">
              <caption className="sr-only">Perkiraan awal volume material</caption>
              <thead>
                <tr>
                  <th>Material</th>
                  <th>Volume</th>
                  <th>Satuan</th>
                  <th>Rumus</th>
                  <th>Asumsi</th>
                </tr>
              </thead>
              <tbody>
                {result.lines.map((line) => (
                  <tr key={line.material}>
                    <td>{line.material}</td>
                    <td>{line.volume.toLocaleString("id-ID", { maximumFractionDigits: 2 })}</td>
                    <td>{line.satuan}</td>
                    <td>{line.rumus}</td>
                    <td>{line.asumsi}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}
