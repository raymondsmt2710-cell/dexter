import { useEffect, useMemo, useState } from "react";

import {
  getAnalysisJob,
  getDemo,
  getHealth,
  postAnalysisJob,
  runAnalysis,
} from "./api";
import AnalysisProcess from "./components/AnalysisProcess";
import AssistantPanel from "./components/AssistantPanel";
import BudgetTimeline from "./components/BudgetTimeline";
import ControlPanel from "./components/ControlPanel";
import FrameViewer from "./components/FrameViewer";
import GlossaryTerm from "./components/GlossaryTerm";
import LearningNote from "./components/LearningNote";
import MissingDataPanel from "./components/MissingDataPanel";
import PageHeader from "./components/PageHeader";
import PrecheckPanel from "./components/PrecheckPanel";
import ResultsPanel from "./components/ResultsPanel";
import WorkspaceShell from "./components/WorkspaceShell";
import { LayerList, StageChecklist } from "./components/WorkspacePanels";
import type { AnalysisOut, AnalyzeRequest, HealthOut, JobOut, LoadsIn } from "./types";
import { buildAnalysisInsights, buildTimeline, type AnalysisPhase } from "./workspace";

const SAVED_PARAMS_KEY = "dexter-analysis-params-v1";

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
  const [jobStatus, setJobStatus] = useState<JobOut | null>(null);
  const [paramsMessage, setParamsMessage] = useState<string | null>(null);
  const [analyzedLoads, setAnalyzedLoads] = useState<LoadsIn | null>(null);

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
          setAnalyzedLoads(demo.loads);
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
      setAnalyzedLoads(request.loads);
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
    setJobStatus(null);
    try {
      const demo = await getDemo();
      setRequest(demo);
      setPhase("running");
      const output = await runAnalysis(demo);
      setResult(output);
      setAnalyzedLoads(demo.loads);
      setPhase("done");
    } catch (caught) {
      setPhase("error");
      setError(toMessage(caught));
    } finally {
      setLoading(false);
    }
  };

  const handleRunQueue = async () => {
    if (!request) {
      return;
    }
    setLoading(true);
    setError(null);
    setHighlightNode(null);
    setJobStatus(null);
    setPhase("running");
    try {
      let job = await postAnalysisJob(request);
      setJobStatus(job);
      for (let i = 0; i < 240 && (job.status === "queued" || job.status === "running"); i += 1) {
        await new Promise((resolve) => setTimeout(resolve, 500));
        job = await getAnalysisJob(job.id);
        setJobStatus(job);
      }
      if (job.status === "done" && job.hasil) {
        setResult(job.hasil);
        setAnalyzedLoads(request.loads);
        setPhase("done");
      } else if (job.status === "error") {
        setPhase("error");
        setError(job.error ?? "Analisis gagal di antrean.");
      } else {
        setPhase("error");
        setError("Pekerjaan belum selesai. Periksa lagi status antrean beberapa saat lagi.");
      }
    } catch (caught) {
      setPhase("error");
      setError(toMessage(caught));
    } finally {
      setLoading(false);
    }
  };

  const simpanParameter = () => {
    if (!request || typeof window === "undefined") {
      return;
    }
    try {
      window.localStorage.setItem(SAVED_PARAMS_KEY, JSON.stringify(request));
      setParamsMessage("Parameter model tersimpan di peramban ini.");
    } catch {
      setParamsMessage("Penyimpanan peramban diblokir; parameter tidak tersimpan.");
    }
  };

  const muatParameter = () => {
    if (typeof window === "undefined") {
      return;
    }
    try {
      const raw = window.localStorage.getItem(SAVED_PARAMS_KEY);
      if (!raw) {
        setParamsMessage("Belum ada parameter tersimpan di peramban ini.");
        return;
      }
      const parsed = JSON.parse(raw) as AnalyzeRequest;
      if (!parsed || typeof parsed !== "object" || !parsed.config || !parsed.loads) {
        setParamsMessage("Parameter tersimpan rusak dan tidak dimuat.");
        return;
      }
      setRequest(parsed);
      setParamsMessage("Parameter tersimpan dimuat. Tekan Jalankan analisis untuk menghitung ulang.");
    } catch {
      setParamsMessage("Parameter tersimpan tidak dapat dibaca.");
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
            {
              id: "cek-sni",
              label: "Cek awal kelengkapan SNI",
              swatch: "lahan",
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
      <div className="ws-panel">
        <p className="ws-panel-kicker">Antrean & parameter</p>
        <div className="report-actions">
          <button
            type="button"
            className="dexter-button-secondary"
            disabled={loading || !request}
            onClick={() => void handleRunQueue()}
          >
            Jalankan lewat antrean
          </button>
          <button
            type="button"
            className="dexter-button-tertiary"
            onClick={simpanParameter}
          >
            Simpan parameter di peramban
          </button>
          <button
            type="button"
            className="dexter-button-tertiary"
            onClick={muatParameter}
          >
            Muat parameter tersimpan
          </button>
        </div>
        {paramsMessage && (
          <p className="dexter-fieldset-note" role="status">
            {paramsMessage}
          </p>
        )}
      </div>
      <PrecheckPanel request={request} disabled={loading} />
    </>
  );

  const missingData = [
    "Data uji tanah (sondir/CPT, boring/SPT, muka air tanah) dan status bahaya dari sumber resmi.",
    "Kombinasi beban, faktor beban, dan parameter gempa resmi yang berlaku.",
    "Gaya dalam elemen (aksial, geser, momen, torsi) belum dihitung atau ditampilkan.",
    "Hasil analisis ini elastis linier tanpa P-Delta, plastisitas, atau beban terbagi.",
  ];
  if (request) {
    if (request.loads.gravity_per_floor_node <= 0) {
      missingData.unshift("Beban gravitasi per node lantai belum diisi.");
    }
    if (request.loads.lateral_top <= 0) {
      missingData.unshift("Beban lateral puncak belum diisi.");
    }
  }

  const canvas = (
    <>
      <AnalysisProcess phase={phase} requestReady={Boolean(request)} result={result} />
      {jobStatus && (
        <div className="job-status" role="status">
          <strong>Status antrean: {jobStatus.status}</strong>
          <span>{jobStatus.fase}</span>
          <small>{jobStatus.catatan}</small>
        </div>
      )}
      <LearningNote title="Cara membaca analisis rangka 3D">
        <p>
          Deformasi adalah perpindahan node akibat beban. Gambar terdeformasi
          diperbesar agar terlihat, bukan skala sebenarnya. Reaksi dasar adalah
          jumlah reaksi seluruh tumpuan. Gaya dalam elemen belum dihitung di
          Dexter.
        </p>
        <p>
          Istilah: <GlossaryTerm id="deformasi" />,{" "}
          <GlossaryTerm id="reaksi-tumpuan" />,{" "}
          <GlossaryTerm id="gaya-dalam" />.
        </p>
      </LearningNote>
      {result ? (
        <FrameViewer
          model={result.model}
          displacements={result.displacements}
          reactions={result.reactions}
          loads={analyzedLoads ?? undefined}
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

      <MissingDataPanel
        items={missingData}
        title="Data yang belum tersedia untuk desain"
        note="Tanpa data uji tanah, Dexter tidak menentukan jenis, dimensi, atau tulangan pondasi. Hasil analisis tetap perkiraan awal dan wajib diperiksa insinyur sipil."
      />

      {result && (
        <div className="ws-results">
          <ResultsPanel result={result} />
        </div>
      )}
    </div>
  );
}
