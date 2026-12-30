import { useState } from "react";

import { describeApiError, postPrecheck } from "../api";
import type { AnalyzeRequest, PrecheckOut } from "../types";

interface PrecheckPanelProps {
  request: AnalyzeRequest | null;
  disabled?: boolean;
}

const LABEL_STATUS: Record<string, string> = {
  lulus: "Lulus cek awal",
  perlu_diperiksa: "Perlu diperiksa",
  belum_cukup_data: "Belum cukup data",
};

/** Cek awal kelengkapan data dan cakupan SNI; bukan pernyataan kepatuhan. */
export default function PrecheckPanel({ request, disabled }: PrecheckPanelProps) {
  const [result, setResult] = useState<PrecheckOut | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const jalankan = async () => {
    if (!request) {
      return;
    }
    setError(null);
    setResult(null);
    setLoading(true);
    try {
      setResult(
        await postPrecheck({
          n_bays_x: request.config.n_bays_x,
          n_bays_z: request.config.n_bays_z,
          n_stories: request.config.n_stories,
          bay_width_x: request.config.bay_width_x,
          bay_width_z: request.config.bay_width_z,
          story_height: request.config.story_height,
          gravity_per_floor_node: request.loads.gravity_per_floor_node,
          lateral_top: request.loads.lateral_top,
          lateral_direction: request.loads.lateral_direction,
          support_type: request.config.support_type,
        }),
      );
    } catch (caught) {
      setError(describeApiError(caught));
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="ws-panel" aria-label="Cek awal SNI">
      <div className="ws-panel-heading">
        <div>
          <p className="ws-panel-kicker">Cek awal</p>
          <h2>Kelengkapan SNI</h2>
        </div>
      </div>
      <p className="ws-panel-note">
        Dexter memeriksa kelengkapan data dan menampilkan rujukan standar.
        Edisi dan pasal belum diverifikasi; ini bukan pernyataan kepatuhan.
      </p>
      <button
        type="button"
        className="dexter-button-secondary"
        disabled={disabled || loading || !request}
        onClick={() => void jalankan()}
      >
        {loading ? "Memeriksa…" : "Cek awal SNI"}
      </button>
      {error && (
        <p className="field-error" role="alert">
          {error}
        </p>
      )}
      {result && (
        <div>
          <p className="dexter-disclaimer">
            <strong>{result.label}.</strong> {result.ringkasan}
          </p>
          <ul className="dexter-list">
            {result.items.map((item) => (
              <li key={item.kode} className="dexter-list-item">
                <strong>{item.judul}</strong>{" "}
                <span
                  className={
                    item.status === "lulus"
                      ? "status-pill status-ok"
                      : "status-pill status-warn"
                  }
                >
                  {LABEL_STATUS[item.status] ?? item.status}
                </span>
                <p>{item.pesan}</p>
                <p className="dexter-fieldset-note">
                  Rujukan: {item.rujukan} ({item.status_rujukan})
                </p>
              </li>
            ))}
          </ul>
          <p className="dexter-fieldset-note">{result.catatan}</p>
        </div>
      )}
    </section>
  );
}
