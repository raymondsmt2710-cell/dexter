import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";

import { getProject, postRab } from "../api";
import Alert from "../components/Alert";
import AssistantPanel from "../components/AssistantPanel";
import BudgetTimeline from "../components/BudgetTimeline";
import PageHeader from "../components/PageHeader";
import WorkspaceShell from "../components/WorkspaceShell";
import { LayerList, StageChecklist } from "../components/WorkspacePanels";
import { formatAngka, formatRupiah } from "../format";
import { parseNumericInput } from "../numeric";
import { emptyPriceRows, validatePriceRows, type PriceFormRow } from "../rabForm";
import type { RabOut } from "../types";
import { buildRabInsights, buildTimeline } from "../workspace";

export default function Rab() {
  const [params] = useSearchParams();
  const proyekParam = params.get("proyek");
  const [luas, setLuas] = useState("100");
  const [lantai, setLantai] = useState("1");
  const [proyekNama, setProyekNama] = useState<string | null>(null);
  const [pakaiContoh, setPakaiContoh] = useState(true);
  const [rows, setRows] = useState<PriceFormRow[]>(emptyPriceRows);
  const [priceErrors, setPriceErrors] = useState<Record<string, string>>({});
  const [result, setResult] = useState<RabOut | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [highlightedInsightId, setHighlightedInsightId] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    if (!proyekParam) {
      setProyekNama(null);
      setError(null);
      return;
    }
    const load = async () => {
      setError(null);
      try {
        const project = await getProject(proyekParam);
        if (!cancelled) {
          setLuas(String(project.luas_m2));
          setLantai(String(project.jumlah_lantai));
          setProyekNama(project.nama);
        }
      } catch {
        if (!cancelled) {
          setProyekNama(null);
          setError(
            "Proyek tidak ditemukan atau bukan milik Anda. Isi luas dan jumlah lantai secara manual.",
          );
        }
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, [proyekParam]);

  const updateRow = (index: number, patch: Partial<PriceFormRow>) => {
    setRows((prev) => prev.map((row, i) => (i === index ? { ...row, ...patch } : row)));
  };

  const handleSubmit = async () => {
    setError(null);
    setResult(null);
    setHighlightedInsightId(null);
    const luasParsed = parseNumericInput(luas, 0);
    if (!luasParsed.valid || luasParsed.value === null || luasParsed.value <= 0) {
      setError("Luas lantai harus angka lebih dari 0 m².");
      return;
    }
    const lantaiParsed = parseNumericInput(lantai, 0);
    if (
      !lantaiParsed.valid ||
      lantaiParsed.value === null ||
      lantaiParsed.value < 1 ||
      !Number.isInteger(lantaiParsed.value)
    ) {
      setError("Jumlah lantai harus bilangan bulat minimal 1.");
      return;
    }

    let prices = undefined as ReturnType<typeof validatePriceRows>["prices"] | undefined;
    if (!pakaiContoh) {
      const validation = validatePriceRows(rows);
      setPriceErrors(validation.errors);
      if (!validation.valid) {
        setError(
          "Lengkapi harga satuan beserta wilayah, sumber, dan tanggal (YYYY-MM-DD) yang valid.",
        );
        return;
      }
      prices = validation.prices;
    } else {
      setPriceErrors({});
    }

    setLoading(true);
    try {
      const data = await postRab({
        luas_m2: luasParsed.value,
        jumlah_lantai: lantaiParsed.value,
        ...(prices ? { prices } : {}),
      });
      setResult(data);
    } catch (caught) {
      setResult(null);
      setError(caught instanceof Error ? caught.message : "Gagal menyusun RAB.");
    } finally {
      setLoading(false);
    }
  };

  const timeline = buildTimeline("D");
  const insights = result ? buildRabInsights(result) : [];
  const hasContoh = result ? result.lines.some((line) => line.wilayah === "Contoh") : false;
  const activeHighlight = insights.find(
    (insight) => insight.id === highlightedInsightId,
  )?.highlight;
  const highlightedMaterials = new Set(
    activeHighlight?.kind === "rab" ? activeHighlight.materials : [],
  );
  const highlightedRowCount = result
    ? result.lines.filter((line) => highlightedMaterials.has(line.material)).length
    : 0;

  return (
    <div className="dexter-page dexter-page-wide">
      <PageHeader
        eyebrow="RAB"
        title="RAB perkiraan awal per daerah"
        lede="RAB disusun dari estimasi material dikali harga satuan. Setiap harga wajib punya wilayah, sumber, dan tanggal agar bisa ditelusuri. Semua angka adalah perkiraan awal, bukan penawaran harga."
        notes={
          proyekNama ? (
            <p className="dexter-disclaimer">
              Memakai data proyek <strong>{proyekNama}</strong>. Luas dan jumlah lantai
              dapat diubah di bawah.
            </p>
          ) : undefined
        }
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
            min={0}
            step={1}
            value={luas}
            onChange={(event) => setLuas(event.target.value)}
          />
        </label>
        <label>
          <span>Jumlah lantai</span>
          <input
            type="number"
            min={1}
            step={1}
            value={lantai}
            onChange={(event) => setLantai(event.target.value)}
          />
        </label>
        <label className="dexter-form-full dexter-checkbox">
          <input
            type="checkbox"
            checked={pakaiContoh}
            onChange={(event) => setPakaiContoh(event.target.checked)}
          />
          <span>
            Pakai dulu harga contoh bawaan (wilayah &quot;Contoh&quot;, tanggal
            2026-12-03) — wajib diganti dengan hasil survei Anda
          </span>
        </label>
      </form>

      {!pakaiContoh && (
        <section className="panel">
          <h2>Harga satuan per daerah</h2>
          <div className="dexter-table-wrap">
            <table className="dexter-table dexter-price-table">
              <caption className="sr-only">Harga satuan per daerah</caption>
              <thead>
                <tr>
                  <th>Material</th>
                  <th>Satuan</th>
                  <th>Wilayah</th>
                  <th>Harga (Rp)</th>
                  <th>Sumber</th>
                  <th>Tanggal (YYYY-MM-DD)</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row, index) => (
                  <tr key={row.material}>
                    <td>{row.material}</td>
                    <td>{row.satuan}</td>
                    <td>
                      <input
                        type="text"
                        aria-label={`Wilayah ${row.material}`}
                        aria-invalid={Boolean(priceErrors[`${index}.wilayah`])}
                        aria-describedby={
                          priceErrors[`${index}.wilayah`]
                            ? `rab-harga-${index}-wilayah-error`
                            : undefined
                        }
                        value={row.wilayah}
                        placeholder="mis. Kota Semarang"
                        onChange={(event) => updateRow(index, { wilayah: event.target.value })}
                      />
                      {priceErrors[`${index}.wilayah`] && (
                        <small
                          id={`rab-harga-${index}-wilayah-error`}
                          className="field-error"
                        >
                          {priceErrors[`${index}.wilayah`]}
                        </small>
                      )}
                    </td>
                    <td>
                      <input
                        type="number"
                        min={0}
                        step={1000}
                        aria-label={`Harga ${row.material}`}
                        aria-invalid={Boolean(priceErrors[`${index}.harga`])}
                        aria-describedby={
                          priceErrors[`${index}.harga`]
                            ? `rab-harga-${index}-harga-error`
                            : undefined
                        }
                        value={row.harga}
                        onChange={(event) => updateRow(index, { harga: event.target.value })}
                      />
                      {priceErrors[`${index}.harga`] && (
                        <small
                          id={`rab-harga-${index}-harga-error`}
                          className="field-error"
                        >
                          {priceErrors[`${index}.harga`]}
                        </small>
                      )}
                    </td>
                    <td>
                      <input
                        type="text"
                        aria-label={`Sumber ${row.material}`}
                        aria-invalid={Boolean(priceErrors[`${index}.sumber`])}
                        aria-describedby={
                          priceErrors[`${index}.sumber`]
                            ? `rab-harga-${index}-sumber-error`
                            : undefined
                        }
                        value={row.sumber}
                        placeholder="mis. Survei toko A"
                        onChange={(event) => updateRow(index, { sumber: event.target.value })}
                      />
                      {priceErrors[`${index}.sumber`] && (
                        <small
                          id={`rab-harga-${index}-sumber-error`}
                          className="field-error"
                        >
                          {priceErrors[`${index}.sumber`]}
                        </small>
                      )}
                    </td>
                    <td>
                      <input
                        type="text"
                        aria-label={`Tanggal ${row.material}`}
                        aria-invalid={Boolean(priceErrors[`${index}.tanggal`])}
                        aria-describedby={
                          priceErrors[`${index}.tanggal`]
                            ? `rab-harga-${index}-tanggal-error`
                            : undefined
                        }
                        value={row.tanggal}
                        placeholder="2026-12-20"
                        onChange={(event) => updateRow(index, { tanggal: event.target.value })}
                      />
                      {priceErrors[`${index}.tanggal`] && (
                        <small
                          id={`rab-harga-${index}-tanggal-error`}
                          className="field-error"
                        >
                          {priceErrors[`${index}.tanggal`]}
                        </small>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      <button type="button" className="dexter-button" disabled={loading} onClick={() => void handleSubmit()}>
        {loading ? "Menyusun…" : "Susun RAB"}
      </button>

      {result && (
        <div className="ws-results">
          <WorkspaceShell
            title="RAB perkiraan awal"
            kicker="Kanvas RAB"
            meta={`${result.lines.length} baris material · ${result.label}`}
            left={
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
                    {
                      id: "baris",
                      label: "Baris material & volume",
                      swatch: "biaya",
                      active: result.lines.length > 0,
                    },
                    {
                      id: "harga",
                      label: "Harga, wilayah, sumber, tanggal",
                      swatch: "struktur",
                      active: true,
                    },
                    {
                      id: "contoh",
                      label: "Peringatan harga contoh",
                      swatch: "catatan",
                      active: hasContoh,
                    },
                  ]}
                />
              </div>
            }
            canvas={
              <>
                <p className="dexter-disclaimer">
                  <strong>Perkiraan awal.</strong> {result.disclaimer}
                </p>
                {highlightedRowCount > 0 && (
                  <p className="ws-highlight-note" role="status">
                    Disorot dari asisten — {highlightedRowCount} baris material.
                  </p>
                )}
                <div className="dexter-table-wrap">
                  <table className="dexter-table">
                    <caption className="sr-only">Rincian RAB per material</caption>
                    <thead>
                      <tr>
                        <th>Material</th>
                        <th>Volume</th>
                        <th>Satuan</th>
                        <th>Harga</th>
                        <th>Subtotal</th>
                        <th>Wilayah</th>
                        <th>Sumber</th>
                        <th>Tanggal</th>
                        <th>Rumus</th>
                        <th>Asumsi</th>
                      </tr>
                    </thead>
                    <tbody>
                      {result.lines.map((line) => {
                        const disorot = highlightedMaterials.has(line.material);
                        return (
                        <tr
                          key={line.material}
                          className={disorot ? "is-highlighted" : undefined}
                        >
                          <td>
                            {disorot && <span className="ws-row-flag">Disorot</span>}
                            {line.material}
                          </td>
                          <td>{formatAngka(line.volume)}</td>
                          <td>{line.satuan}</td>
                          <td>{formatRupiah(line.harga)}</td>
                          <td>{formatRupiah(line.subtotal)}</td>
                          <td>{line.wilayah}</td>
                          <td>{line.sumber}</td>
                          <td>{line.tanggal}</td>
                          <td>{line.rumus}</td>
                          <td>{line.asumsi}</td>
                        </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </>
            }
            assistant={
              <AssistantPanel
                insights={insights}
                heading="Temuan RAB"
                highlightedInsightId={highlightedInsightId}
                onHighlightInsight={(insight) =>
                  setHighlightedInsightId(insight ? insight.id : null)
                }
                emptyMessage="Belum ada baris RAB untuk dirangkum."
              />
            }
            bottom={
              <BudgetTimeline
                budget={{
                  value: result.total,
                  label: `Total RAB (${result.label})`,
                  note: "Perkiraan awal — bukan penawaran harga.",
                  source: `${result.lines.length} baris material · wilayah & sumber tercantum per baris`,
                }}
                timeline={timeline}
                links={
                  proyekParam
                    ? [
                        {
                          to: `/laporan?proyek=${encodeURIComponent(proyekParam)}`,
                          label: "Buka laporan proyek",
                        },
                        { to: "/rekomendasi", label: "Bandingkan opsi" },
                      ]
                    : [{ to: "/rekomendasi", label: "Bandingkan opsi" }]
                }
              />
            }
          />
        </div>
      )}
    </div>
  );
}
