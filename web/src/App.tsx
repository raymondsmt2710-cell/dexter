import { useEffect, useMemo, useState } from "react";

import { getDemo, getHealth, runAnalysis } from "./api";
import ControlPanel from "./components/ControlPanel";
import FrameViewer from "./components/FrameViewer";
import ResultsPanel from "./components/ResultsPanel";
import type { AnalysisOut, AnalyzeRequest, HealthOut } from "./types";

const FALLBACK_DISCLAIMER =
  "StructCollapse AI adalah alat bantu analisis awal untuk edukasi dan " +
  "penelitian. Hasil simulasi TIDAK menggantikan analisis oleh insinyur " +
  "sipil struktural bersertifikat. Jangan gunakan hasil ini sebagai satu-" +
  "satunya dasar keputusan desain atau keselamatan bangunan.";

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
          setError(
            "OpenSeesPy tidak terpasang di server. Pasang dependensi solver, " +
              'lalu jalankan ulang API: pip install -e ".[solver,web]"',
          );
          return;
        }

        setLoading(true);
        const output = await runAnalysis(demo);
        if (!cancelled) {
          setResult(output);
        }
      } catch (caught) {
        if (!cancelled) {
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

  const handleRun = async () => {
    if (!request) {
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const output = await runAnalysis(request);
      setResult(output);
    } catch (caught) {
      setError(toMessage(caught));
    } finally {
      setLoading(false);
    }
  };

  const handleLoadDemo = async () => {
    setLoading(true);
    setError(null);
    try {
      const demo = await getDemo();
      setRequest(demo);
      const output = await runAnalysis(demo);
      setResult(output);
    } catch (caught) {
      setError(toMessage(caught));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app-shell">
      <header className="app-header">
        <div>
          <p className="eyebrow">StructCollapse AI · Fase 5–6</p>
          <h1>Analisis Rangka 3D</h1>
          <p className="lede">
            Stress-test awal bangunan: geometri grid, analisis elastis linier,
            dan viewer deformasi. Bukan desain final.
          </p>
        </div>
        <div className="header-status">
          <span
            className={
              health?.solver_available
                ? "status-pill status-ok"
                : "status-pill status-warn"
            }
          >
            {health
              ? health.solver_available
                ? "Solver siap"
                : "Solver tidak tersedia"
              : "Memeriksa solver…"}
          </span>
          {health && <span className="version">API v{health.version}</span>}
        </div>
      </header>

      {error && (
        <div className="alert" role="alert">
          <strong>Perhatian.</strong> {error}
        </div>
      )}

      <main className="workspace">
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
          <aside className="panel control-panel">
            <p>Memuat model contoh…</p>
          </aside>
        )}

        <section className="viewer-panel" aria-label="Viewer rangka 3D">
          <div className="viewer-heading">
            <div>
              <p className="eyebrow">Viewer</p>
              <h2>Rangka 3D</h2>
            </div>
            <div className="viewer-meta">
              <span>Elastis linier</span>
              <span>
                Skala deformasi ×
                {scaleFactor.toLocaleString("id-ID", {
                  maximumFractionDigits: 1,
                })}
              </span>
            </div>
          </div>
          {result ? (
            <FrameViewer
              model={result.model}
              displacements={result.displacements}
              showDeformed={showDeformed}
              scaleFactor={scaleFactor}
            />
          ) : (
            <div className="viewer-empty">
              <p>{loading ? "Menghitung model contoh…" : "Belum ada hasil analisis."}</p>
            </div>
          )}
        </section>
      </main>

      {result && <ResultsPanel result={result} />}

      <footer className="app-footer">
        <p>{result?.disclaimer ?? FALLBACK_DISCLAIMER}</p>
        <p className="footer-note">
          Hasil adalah respons elastis linier terhadap beban contoh. Tidak ada
          klaim keamanan, nonlinearitas, P-Delta, atau diafragma pelat.
        </p>
      </footer>
    </div>
  );
}
