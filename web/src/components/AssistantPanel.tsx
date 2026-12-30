import { useState } from "react";

import { describeApiError, postAssistantTanya } from "../api";
import { formatRupiah } from "../format";
import type { TanyaOut } from "../types";
import type { Insight, Suggestion } from "../workspace";

export type Decision = "diterapkan" | "ditolak";

interface AssistantPanelProps {
  suggestions?: Suggestion[];
  insights?: Insight[];
  emptyMessage?: string;
  heading?: string;
  highlightedSuggestionId?: string | null;
  onHighlightSuggestion?: (id: string | null) => void;
  highlightedNode?: number | null;
  onHighlightNode?: (node: number | null) => void;
  highlightedInsightId?: string | null;
  onHighlightInsight?: (insight: Insight | null) => void;
  onApply?: (suggestion: Suggestion) => void;
  onReject?: (suggestion: Suggestion) => void;
  decisions?: Record<string, Decision>;
  onDecisionChange?: (suggestion: Suggestion, decision: Decision | null) => void;
  /** Catatan status penyimpanan keputusan; bila diisi menggantikan catatan lokal. */
  persistenceNote?: string;
}

function labelSorot(highlight: NonNullable<Insight["highlight"]>): string {
  switch (highlight.kind) {
    case "lahan":
      return "Sorot lahan di denah";
    case "peta":
      return "Sorot lokasi di peta";
    case "rab":
      return `Sorot ${highlight.materials.length} baris di tabel RAB`;
  }
}

function DaftarTeks({ judul, isi }: { judul: string; isi: string[] }) {
  if (isi.length === 0) {
    return null;
  }
  return (
    <div className="ws-suggestion-list-block">
      <p className="ws-suggestion-list-label">{judul}</p>
      <ul className="ws-suggestion-bullets">
        {isi.map((item, index) => (
          <li key={`${index}-${item}`}>{item}</li>
        ))}
      </ul>
    </div>
  );
}

/**
 * Panel asisten: hanya merangkum data nyata yang diberikan (usulan & temuan).
 * Keputusan Terapkan/Tolak bersifat lokal untuk tampilan, belum disimpan ke server.
 */
