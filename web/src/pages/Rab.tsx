import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";

import {
  describeApiError,
  getHargaHistory,
  getHargaHistoryDetail,
  getProject,
  postImportHarga,
  postRab,
  postRabSensitivitas,
  postRabSkenario,
} from "../api";
import { useAuth } from "../auth";
import Alert from "../components/Alert";
import AssistantPanel from "../components/AssistantPanel";
import BudgetTimeline from "../components/BudgetTimeline";
import PageHeader from "../components/PageHeader";
import WorkspaceShell from "../components/WorkspaceShell";
import { LayerList, StageChecklist } from "../components/WorkspacePanels";
import { readImportFile } from "../fileImport";
import { formatAngka, formatRupiah } from "../format";
import { parseNumericInput } from "../numeric";
import { mapImportedPricesToRows, parseNumberList } from "../rabExtras";
import { emptyPriceRows, validatePriceRows, type PriceFormRow } from "../rabForm";
import type {
  BatchHargaDetailOut,
  BatchHargaOut,
  ImporHargaOut,
  RabOut,
  RabSensitivitasOut,
  RabSkenarioOut,
} from "../types";
import { buildRabInsights, buildTimeline } from "../workspace";

export default function Rab() {
  const [params] = useSearchParams();
  const proyekParam = params.get("proyek");
  const { user } = useAuth();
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
  const [variasi, setVariasi] = useState("10");
  const [tanggalRencana, setTanggalRencana] = useState("");
  const [eskalasi, setEskalasi] = useState("0");

  const [importResult, setImportResult] = useState<ImporHargaOut | null>(null);
  const [importError, setImportError] = useState<string | null>(null);
  const [importing, setImporting] = useState(false);
  const [batches, setBatches] = useState<BatchHargaOut[]>([]);
  const [batchDetail, setBatchDetail] = useState<BatchHargaDetailOut | null>(null);
  const [historyMessage, setHistoryMessage] = useState<string | null>(null);

  const [skenario, setSkenario] = useState<
    { nama: string; variasi: string; tanggal: string; eskalasi: string }[]
  >([
    { nama: "Dasar", variasi: "10", tanggal: "", eskalasi: "0" },
    { nama: "Pesimis", variasi: "20", tanggal: "", eskalasi: "5" },
  ]);
  const [skenarioResult, setSkenarioResult] = useState<RabSkenarioOut | null>(null);
  const [skenarioError, setSkenarioError] = useState<string | null>(null);
  const [skenarioLoading, setSkenarioLoading] = useState(false);
  const [variasiList, setVariasiList] = useState("0, 5, 10, 20");
  const [eskalasiList, setEskalasiList] = useState("0, 5, 10");
  const [sensitivitasResult, setSensitivitasResult] =
    useState<RabSensitivitasOut | null>(null);
  const [sensitivitasError, setSensitivitasError] = useState<string | null>(null);
  const [sensitivitasLoading, setSensitivitasLoading] = useState(false);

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

  const parseAsumsi = (): {
    variasi_persen?: number;
    tanggal_rencana?: string | null;
    eskalasi_tahunan_persen?: number;
  } | null => {
    const parsedVariasi = parseNumericInput(variasi, 0);
    if (
      !parsedVariasi.valid ||
      parsedVariasi.value === null ||
      parsedVariasi.value < 0 ||
      parsedVariasi.value > 50
    ) {
      setError("Variasi harga harus angka 0–50%.");
      return null;
    }
    const parsedEskalasi = parseNumericInput(eskalasi, 0);
    if (
      !parsedEskalasi.valid ||
      parsedEskalasi.value === null ||
      parsedEskalasi.value < 0 ||
      parsedEskalasi.value > 100
    ) {
      setError("Eskalasi tahunan harus angka 0–100%.");
      return null;
    }
    const tanggal = tanggalRencana.trim();
    if (tanggal && !/^\d{4}-\d{2}-\d{2}$/.test(tanggal)) {
      setError("Tanggal rencana harus berformat YYYY-MM-DD.");
      return null;
    }
    return {
      variasi_persen: parsedVariasi.value,
      ...(tanggal ? { tanggal_rencana: tanggal } : {}),
      eskalasi_tahunan_persen: parsedEskalasi.value,
    };
  };

  const baseRequest = () => {
    const luasParsed = parseNumericInput(luas, 0);
    if (!luasParsed.valid || luasParsed.value === null || luasParsed.value <= 0) {
      setError("Luas lantai harus angka lebih dari 0 m².");
      return null;
    }
    const lantaiParsed = parseNumericInput(lantai, 0);
    if (
      !lantaiParsed.valid ||
      lantaiParsed.value === null ||
      lantaiParsed.value < 1 ||
      !Number.isInteger(lantaiParsed.value)
    ) {
      setError("Jumlah lantai harus bilangan bulat minimal 1.");
      return null;
    }
    return { luas_m2: luasParsed.value, jumlah_lantai: lantaiParsed.value };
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

    const asumsi = parseAsumsi();
    if (!asumsi) {
      return;
    }

    setLoading(true);
    try {
      const data = await postRab({
        luas_m2: luasParsed.value,
        jumlah_lantai: lantaiParsed.value,
        ...(prices ? { prices } : {}),
        ...asumsi,
      });
      setResult(data);
    } catch (caught) {
      setResult(null);
      setError(caught instanceof Error ? caught.message : "Gagal menyusun RAB.");
    } finally {
      setLoading(false);
    }
  };

  const handleImportHarga = async (file: File) => {
    setImportError(null);
    setImporting(true);
    try {
      const payload = await readImportFile(file);
      const data = await postImportHarga(payload);
      setImportResult(data);
      if (data.harga.length > 0) {
        const mapped = mapImportedPricesToRows(rows, data.harga);
        setRows(mapped.rows);
        setPakaiContoh(false);
        setPriceErrors({});
        setHistoryMessage(
          `Harga diimpor: ${mapped.cocok.length} material terpetakan` +
            (mapped.tidakCocok.length > 0
              ? `, ${mapped.tidakCocok.length} material tidak dikenali (${mapped.tidakCocok.join(", ")}).`
              : "."),
        );
      }
      if (user) {
        setBatches(await getHargaHistory().catch(() => []));
      }
    } catch (caught) {
      setImportResult(null);
      setImportError(describeApiError(caught));
    } finally {
      setImporting(false);
    }
  };

  const muatRiwayat = async () => {
    setImportError(null);
    try {
      setBatches(await getHargaHistory());
      setHistoryMessage("Riwayat impor harga dimuat.");
    } catch (caught) {
      setHistoryMessage(describeApiError(caught));
    }
  };

  const pakaiBatch = async (batchId: number) => {
    setImportError(null);
    try {
      const detail = await getHargaHistoryDetail(batchId);
      setBatchDetail(detail);
      const mapped = mapImportedPricesToRows(rows, detail.harga);
      setRows(mapped.rows);
      setPakaiContoh(false);
      setPriceErrors({});
      setHistoryMessage(
        `Batch #${detail.id} dipakai: ${mapped.cocok.length} material terpetakan.`,
      );
    } catch (caught) {
      setImportError(describeApiError(caught));
    }
  };

  const bandingkanSkenario = async () => {
    setSkenarioError(null);
    setSkenarioResult(null);
    const base = baseRequest();
    if (!base) {
      return;
    }
    const asumsiDasar = parseAsumsi();
    if (!asumsiDasar) {
      return;
    }
    const parsedSkenario = [];
    for (const item of skenario) {
      const nama = item.nama.trim();
      if (!nama) {
        setSkenarioError("Nama setiap skenario wajib diisi.");
        return;
      }
      const v = parseNumericInput(item.variasi, 0);
      if (!v.valid || v.value === null || v.value < 0 || v.value > 50) {
        setSkenarioError(`Variasi skenario "${nama}" harus 0–50%.`);
        return;
      }
      const e = parseNumericInput(item.eskalasi, 0);
      if (!e.valid || e.value === null || e.value < 0 || e.value > 100) {
        setSkenarioError(`Eskalasi skenario "${nama}" harus 0–100%.`);
        return;
      }
      const tg = item.tanggal.trim();
      if (tg && !/^\d{4}-\d{2}-\d{2}$/.test(tg)) {
        setSkenarioError(`Tanggal skenario "${nama}" harus YYYY-MM-DD.`);
        return;
      }
      parsedSkenario.push({
        nama,
        variasi_persen: v.value,
        ...(tg ? { tanggal_rencana: tg } : {}),
        eskalasi_tahunan_persen: e.value,
      });
    }
    let prices = undefined as ReturnType<typeof validatePriceRows>["prices"] | undefined;
    if (!pakaiContoh) {
      const validation = validatePriceRows(rows);
      setPriceErrors(validation.errors);
      if (!validation.valid) {
        setSkenarioError("Lengkapi harga satuan sebelum membandingkan skenario.");
        return;
      }
      prices = validation.prices;
    }
    setSkenarioLoading(true);
    try {
      setSkenarioResult(
        await postRabSkenario({
          ...base,
          ...asumsiDasar,
          ...(prices ? { prices } : {}),
          skenario: parsedSkenario,
        }),
      );
    } catch (caught) {
      setSkenarioError(describeApiError(caught));
    } finally {
      setSkenarioLoading(false);
    }
  };

  const hitungSensitivitas = async () => {
    setSensitivitasError(null);
    setSensitivitasResult(null);
    const base = baseRequest();
    if (!base) {
      return;
    }
    const asumsiDasar = parseAsumsi();
    if (!asumsiDasar) {
      return;
    }
    const vlist = parseNumberList(variasiList);
    if (vlist.error) {
      setSensitivitasError(`Daftar variasi: ${vlist.error}`);
      return;
    }
    const elist = parseNumberList(eskalasiList);
    if (elist.error) {
      setSensitivitasError(`Daftar eskalasi: ${elist.error}`);
      return;
    }
    let prices = undefined as ReturnType<typeof validatePriceRows>["prices"] | undefined;
    if (!pakaiContoh) {
      const validation = validatePriceRows(rows);
      setPriceErrors(validation.errors);
      if (!validation.valid) {
        setSensitivitasError("Lengkapi harga satuan sebelum menghitung sensitivitas.");
        return;
      }
      prices = validation.prices;
    }
    setSensitivitasLoading(true);
    try {
      setSensitivitasResult(
        await postRabSensitivitas({
          ...base,
          ...asumsiDasar,
          ...(prices ? { prices } : {}),
          variasi_persen_list: vlist.values,
          eskalasi_tahunan_persen_list: elist.values,
        }),
      );
    } catch (caught) {
      setSensitivitasError(describeApiError(caught));
    } finally {
      setSensitivitasLoading(false);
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
        <label>
          <span>Variasi harga asumsi (%)</span>
          <input
            type="number"
            min={0}
            max={50}
            step={1}
            value={variasi}
            onChange={(event) => setVariasi(event.target.value)}
          />
        </label>
        <label>
          <span>Tanggal rencana (opsional)</span>
          <input
            type="text"
            placeholder="YYYY-MM-DD"
            value={tanggalRencana}
            onChange={(event) => setTanggalRencana(event.target.value)}
          />
        </label>
        <label>
          <span>Eskalasi harga tahunan (%)</span>
          <input
            type="number"
            min={0}
            max={100}
            step={0.5}
            value={eskalasi}
            onChange={(event) => setEskalasi(event.target.value)}
          />
        </label>
        <p className="dexter-form-full dexter-fieldset-note">
          Variasi harga adalah asumsi pengguna untuk rentang perkiraan awal,
          bukan interval kepercayaan statistik. Eskalasi memakai bunga majemuk
          (1 + r)^(hari / 365,25) dan hanya berlaku bila tanggal rencana diisi.
        </p>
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

      <section className="panel" aria-label="Impor harga satuan daerah">
        <h2>Impor harga satuan daerah (CSV / Excel)</h2>
        <p className="dexter-fieldset-note">
          Kolom wajib: material, satuan, wilayah, harga, sumber, tanggal
          (YYYY-MM-DD). Setiap baris wajib punya wilayah, sumber, dan tanggal
          yang dapat ditelusuri. Baris tidak valid ditolak, bukan dikarang.
        </p>
        <div className="file-import-box">
          <label>
            <span>Berkas harga (.csv atau .xlsx, maks. 2 MB)</span>
            <input
              type="file"
              accept=".csv,.xlsx"
              disabled={importing}
              onChange={(event) => {
                const file = event.target.files?.[0];
                if (file) {
                  void handleImportHarga(file);
                }
                event.target.value = "";
              }}
            />
          </label>
          {importing && <p role="status">Memvalidasi berkas harga…</p>}
          {importError && <Alert title="Impor harga gagal">{importError}</Alert>}
        </div>
        {importResult && (
          <div style={{ marginTop: "0.75rem" }}>
            <p className="dexter-fieldset-note" role="status">
              {importResult.jumlah_valid} dari {importResult.jumlah_baris} baris
              valid. {importResult.catatan}
            </p>
            {importResult.peringatan.length > 0 && (
              <ul className="dexter-list">
                {importResult.peringatan.map((item) => (
                  <li key={item} className="dexter-list-item">
                    {item}
                  </li>
                ))}
              </ul>
            )}
            {importResult.ditolak.length > 0 && (
              <div className="dexter-table-wrap">
                <table className="dexter-table">
                  <caption>Baris harga yang ditolak</caption>
                  <thead>
                    <tr>
                      <th>Baris</th>
                      <th>Alasan</th>
                    </tr>
                  </thead>
                  <tbody>
                    {importResult.ditolak.map((item) => (
                      <tr key={`${item.baris}-${item.alasan}`}>
                        <td>{item.baris}</td>
                        <td>{item.alasan}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}
        {user && (
          <div style={{ marginTop: "0.75rem" }}>
            <div className="report-actions">
              <button
                type="button"
                className="dexter-button-secondary"
                onClick={() => void muatRiwayat()}
              >
                Muat riwayat impor
              </button>
            </div>
            {historyMessage && (
              <p className="dexter-fieldset-note" role="status">
                {historyMessage}
              </p>
            )}
            {batches.length > 0 && (
              <ul className="revision-list">
                {batches.map((batch) => (
                  <li key={batch.id} className="revision-item">
                    <div>
                      <strong>Batch #{batch.id}</strong> — {batch.nama_berkas || "tanpa nama"}
                      <br />
                      <small>
                        {batch.jumlah_baris} baris · {batch.jumlah_ditolak} ditolak ·{" "}
                        {new Date(batch.dibuat_pada).toLocaleString("id-ID")}
                      </small>
                    </div>
                    <button
                      type="button"
                      className="dexter-button-secondary"
                      onClick={() => void pakaiBatch(batch.id)}
                    >
                      Pakai harga batch ini
                    </button>
                  </li>
                ))}
              </ul>
            )}
            {batchDetail && (
              <p className="dexter-fieldset-note">
                Batch #{batchDetail.id} berisi {batchDetail.harga.length} harga tervalidasi.
              </p>
            )}
          </div>
        )}
      </section>

      <button type="button" className="dexter-button" disabled={loading} onClick={() => void handleSubmit()}>
        {loading ? "Menyusun…" : "Susun RAB"}
      </button>

      {result && (result.rentang || result.eskalasi || (result.peringatan && result.peringatan.length > 0)) && (
        <section className="panel" aria-label="Rentang dan peringatan RAB">
          <h2>Rentang, eskalasi, dan peringatan</h2>
          {result.peringatan && result.peringatan.length > 0 && (
            <ul className="dexter-list">
              {result.peringatan.map((item) => (
                <li key={item} className="dexter-list-item">
                  {item}
                </li>
              ))}
            </ul>
          )}
          {result.rentang && (
            <>
              <p className="dexter-fieldset-note">
                Rentang asumsi variasi ±{formatAngka(result.rentang.variasi_persen, 1)}%:{" "}
                <strong>{formatRupiah(result.rentang.total_min)}</strong> sampai{" "}
                <strong>{formatRupiah(result.rentang.total_maks)}</strong> (titik tengah{" "}
                {formatRupiah(result.rentang.total)}).
              </p>
              <div className="dexter-table-wrap">
                <table className="dexter-table">
                  <caption>Rentang subtotal per material</caption>
                  <thead>
                    <tr>
                      <th>Material</th>
                      <th>Minimum</th>
                      <th>Subtotal</th>
                      <th>Maksimum</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.rentang.baris.map((baris) => (
                      <tr key={baris.material}>
                        <td>{baris.material}</td>
                        <td>{formatRupiah(baris.subtotal_min)}</td>
                        <td>{formatRupiah(baris.subtotal)}</td>
                        <td>{formatRupiah(baris.subtotal_maks)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="dexter-fieldset-note">{result.rentang.asumsi}</p>
            </>
          )}
          {result.eskalasi && (
            <p className="dexter-fieldset-note">
              Eskalasi tahunan {formatAngka(result.eskalasi.eskalasi_tahunan_persen, 1)}%:{" "}
              {result.eskalasi.diterapkan
                ? `faktor ${formatAngka(result.eskalasi.faktor_min, 4)}–${formatAngka(result.eskalasi.faktor_maks, 4)} selama maksimum ${result.eskalasi.durasi_hari_maks} hari.`
                : "belum diterapkan karena tanggal rencana tidak diisi atau laju 0%."}{" "}
              {result.eskalasi.asumsi}
            </p>
          )}
        </section>
      )}

      <section className="panel" aria-label="Skenario dan sensitivitas RAB">
        <h2>Bandingkan skenario RAB</h2>
        <p className="dexter-fieldset-note">
          Setiap skenario memakai luas, lantai, dan harga yang sama; yang berbeda
          hanya asumsi variasi, tanggal rencana, dan eskalasi. Semua tetap
          perkiraan awal pengguna, bukan ramalan harga.
        </p>
        <div className="dexter-table-wrap">
          <table className="dexter-table">
            <thead>
              <tr>
                <th>Nama skenario</th>
                <th>Variasi (%)</th>
                <th>Tanggal rencana</th>
                <th>Eskalasi tahunan (%)</th>
                <th>Aksi</th>
              </tr>
            </thead>
            <tbody>
              {skenario.map((item, index) => (
                <tr key={index}>
                  <td>
                    <input
                      type="text"
                      aria-label={`Nama skenario ${index + 1}`}
                      value={item.nama}
                      onChange={(event) =>
                        setSkenario((prev) =>
                          prev.map((row, i) =>
                            i === index ? { ...row, nama: event.target.value } : row,
                          ),
                        )
                      }
                    />
                  </td>
                  <td>
                    <input
                      type="number"
                      min={0}
                      max={50}
                      aria-label={`Variasi skenario ${index + 1}`}
                      value={item.variasi}
                      onChange={(event) =>
                        setSkenario((prev) =>
                          prev.map((row, i) =>
                            i === index ? { ...row, variasi: event.target.value } : row,
                          ),
                        )
                      }
                    />
                  </td>
                  <td>
                    <input
                      type="text"
                      placeholder="YYYY-MM-DD"
                      aria-label={`Tanggal skenario ${index + 1}`}
                      value={item.tanggal}
                      onChange={(event) =>
                        setSkenario((prev) =>
                          prev.map((row, i) =>
                            i === index ? { ...row, tanggal: event.target.value } : row,
                          ),
                        )
                      }
                    />
                  </td>
                  <td>
                    <input
                      type="number"
                      min={0}
                      max={100}
                      aria-label={`Eskalasi skenario ${index + 1}`}
                      value={item.eskalasi}
                      onChange={(event) =>
                        setSkenario((prev) =>
                          prev.map((row, i) =>
                            i === index ? { ...row, eskalasi: event.target.value } : row,
                          ),
                        )
                      }
                    />
                  </td>
                  <td>
                    <button
                      type="button"
                      className="dexter-button-tertiary"
                      onClick={() =>
                        setSkenario((prev) => prev.filter((_, i) => i !== index))
                      }
                    >
                      Hapus
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="report-actions">
          <button
            type="button"
            className="dexter-button-secondary"
            disabled={skenario.length >= 10}
            onClick={() =>
              setSkenario((prev) => [
                ...prev,
                { nama: `Skenario ${prev.length + 1}`, variasi: "10", tanggal: "", eskalasi: "0" },
              ])
            }
          >
            Tambah skenario
          </button>
          <button
            type="button"
            className="dexter-button-secondary"
            disabled={skenarioLoading}
            onClick={() => void bandingkanSkenario()}
          >
            {skenarioLoading ? "Menghitung…" : "Bandingkan skenario"}
          </button>
        </div>
        {skenarioError && <Alert title="Skenario gagal">{skenarioError}</Alert>}
        {skenarioResult && (
          <div style={{ marginTop: "0.75rem" }}>
            <p className="dexter-fieldset-note">{skenarioResult.catatan}</p>
            <div className="dexter-table-wrap">
              <table className="dexter-table">
                <caption>Hasil perbandingan skenario RAB</caption>
                <thead>
                  <tr>
                    <th>Skenario</th>
                    <th>Total</th>
                    <th>Minimum</th>
                    <th>Maksimum</th>
                    <th>Eskalasi</th>
                    <th>Peringatan</th>
                  </tr>
                </thead>
                <tbody>
                  {skenarioResult.skenario.map((item, index) => (
                    <tr key={`${item.nama}-${index}`}>
                      <td>{item.nama}</td>
                      <td>{formatRupiah(item.total)}</td>
                      <td>{formatRupiah(item.rentang.total_min)}</td>
                      <td>{formatRupiah(item.rentang.total_maks)}</td>
                      <td>
                        {item.eskalasi.diterapkan
                          ? `faktor ${formatAngka(item.eskalasi.faktor_min, 4)}–${formatAngka(item.eskalasi.faktor_maks, 4)}`
                          : "tidak berlaku"}
                      </td>
                      <td>{item.peringatan.length > 0 ? item.peringatan.join(" ") : "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        <h2 style={{ marginTop: "1.25rem" }}>Matriks sensitivitas</h2>
        <div className="inline-fields">
          <label>
            <span>Daftar variasi (%) dipisah koma</span>
            <input
              type="text"
              value={variasiList}
              onChange={(event) => setVariasiList(event.target.value)}
            />
          </label>
          <label>
            <span>Daftar eskalasi tahunan (%) dipisah koma</span>
            <input
              type="text"
              value={eskalasiList}
              onChange={(event) => setEskalasiList(event.target.value)}
            />
          </label>
          <button
            type="button"
            className="dexter-button-secondary"
            disabled={sensitivitasLoading}
            onClick={() => void hitungSensitivitas()}
          >
            {sensitivitasLoading ? "Menghitung…" : "Hitung sensitivitas"}
          </button>
        </div>
        {sensitivitasError && <Alert title="Sensitivitas gagal">{sensitivitasError}</Alert>}
        {sensitivitasResult && (
          <div style={{ marginTop: "0.75rem" }}>
            <p className="dexter-fieldset-note">{sensitivitasResult.asumsi}</p>
            <div className="dexter-table-wrap">
              <table className="dexter-table matrix-table">
                <caption>
                  Total RAB (Rp) menurut variasi harga dan eskalasi tahunan
                </caption>
                <thead>
                  <tr>
                    <th>Variasi \\ Eskalasi</th>
                    {sensitivitasResult.eskalasi_tahunan_persen.map((e) => (
                      <th key={e}>{formatAngka(e, 1)}%/tahun</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {sensitivitasResult.variasi_persen.map((v, rowIndex) => (
                    <tr key={v}>
                      <th scope="row">±{formatAngka(v, 1)}%</th>
                      {sensitivitasResult.sel[rowIndex]?.map((sel, colIndex) => (
                        <td key={colIndex}>
                          {formatRupiah(sel.total)}
                          <br />
                          <small>
                            {formatRupiah(sel.total_min)}–{formatRupiah(sel.total_maks)}
                          </small>
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </section>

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
