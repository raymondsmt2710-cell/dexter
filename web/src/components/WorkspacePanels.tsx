import type { TimelineStep } from "../workspace";

/** Daftar tahap nyata untuk panel kiri ruang kerja. */
export function StageChecklist({ steps }: { steps: TimelineStep[] }) {
  return (
    <ol className="ws-stage-list" aria-label="Tahap proyek">
      {steps.map((step) => {
        const statusClass =
          step.status === "aktif"
            ? " is-active"
            : step.status === "selesai"
              ? " is-done"
              : "";
        return (
          <li
            key={step.kode}
            className={`ws-stage-item${statusClass}`}
            data-status={step.status}
          >
            <span className="ws-stage-kode" aria-hidden="true">
              {step.kode}
            </span>
            <span>
              <strong>{step.label}</strong>
              <span className="ws-stage-status">{step.keterangan}</span>
            </span>
          </li>
        );
      })}
    </ol>
  );
}

export interface LayerItem {
  id: string;
  label: string;
  swatch: "struktur" | "lahan" | "biaya" | "catatan";
  active?: boolean;
}

/** Daftar lapisan informasi yang sedang ditampilkan di kanvas. */
export function LayerList({ items }: { items: LayerItem[] }) {
  return (
    <ul className="ws-layer-list" aria-label="Lapisan informasi">
      {items.map((item) => (
        <li
          key={item.id}
          className={`ws-layer-item${item.active ? " is-active" : ""}`}
        >
          <span className={`ws-layer-swatch swatch-${item.swatch}`} aria-hidden="true" />
          <span>{item.label}</span>
        </li>
      ))}
    </ul>
  );
}
