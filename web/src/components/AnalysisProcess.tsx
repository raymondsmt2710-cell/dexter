import type { AnalysisOut } from "../types";
import {
  buildAnalysisProcess,
  type AnalysisPhase,
  type ProcessStepStatus,
} from "../workspace";

interface AnalysisProcessProps {
  phase: AnalysisPhase;
  requestReady: boolean;
  result: AnalysisOut | null;
}

const LABEL_STATUS: Record<ProcessStepStatus, string> = {
  selesai: "selesai",
  aktif: "sedang berjalan",
  menunggu: "menunggu",
  gagal: "gagal",
};

/**
 * Langkah proses analisis yang nyata: hanya mengikuti fase permintaan klien
 * (memuat model, menunggu solver, menerima respons) tanpa timer atau animasi palsu.
 */
export default function AnalysisProcess({
  phase,
  requestReady,
  result,
}: AnalysisProcessProps) {
  const langkah = buildAnalysisProcess({ phase, requestReady, result });

  return (
    <section className="ws-panel ws-process" aria-label="Proses analisis">
      <div className="ws-panel-heading">
        <div>
          <p className="ws-panel-kicker">Proses</p>
          <h2>Proses analisis</h2>
        </div>
      </div>
      <ol className="ws-process-list" role="status" aria-live="polite">
        {langkah.map((step) => (
          <li key={step.kode} className="ws-process-step" data-status={step.status}>
            <div className="ws-process-head">
              <strong>{step.label}</strong>
              <span className="ws-process-status">{LABEL_STATUS[step.status]}</span>
            </div>
            <p>{step.detail}</p>
          </li>
        ))}
      </ol>
    </section>
  );
}
