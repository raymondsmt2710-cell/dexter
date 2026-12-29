import { useEffect, useMemo, useState } from "react";

import { getDemo, getHealth, runAnalysis } from "./api";
import AnalysisProcess from "./components/AnalysisProcess";
import AssistantPanel from "./components/AssistantPanel";
import BudgetTimeline from "./components/BudgetTimeline";
import ControlPanel from "./components/ControlPanel";
import FrameViewer from "./components/FrameViewer";
import PageHeader from "./components/PageHeader";
import ResultsPanel from "./components/ResultsPanel";
import WorkspaceShell from "./components/WorkspaceShell";
import { LayerList, StageChecklist } from "./components/WorkspacePanels";
import type { AnalysisOut, AnalyzeRequest, HealthOut } from "./types";
import { buildAnalysisInsights, buildTimeline, type AnalysisPhase } from "./workspace";

const FALLBACK_DISCLAIMER =
  "Alat bantu analisis awal. Tidak menggantikan perhitungan dan pengesahan " +
  "insinyur sipil bersertifikat. Dexter ditujukan untuk edukasi " +
  "dan penelitian; jangan gunakan hasil ini sebagai satu-satunya dasar " +
  "keputusan desain atau keselamatan bangunan.";

function toMessage(error: unknown): string {
  if (error instanceof Error) {
    return error.message;
  }
  return "Terjadi kesalahan yang tidak diketahui.";
}

function computeScaleFactor(result: AnalysisOut | null): number {
  if (!result || result.summary.max_displacement <= 0) {
    return 1;
  }
  const xs = result.model.nodes.map((node) => node.x);
  const ys = result.model.nodes.map((node) => node.y);
  const zs = result.model.nodes.map((node) => node.z);
  const diagonal = Math.hypot(
    Math.max(...xs) - Math.min(...xs),
    Math.max(...ys) - Math.min(...ys),
    Math.max(...zs) - Math.min(...zs),
  );
  if (diagonal <= 0) {
    return 1;
  }
  const raw = (0.08 * diagonal) / result.summary.max_displacement;
  return Math.min(Math.max(raw, 1), 1_000_000);
}