export default function AssistantPanel({
  suggestions = [],
  insights = [],
  emptyMessage = "Belum ada data untuk dirangkum. Lengkapi data di kanvas lalu jalankan perhitungan.",
  heading = "Ringkasan & usulan",
  highlightedSuggestionId,
  onHighlightSuggestion,
  highlightedNode,
  onHighlightNode,
  highlightedInsightId,
  onHighlightInsight,
  onApply,
  onReject,
  decisions,
  onDecisionChange,
  persistenceNote,
}: AssistantPanelProps) {
  const [internalDecisions, setInternalDecisions] = useState<Record<string, Decision>>({});
  const [localHighlight, setLocalHighlight] = useState<string | null>(null);
  const [localInsightHighlight, setLocalInsightHighlight] = useState<string | null>(null);
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<TanyaOut | null>(null);
  const [asking, setAsking] = useState(false);
  const [askError, setAskError] = useState<string | null>(null);
  const decisionMap = decisions ?? internalDecisions;
  const decisionNote = persistenceNote ?? "belum disimpan ke server.";

  const highlightedId =
    highlightedSuggestionId !== undefined ? highlightedSuggestionId : localHighlight;
  const activeInsightId =
    highlightedInsightId !== undefined ? highlightedInsightId : localInsightHighlight;

  const sorotTemuan = (insight: Insight) => {
    const next = activeInsightId === insight.id ? null : insight.id;
    setLocalInsightHighlight(next);
    onHighlightInsight?.(next ? insight : null);
  };

  const putuskan = (suggestion: Suggestion, decision: Decision) => {
    const current = decisionMap[suggestion.id];
    const next = current === decision ? null : decision;
    if (decisions === undefined) {
      setInternalDecisions((prev) => {
        const salinan = { ...prev };
        if (next) {
          salinan[suggestion.id] = next;
        } else {
          delete salinan[suggestion.id];
        }
        return salinan;
      });
    }
    onDecisionChange?.(suggestion, next);
    if (next === "diterapkan") {
      onApply?.(suggestion);
    } else if (next === "ditolak") {
      onReject?.(suggestion);
    }
  };

  const sorot = (suggestion: Suggestion) => {
    const next = highlightedId === suggestion.id ? null : suggestion.id;
    setLocalHighlight(next);
    onHighlightSuggestion?.(next);
  };

  const tanya = async () => {
    const pertanyaan = question.trim();
    if (!pertanyaan) {
      setAskError("Tulis pertanyaan singkat terlebih dahulu.");
      return;
    }
    setAskError(null);
    setAnswer(null);
    setAsking(true);
    try {
      setAnswer(await postAssistantTanya({ pertanyaan }));
    } catch (caught) {
      setAskError(describeApiError(caught));
    } finally {
      setAsking(false);
    }
  };

  const kosong = suggestions.length === 0 && insights.length === 0;

  return (
    <div className="ws-panel">
      <div className="ws-panel-heading">
        <div>
          <p className="ws-panel-kicker">Asisten</p>
          <h2>{heading}</h2>
        </div>
      </div>

      {kosong && <p className="ws-empty">{emptyMessage}</p>}

      {suggestions.length > 0 && (
        <section className="ws-assistant-section" aria-label="Usulan sebelum dan sesudah">
          <h3>Usulan sebelum &amp; sesudah</h3>
          <ol className="ws-suggestion-list">
            {suggestions.map((suggestion) => {
              const decision = decisionMap[suggestion.id];
              const isHighlighted = highlightedId === suggestion.id;
              const tandaNaik = suggestion.selisihBiaya > 0 ? "+" : "";
              const labelArah =
                suggestion.arah === "naik"
                  ? "naik"
                  : suggestion.arah === "turun"
                    ? "turun"
                    : "sama";
              return (
                <li key={suggestion.id}>
                  <article
                    className={`ws-suggestion${isHighlighted ? " is-highlighted" : ""}`}
                    data-suggestion-id={suggestion.id}
                  >
                    <h4>{suggestion.judul}</h4>

                    <div className="ws-suggestion-compare">
                      <div className="ws-suggestion-side">
                        <strong>Sebelum</strong>
                        <span>{suggestion.sebelum.judul}</span>
                        <span>{formatRupiah(suggestion.sebelum.biaya)}</span>
                      </div>
                      <span className="ws-suggestion-arrow" aria-hidden="true">
                        →
                      </span>
                      <div className="ws-suggestion-side">
                        <strong>Sesudah</strong>
                        <span>{suggestion.sesudah.judul}</span>
                        <span>{formatRupiah(suggestion.sesudah.biaya)}</span>
                      </div>
                    </div>

                    <span
                      className={`ws-suggestion-delta${
                        suggestion.arah === "naik"
                          ? " is-up"
                          : suggestion.arah === "turun"
                            ? " is-down"
                            : ""
                      }`}
                    >
                      Selisih biaya {tandaNaik}
                      {formatRupiah(suggestion.selisihBiaya)} ({labelArah})
                    </span>

                    {suggestion.alasan.length > 0 && (
                      <p className="ws-suggestion-detail">{suggestion.alasan.join(" ")}</p>
                    )}

                    <dl className="ws-suggestion-meta">
                      <dt>Keyakinan</dt>
                      <dd>
                        {suggestion.keyakinan}
                        {suggestion.alasanKeyakinan ? ` — ${suggestion.alasanKeyakinan}` : ""}
                      </dd>
                      <dt>Data kurang</dt>
                      <dd>
                        {suggestion.dataHilang.length > 0
                          ? suggestion.dataHilang.join(", ")
                          : "tidak ada yang dicatat"}
                      </dd>
                      <dt>Sumber</dt>
                      <dd>{suggestion.sumber.join(" · ")}</dd>
                    </dl>

                    {(suggestion.kelebihan.length > 0 ||
                      suggestion.risiko.length > 0) && (
                      <details className="ws-suggestion-more">
                        <summary>Kelebihan &amp; risiko</summary>
                        <DaftarTeks judul="Kelebihan" isi={suggestion.kelebihan} />
                        <DaftarTeks judul="Risiko" isi={suggestion.risiko} />
                      </details>
                    )}

                    <div className="ws-suggestion-actions">
                      <button
                        type="button"
                        className="dexter-button"
                        aria-pressed={decision === "diterapkan"}
                        onClick={() => putuskan(suggestion, "diterapkan")}
                      >
                        Terapkan
                      </button>
                      <button
                        type="button"
                        className="dexter-button dexter-button-secondary"
                        aria-pressed={decision === "ditolak"}
                        onClick={() => putuskan(suggestion, "ditolak")}
                      >
                        Tolak
                      </button>
                      <button
                        type="button"
                        className="dexter-button-tertiary"
                        aria-pressed={isHighlighted}
                        onClick={() => sorot(suggestion)}
                      >
                        Sorot di kanvas
                      </button>
                    </div>

                    {decision && (
                      <p className="ws-suggestion-state" role="status">
                        {decision === "diterapkan" ? "Diterapkan" : "Ditolak"} —{" "}
                        {decisionNote}
                      </p>
                    )}
                  </article>
                </li>
              );
            })}
          </ol>
        </section>
      )}

      {insights.length > 0 && (
        <section className="ws-assistant-section" aria-label="Temuan data">
          <h3>Temuan data</h3>
          <ul className="ws-insight-list">
            {insights.map((insight) => {
              const highlight = insight.highlight;
              const insightActive =
                highlight !== undefined && activeInsightId === insight.id;
              const nodeActive =
                insight.highlightNode != null && highlightedNode === insight.highlightNode;
              const tombolTemuan =
                highlight !== undefined &&
                onHighlightInsight !== undefined &&
                (highlight.kind !== "rab" || highlight.materials.length > 0);
              return (
                <li key={insight.id}>
                  <article
                    className={`ws-insight${insightActive || nodeActive ? " is-highlighted" : ""}`}
                    data-tone={insight.tone}
                  >
                    <h4>{insight.judul}</h4>
                    <p>{insight.isi}</p>
                    <span className="ws-insight-sumber">Sumber: {insight.sumber}</span>
                    {insight.highlightNode != null && onHighlightNode && (
                      <button
                        type="button"
                        className="dexter-button-tertiary"
                        aria-pressed={nodeActive}
                        onClick={() =>
                          onHighlightNode(nodeActive ? null : (insight.highlightNode ?? null))
                        }
                      >
                        Sorot node {insight.highlightNode} di kanvas
                      </button>
                    )}
                    {tombolTemuan && highlight && (
                      <button
                        type="button"
                        className="dexter-button-tertiary"
                        aria-pressed={insightActive}
                        onClick={() => sorotTemuan(insight)}
                      >
                        {labelSorot(highlight)}
                      </button>
                    )}
                  </article>
                </li>
              );
            })}
          </ul>
        </section>
      )}

      <p className="ws-assistant-note">
        Asisten merangkum data perhitungan yang tersedia. Pilihan Terapkan/Tolak{" "}
        {persistenceNote
          ? persistenceNote
          : "hanya status tampilan dan belum disimpan ke server."}
      </p>

      <section className="assistant-ask" aria-label="Tanya asisten aturan">
        <h3>Tanya asisten (berbasis aturan, bersitasi)</h3>
        <label>
          <span>Pertanyaan singkat</span>
          <input
            type="text"
            value={question}
            maxLength={500}
            placeholder="mis. apa itu eskalasi harga?"
            onChange={(event) => setQuestion(event.target.value)}
          />
        </label>
        <button
          type="button"
          className="dexter-button-secondary"
          disabled={asking}
          onClick={() => void tanya()}
        >
          {asking ? "Mencari jawaban…" : "Tanya asisten"}
        </button>
        {askError && (
          <p className="field-error" role="alert">
            {askError}
          </p>
        )}
        {answer && (
          <div className="assistant-answer" role="status">
            <p className="eyebrow">Topik: {answer.topik}</p>
            <p>{answer.jawaban}</p>
            <p className="dexter-fieldset-note">
              <strong>{answer.label}.</strong> {answer.batasan}
            </p>
            {answer.sitasi.length > 0 && (
              <ul className="assistant-citations">
                {answer.sitasi.map((sitasi) => (
                  <li key={sitasi.id}>
                    <a
                      href={`/glosarium?istilah=${encodeURIComponent(sitasi.id)}`}
                    >
                      {sitasi.judul}
                    </a>{" "}
                    — {sitasi.catatan}
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}
      </section>

      <p className="ws-assistant-note">
        Istilah terkait:{" "}
        <a href="/glosarium?istilah=rab">RAB</a>,{" "}
        <a href="/glosarium?istilah=rentang-rab">rentang RAB</a>,{" "}
        <a href="/glosarium?istilah=eskalasi">eskalasi harga</a>,{" "}
        <a href="/glosarium?istilah=sni">SNI</a>,{" "}
        <a href="/glosarium?istilah=reaksi-tumpuan">reaksi tumpuan</a>,{" "}
        <a href="/glosarium?istilah=gaya-dalam">gaya dalam</a>.
      </p>
    </div>
  );
}
