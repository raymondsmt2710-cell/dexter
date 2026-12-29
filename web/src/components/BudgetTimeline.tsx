import { Link } from "react-router-dom";

import { formatRupiah } from "../format";
import type { TimelineStep } from "../workspace";

export interface BudgetSummary {
  value: number;
  label?: string;
  note?: string;
  source?: string;
}

interface BudgetTimelineProps {
  budget?: BudgetSummary | null;
  timeline: TimelineStep[];
  links?: { to: string; label: string }[];
  emptyMessage?: string;
}

/** Anggaran (dari data RAB/rekomendasi) dan linimasa tahap nyata, tanpa jadwal karangan. */
export default function BudgetTimeline({
  budget,
  timeline,
  links = [],
  emptyMessage = "Anggaran belum dihitung.",
}: BudgetTimelineProps) {
  return (
    <section className="ws-panel" aria-label="Anggaran dan linimasa">
      <div className="ws-bottom-grid">
        <div className="ws-budget">
          <p className="ws-panel-kicker">Anggaran</p>
          <p className="ws-budget-label">
            {budget?.label ?? "Anggaran perkiraan awal"}
          </p>
          {budget ? (
            <>
              <p className="ws-budget-value">{formatRupiah(budget.value)}</p>
              <p className="ws-budget-note">
                {budget.note ?? "Perkiraan awal — belum termasuk biaya tak terduga."}
              </p>
              {budget.source && (
                <p className="ws-assistant-note">Sumber: {budget.source}</p>
              )}
            </>
          ) : (
            <p className="ws-empty">{emptyMessage}</p>
          )}
          {links.length > 0 && (
            <div className="ws-links">
              {links.map((link) => (
                <Link
                  key={link.to}
                  to={link.to}
                  className="dexter-button dexter-button-secondary"
                >
                  {link.label}
                </Link>
              ))}
            </div>
          )}
        </div>

        <div className="ws-timeline-wrap">
          <p className="ws-panel-kicker">Linimasa</p>
          <h3>Linimasa tahap</h3>
          <ol className="ws-timeline">
            {timeline.map((step) => {
              const statusClass =
                step.status === "aktif"
                  ? " is-active"
                  : step.status === "selesai"
                    ? " is-done"
                    : " is-later";
              return (
                <li
                  key={step.kode}
                  className={`ws-timeline-step${statusClass}`}
                  data-status={step.status}
                >
                  <strong>
                    {step.kode} · {step.label}
                  </strong>
                  <span>{step.keterangan}</span>
                </li>
              );
            })}
          </ol>
        </div>
      </div>
    </section>
  );
}