export default function App() {
  const [health, setHealth] = useState<HealthOut | null>(null);
  const [request, setRequest] = useState<AnalyzeRequest | null>(null);
  const [result, setResult] = useState<AnalysisOut | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showDeformed, setShowDeformed] = useState(true);
  const [highlightNode, setHighlightNode] = useState<number | null>(null);
  const [phase, setPhase] = useState<AnalysisPhase>("boot");

  useEffect(() => {
    let cancelled = false;

    const boot = async () => {
      try {
        const [healthOut, demo] = await Promise.all([getHealth(), getDemo()]);
        if (cancelled) {
          return;
        }
        setHealth(healthOut);
        setRequest(demo);

        if (!healthOut.solver_available) {
          setPhase("error");
          setError(
            "OpenSeesPy tidak terpasang di server. Pasang dependensi solver, " +
              'lalu jalankan ulang API: pip install -e ".[solver,web]"',
          );
          return;
        }

        setLoading(true);
        setPhase("running");
        const output = await runAnalysis(demo);
        if (!cancelled) {
          setResult(output);
          setPhase("done");
        }
      } catch (caught) {
        if (!cancelled) {
          setPhase("error");
          setError(toMessage(caught));
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    };

    void boot();
    return () => {
      cancelled = true;
    };
  }, []);

  const scaleFactor = useMemo(() => computeScaleFactor(result), [result]);
  const insights = useMemo(
    () => (result ? buildAnalysisInsights(result) : []),
    [result],
  );
  const timeline = useMemo(() => buildTimeline("C"), []);

  const handleRun = async () => {
    if (!request) {
      return;
    }
    setLoading(true);
    setError(null);
    setHighlightNode(null);
    setPhase("running");
    try {
      const output = await runAnalysis(request);
      setResult(output);
      setPhase("done");
    } catch (caught) {
      setPhase("error");
      setError(toMessage(caught));
    } finally {
      setLoading(false);
    }
  };

  const handleLoadDemo = async () => {
    setLoading(true);
    setError(null);
    setHighlightNode(null);
    try {
      const demo = await getDemo();
      setRequest(demo);
      setPhase("running");
      const output = await runAnalysis(demo);
      setResult(output);
      setPhase("done");
    } catch (caught) {
      setPhase("error");
      setError(toMessage(caught));
    } finally {
      setLoading(false);
    }
  };

  const solverLabel = health
    ? health.solver_available
      ? "Solver siap"
      : "Solver tidak tersedia"
    : "Memeriksa solver…";

  const leftPanel = (
    <>
      <div className="ws-panel">
        <div className="ws-panel-heading">
          <div>
            <p className="ws-panel-kicker">Tahap</p>
            <h2>Tahap proyek</h2>
          </div>
        </div>
        <StageChecklist steps={timeline} />
        <LayerList
          items={[
            { id: "model", label: "Model rangka", swatch: "struktur", active: Boolean(result) },
            {
              id: "deformasi",
              label: "Bentuk terdeformasi",
              swatch: "biaya",
              active: Boolean(result) && showDeformed,
            },
            {
              id: "temuan",
              label: "Temuan & peringatan",
              swatch: "catatan",
              active: Boolean(result),
            },
          ]}
        />
      </div>
      {request ? (
        <ControlPanel
          request={request}
          loading={loading}
          showDeformed={showDeformed}
          onChange={setRequest}
          onRun={() => void handleRun()}
          onLoadDemo={() => void handleLoadDemo()}
          onToggleDeformed={setShowDeformed}
        />
      ) : (
        <div className="ws-panel">
          <p>Memuat model contoh…</p>
        </div>
      )}
    </>
  );

  const canvas = (
    <>
      <AnalysisProcess phase={phase} requestReady={Boolean(request)} result={result} />
      {result ? (
        <FrameViewer
          model={result.model}
          displacements={result.displacements}
          showDeformed={showDeformed}
          scaleFactor={scaleFactor}
          highlightNode={highlightNode}
        />
      ) : (
        <div className="viewer-empty">
          <p>{loading ? "Menghitung model contoh…" : "Belum ada hasil analisis."}</p>
        </div>
      )}
    </>
  );

  return (
    <div className="dexter-page dexter-page-wide">
      <PageHeader
        eyebrow="Ruang Kerja Analisis"
        title="Analisis Rangka 3D"
        lede="Stress-test awal bangunan: geometri grid, analisis elastis linier, dan viewer deformasi. Bukan desain final."
        notes={
          <p className="dexter-disclaimer">
            <strong>Perkiraan awal.</strong> {result?.disclaimer ?? FALLBACK_DISCLAIMER}
          </p>
        }
        actions={
          <>
            <span
              className={
                health?.solver_available
                  ? "status-pill status-ok"
                  : "status-pill status-warn"
              }
            >
              {solverLabel}
            </span>
            {health && <span className="version">API v{health.version}</span>}
          </>
        }
      />

      {error && (
        <div className="alert" role="alert">
          <strong>Perhatian.</strong> {error}
        </div>
      )}

      <WorkspaceShell
        title="Rangka 3D"
        kicker="Kanvas analisis"
        meta={`Elastis linier · skala deformasi ×${scaleFactor.toLocaleString("id-ID", {
          maximumFractionDigits: 1,
        })}`}
        left={leftPanel}
        canvas={canvas}
        assistant={
          <AssistantPanel
            insights={insights}
            heading="Temuan analisis"
            highlightedNode={highlightNode}
            onHighlightNode={setHighlightNode}
            emptyMessage={
              loading
                ? "Sedang menghitung model contoh. Temuan akan muncul setelah perhitungan selesai."
                : "Belum ada hasil analisis. Tekan Jalankan analisis untuk menghitung temuan."
            }
          />
        }
        bottom={
          <BudgetTimeline
            budget={null}
            timeline={timeline}
            links={[
              { to: "/rekomendasi", label: "Susun rekomendasi biaya" },
              { to: "/rab", label: "Hitung RAB" },
            ]}
            emptyMessage="Anggaran belum dihitung. Analisis rangka tidak menghasilkan biaya."
          />
        }
      />

      {result && (
        <div className="ws-results">
          <ResultsPanel result={result} />
        </div>
      )}
    </div>
  );
}
