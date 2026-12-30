import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import {
  describeApiError,
  getGayaArsitektur,
  getMaterialKatalog,
  getProjectWorkspace,
  postRekomendasi as kirimRekomendasi,
  putProjectWorkspace,
} from "../api";
import { useAuth } from "../auth";
import Alert from "../components/Alert";
import AssistantPanel, { type Decision } from "../components/AssistantPanel";
import BudgetTimeline from "../components/BudgetTimeline";
import PageHeader from "../components/PageHeader";
import StatusBadge from "../components/StatusBadge";
import WorkspaceShell from "../components/WorkspaceShell";
import { LayerList, StageChecklist } from "../components/WorkspacePanels";
import { formatAngka, formatRupiah } from "../format";
import { toneKeyakinan } from "../status";
import { parseNumericInput } from "../numeric";
import {
  HAZARD_KINDS,
  initialSoilForm,
  parseSoilForm,
  STATUS_BAHAYA,
  type SoilFormValues,
} from "../soilForm";
import type {
  ArchitectureStyleOut,
  HazardKind,
  KeputusanIn,
  MaterialOut,
  RecommendationIn,
  RecommendationOut,
  RuangKerjaOut,
  StatusBahaya,
} from "../types";
import { buildRecommendationSuggestions, buildTimeline, type Suggestion } from "../workspace";

const LABEL_STATUS: Record<string, string> = {
  belum_dicek: "Belum dicek",
  rendah: "Rendah",
  sedang: "Sedang",
  tinggi: "Tinggi",
  data_tanah_kurang: "Data tanah kurang",
  indikasi_awal: "Indikasi awal",
};

const LABEL_BAHAYA: Record<HazardKind, string> = {
  geologi: "Geologi dan litologi",
  gempa: "Gempa bumi",
  banjir: "Banjir",
  longsor: "Gerakan tanah / longsor",
  likuefaksi: "Likuefaksi",
};

const FUNGSI_OPTIONS = [
  { value: "rumah_tinggal", label: "Rumah tinggal" },
  { value: "komersial", label: "Komersial" },
  { value: "industri", label: "Industri" },
  { value: "publik", label: "Publik" },
];

function labelStatus(nilai: string): string {
  return LABEL_STATUS[nilai] ?? nilai;
}

export default function Rekomendasi() {
  const [params] = useSearchParams();
  const proyekParam = params.get("proyek");
  const { user } = useAuth();
  const [workspace, setWorkspace] = useState<RuangKerjaOut | null>(null);
  const [decisionStatus, setDecisionStatus] = useState<string | null>(null);
  const [decisionError, setDecisionError] = useState<string | null>(null);
  const [provinsi, setProvinsi] = useState("");
  const [kabupaten, setKabupaten] = useState("");
  const [luas, setLuas] = useState("100");
  const [jumlahLantai, setJumlahLantai] = useState("1");
  const [tinggiLantai, setTinggiLantai] = useState("3.2");
  const [fungsi, setFungsi] = useState("rumah_tinggal");
  const [soilForm, setSoilForm] = useState<SoilFormValues>(initialSoilForm);

  const [gayaOptions, setGayaOptions] = useState<ArchitectureStyleOut[]>([]);
  const [materialOptions, setMaterialOptions] = useState<MaterialOut[]>([]);
  const [prefsError, setPrefsError] = useState<string | null>(null);
  const [prefGaya, setPrefGaya] = useState<string[]>([]);
  const [prefMaterial, setPrefMaterial] = useState<string[]>([]);

  const [errors, setErrors] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<RecommendationOut | null>(null);
  const [loading, setLoading] = useState(false);
  const [highlightedSuggestionId, setHighlightedSuggestionId] = useState<string | null>(
    null,
  );
  const [highlightedOption, setHighlightedOption] = useState<string | null>(null);
  const [decisions, setDecisions] = useState<Record<string, Decision>>({});

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      try {
        const [gayaData, materialData] = await Promise.all([
          getGayaArsitektur(),
          getMaterialKatalog(),
        ]);
        if (!cancelled) {
          setGayaOptions(gayaData);
          setMaterialOptions(materialData);
        }
      } catch (caught) {
        if (!cancelled) {
          setPrefsError(describeApiError(caught));
        }
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    let cancelled = false;
    if (!proyekParam || !user) {
      setWorkspace(null);
      setDecisionStatus(null);
      setDecisionError(null);
      return;
    }
    const load = async () => {
      try {
        const data = await getProjectWorkspace(proyekParam);
        if (cancelled) {
          return;
        }
        setWorkspace(data);
        const restored: Record<string, Decision> = {};
        for (const item of data.decisions) {
          if (item.status === "diterapkan" || item.status === "ditolak") {
            restored[item.id] = item.status;
          }
        }
        if (Object.keys(restored).length > 0) {
          setDecisions((current) => ({ ...restored, ...current }));
        }
      } catch (caught) {
        if (!cancelled) {
          setDecisionError(describeApiError(caught));
        }
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, [proyekParam, user]);

  const togglePref = (
    current: string[],
    setCurrent: (next: string[]) => void,
    slug: string,
    checked: boolean,
  ) => {
    if (checked) {
      setCurrent([...current.filter((item) => item !== slug), slug]);
    } else {
      setCurrent(current.filter((item) => item !== slug));
    }
  };

  const ubahStatus = (jenis: HazardKind, nilai: string) => {
    setSoilForm((prev) => ({
      ...prev,
      status_bahaya: {
        ...prev.status_bahaya,
        [jenis]: nilai as StatusBahaya,
      },
    }));
  };

  const ubahSoil = (patch: Partial<SoilFormValues>) => {
    setSoilForm((prev) => ({ ...prev, ...patch }));
  };

  const handleSubmit = async () => {
    setError(null);
    const errs: Record<string, string> = {};

    const parsedLuas = parseNumericInput(luas);
    if (!parsedLuas.valid || parsedLuas.value === null || parsedLuas.value <= 0) {
      errs.luas_m2 = "Luas harus lebih dari 0 m².";
    }
    const parsedLantai = parseNumericInput(jumlahLantai);
    if (
      !parsedLantai.valid ||
      parsedLantai.value === null ||
      !Number.isInteger(parsedLantai.value) ||
      parsedLantai.value < 1
    ) {
      errs.jumlah_lantai = "Jumlah lantai harus bilangan bulat minimal 1.";
    }
    const parsedTinggi = parseNumericInput(tinggiLantai);
    if (
      !parsedTinggi.valid ||
      parsedTinggi.value === null ||
      parsedTinggi.value <= 0
    ) {
      errs.tinggi_lantai_m = "Tinggi lantai harus lebih dari 0 m.";
    }

    const parsedSoil = parseSoilForm({
      ...soilForm,
      provinsi,
      kabupaten,
      latitude: "",
      longitude: "",
      catatan_bahaya: initialSoilForm().catatan_bahaya,
    });
    Object.assign(errs, parsedSoil.errors);
    setErrors(errs);

    if (
      Object.keys(errs).length > 0 ||
      !parsedSoil.valid ||
      parsedSoil.payload === null ||
      parsedLuas.value === null ||
      parsedLantai.value === null ||
      parsedTinggi.value === null
    ) {
      setResult(null);
      return;
    }

    const soilPayload = parsedSoil.payload;
    const payload: RecommendationIn = {
      luas_m2: parsedLuas.value,
      jumlah_lantai: parsedLantai.value,
      tinggi_lantai_m: parsedTinggi.value,
      provinsi: soilPayload.provinsi,
      kabupaten: soilPayload.kabupaten,
      fungsi,
      status_bahaya: soilPayload.status_bahaya,
    };
    if (soilPayload.sondir) {
      payload.sondir = soilPayload.sondir;
    }
    if (soilPayload.boring) {
      payload.boring = soilPayload.boring;
    }
    if (soilPayload.muka_air_tanah_m !== undefined) {
      payload.muka_air_tanah_m = soilPayload.muka_air_tanah_m;
    }
    if (prefGaya.length > 0) {
      payload.preferensi_gaya = gayaOptions
        .map((item) => item.slug)
        .filter((slug) => prefGaya.includes(slug));
    }
    if (prefMaterial.length > 0) {
      payload.preferensi_material = materialOptions
        .map((item) => item.slug)
        .filter((slug) => prefMaterial.includes(slug));
    }

    setLoading(true);
    try {
      const data = await kirimRekomendasi(payload);
      setHighlightedSuggestionId(null);
      setHighlightedOption(null);
      setDecisions({});
      setResult(data);
    } catch (caught) {
      setResult(null);
      setError(describeApiError(caught));
    } finally {
      setLoading(false);
    }
  };

  const suggestions = result ? buildRecommendationSuggestions(result) : [];
  const timeline = buildTimeline("R");

  const sorotUsulan = (id: string | null) => {
    setHighlightedSuggestionId(id);
    const found = id ? suggestions.find((item) => item.id === id) : undefined;
    setHighlightedOption(found ? found.sesudah.kode : null);
  };

  const pilihUsulan = (suggestion: Suggestion) => {
    const kode = suggestion.sesudah.kode;
    setHighlightedSuggestionId(suggestion.id);
    setHighlightedOption(kode);
    if (typeof document === "undefined") {
      return;
    }
    const element = document.getElementById(`opsi-${kode}`);
    if (element && typeof element.scrollIntoView === "function") {
      const reduceMotion =
        typeof window !== "undefined" &&
        typeof window.matchMedia === "function" &&
        window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      element.scrollIntoView({
        block: "nearest",
        behavior: reduceMotion ? "auto" : "smooth",
      });
    }
  };

  const batalkanSorotanUsulan = (suggestion: Suggestion) => {
    setHighlightedSuggestionId((current) =>
      current === suggestion.id ? null : current,
    );
    setHighlightedOption((current) =>
      current === suggestion.sesudah.kode ? null : current,
    );
  };

  const ubahKeputusan = (suggestion: Suggestion, decision: Decision | null) => {
    const next: Record<string, Decision> = { ...decisions };
    if (decision) {
      next[suggestion.id] = decision;
    } else {
      delete next[suggestion.id];
    }
    setDecisions(next);
    if (decision === null) {
      batalkanSorotanUsulan(suggestion);
    }

    if (!proyekParam || !user) {
      setDecisionStatus(
        "Keputusan hanya tersimpan di tampilan ini. Pilih proyek lewat ?proyek=ID dan masuk untuk menyimpannya ke server.",
      );
      return;
    }
    const current = workspace;
    const ids = new Set(Object.keys(next));
    const decisionsToSave: KeputusanIn[] = [
      ...(current?.decisions ?? []).filter((item) => !ids.has(item.id)),
      ...Object.entries(next).map(([id, status]) => {
        const relatedSuggestion = suggestions.find((item) => item.id === id);
        return {
          id,
          judul: relatedSuggestion?.judul ?? `Keputusan ${id}`,
          keputusan:
            status === "diterapkan"
              ? `Menerapkan ${relatedSuggestion?.sesudah.judul ?? "usulan"}`
              : `Menolak ${relatedSuggestion?.sesudah.judul ?? "usulan"}`,
          alasan: relatedSuggestion?.alasan.join(" ") ?? "",
          status,
        };
      }),
    ];
    setDecisionError(null);
    setDecisionStatus("Menyimpan keputusan ke ruang kerja proyek…");
    void putProjectWorkspace(proyekParam, {
      decisions: decisionsToSave,
      timeline: current?.timeline ?? [],
      parameters: current?.parameters ?? {},
      catatan: `Keputusan rekomendasi: ${suggestion.judul}`,
    })
      .then((saved) => {
        setWorkspace(saved);
        setDecisionStatus(
          `Keputusan tersimpan ke ruang kerja proyek (revisi ${saved.nomor_revisi}).`,
        );
      })
      .catch((caught) => {
        setDecisionStatus(null);
        setDecisionError(describeApiError(caught));
      });
  };

  return (
    <div className="dexter-page dexter-page-wide">
      <PageHeader
        eyebrow="Rekomendasi Awal"
        title="Susun 2-3 opsi struktur, material, gaya, dan biaya"
        lede="Isi data bangunan, lokasi, data tanah bila ada, status bahaya dari sumber resmi, serta preferensi gaya dan material. Dexter menyusun opsi pembanding beserta asumsi, risiko, data yang hilang, dan tingkat keyakinan."
        notes={
          <p className="dexter-disclaimer">
            <strong>Perkiraan awal.</strong> Rekomendasi ini bukan pengganti
            penyelidikan tanah, perhitungan struktur, desain arsitektur, atau
            pengesahan insinyur sipil/ahli geoteknik. Tanpa data uji tanah, jenis
            dan dimensi pondasi tidak ditentukan.
          </p>
        }
        actions={
          <>
            <Link to="/tanah" className="dexter-button">
              Isi data tanah &amp; bahaya
            </Link>
            <Link to="/gaya" className="dexter-button dexter-button-secondary">
              Lihat galeri gaya
            </Link>
            <Link to="/material" className="dexter-button dexter-button-secondary">
              Lihat katalog material
            </Link>
          </>
        }
      />

      {error && <Alert>{error}</Alert>}
      {decisionError && <Alert title="Gagal menyimpan keputusan">{decisionError}</Alert>}
      {decisionStatus && (
        <p className="dexter-fieldset-note" role="status">
          {decisionStatus}
          {proyekParam && user && (
            <>
              {" "}
              <Link to={`/proyek/${proyekParam}`}>Buka ruang kerja proyek</Link>.
            </>
          )}
        </p>
      )}

      <section className="panel">
        <form
          className="dexter-form"
          onSubmit={(event) => {
            event.preventDefault();
            void handleSubmit();
          }}
        >
          <label>
            <span>Provinsi</span>
            <input
              type="text"
              aria-invalid={Boolean(errors.provinsi)}
              aria-describedby={errors.provinsi ? "rek-provinsi-error" : undefined}
              value={provinsi}
              onChange={(event) => setProvinsi(event.target.value)}
            />
            {errors.provinsi && (
              <small id="rek-provinsi-error" className="field-error">
                {errors.provinsi}
              </small>
            )}
          </label>
          <label>
            <span>Kabupaten / Kota</span>
            <input
              type="text"
              aria-invalid={Boolean(errors.kabupaten)}
              aria-describedby={errors.kabupaten ? "rek-kabupaten-error" : undefined}
              value={kabupaten}
              onChange={(event) => setKabupaten(event.target.value)}
            />
            {errors.kabupaten && (
              <small id="rek-kabupaten-error" className="field-error">
                {errors.kabupaten}
              </small>
            )}
          </label>
          <label>
            <span>Luas lantai (m²)</span>
            <input
              type="text"
              inputMode="decimal"
              aria-invalid={Boolean(errors.luas_m2)}
              aria-describedby={errors.luas_m2 ? "rek-luas-error" : undefined}
              value={luas}
              onChange={(event) => setLuas(event.target.value)}
            />
            {errors.luas_m2 && (
              <small id="rek-luas-error" className="field-error">
                {errors.luas_m2}
              </small>
            )}
          </label>
          <label>
            <span>Jumlah lantai</span>
            <input
              type="text"
              inputMode="numeric"
              aria-invalid={Boolean(errors.jumlah_lantai)}
              aria-describedby={errors.jumlah_lantai ? "rek-lantai-error" : undefined}
              value={jumlahLantai}
              onChange={(event) => setJumlahLantai(event.target.value)}
            />
            {errors.jumlah_lantai && (
              <small id="rek-lantai-error" className="field-error">
                {errors.jumlah_lantai}
              </small>
            )}
          </label>
          <label>
            <span>Tinggi lantai (m)</span>
            <input
              type="text"
              inputMode="decimal"
              aria-invalid={Boolean(errors.tinggi_lantai_m)}
              aria-describedby={errors.tinggi_lantai_m ? "rek-tinggi-error" : undefined}
              value={tinggiLantai}
              onChange={(event) => setTinggiLantai(event.target.value)}
            />
            {errors.tinggi_lantai_m && (
              <small id="rek-tinggi-error" className="field-error">
                {errors.tinggi_lantai_m}
              </small>
            )}
          </label>
          <label>
            <span>Fungsi bangunan</span>
            <select value={fungsi} onChange={(event) => setFungsi(event.target.value)}>
              {FUNGSI_OPTIONS.map((opsi) => (
                <option key={opsi.value} value={opsi.value}>
                  {opsi.label}
                </option>
              ))}
            </select>
          </label>

          <fieldset className="dexter-fieldset dexter-form-full">
            <legend>Data uji tanah (opsional)</legend>
            <p className="dexter-fieldset-note">
              Kosongkan bila belum ada data uji tanah. Tanpa data tanah,
              keyakinan rekomendasi rendah dan pondasi belum dapat ditentukan.
            </p>
            <div className="dexter-form">
              <label>
                <span>Sondir qc (kg/cm²)</span>
                <input
                  type="text"
                  inputMode="decimal"
                  aria-invalid={Boolean(errors.sondir_qc)}
                  aria-describedby={errors.sondir_qc ? "rek-sondir-qc-error" : undefined}
                  value={soilForm.sondir_qc}
                  onChange={(event) => ubahSoil({ sondir_qc: event.target.value })}
                />
                {errors.sondir_qc && (
                  <small id="rek-sondir-qc-error" className="field-error">
                    {errors.sondir_qc}
                  </small>
                )}
              </label>
              <label>
                <span>Kedalaman sondir (m)</span>
                <input
                  type="text"
                  inputMode="decimal"
                  aria-invalid={Boolean(errors.sondir_kedalaman)}
                  aria-describedby={
                    errors.sondir_kedalaman ? "rek-sondir-kedalaman-error" : undefined
                  }
                  value={soilForm.sondir_kedalaman}
                  onChange={(event) =>
                    ubahSoil({ sondir_kedalaman: event.target.value })
                  }
                />
                {errors.sondir_kedalaman && (
                  <small id="rek-sondir-kedalaman-error" className="field-error">
                    {errors.sondir_kedalaman}
                  </small>
                )}
              </label>
              <label>
                <span>Boring SPT N</span>
                <input
                  type="text"
                  inputMode="numeric"
                  aria-invalid={Boolean(errors.boring_spt)}
                  aria-describedby={errors.boring_spt ? "rek-boring-spt-error" : undefined}
                  value={soilForm.boring_spt}
                  onChange={(event) => ubahSoil({ boring_spt: event.target.value })}
                />
                {errors.boring_spt && (
                  <small id="rek-boring-spt-error" className="field-error">
                    {errors.boring_spt}
                  </small>
                )}
              </label>
              <label>
                <span>Kedalaman boring (m)</span>
                <input
                  type="text"
                  inputMode="decimal"
                  aria-invalid={Boolean(errors.boring_kedalaman)}
                  aria-describedby={
                    errors.boring_kedalaman ? "rek-boring-kedalaman-error" : undefined
                  }
                  value={soilForm.boring_kedalaman}
                  onChange={(event) =>
                    ubahSoil({ boring_kedalaman: event.target.value })
                  }
                />
                {errors.boring_kedalaman && (
                  <small id="rek-boring-kedalaman-error" className="field-error">
                    {errors.boring_kedalaman}
                  </small>
                )}
              </label>
              <label>
                <span>Muka air tanah (m, kedalaman)</span>
                <input
                  type="text"
                  inputMode="decimal"
                  aria-invalid={Boolean(errors.muka_air_tanah)}
                  aria-describedby={errors.muka_air_tanah ? "rek-mat-error" : undefined}
                  value={soilForm.muka_air_tanah}
                  onChange={(event) =>
                    ubahSoil({ muka_air_tanah: event.target.value })
                  }
                />
                {errors.muka_air_tanah && (
                  <small id="rek-mat-error" className="field-error">
                    {errors.muka_air_tanah}
                  </small>
                )}
              </label>
            </div>
          </fieldset>

          <fieldset className="dexter-fieldset dexter-form-full">
            <legend>Status bahaya dari sumber resmi (opsional)</legend>
            <p className="dexter-fieldset-note">
              Dexter tidak menetapkan tingkat bahaya dari lokasi. Catat status
              yang Anda temukan di sumber resmi; biarkan &quot;Belum dicek&quot;
              bila belum memeriksa.
            </p>
            <div className="tanah-hazard-form-grid">
              {HAZARD_KINDS.map((jenis) => (
                <label key={jenis}>
                  <span>{LABEL_BAHAYA[jenis]}</span>
                  <select
                    aria-invalid={Boolean(errors[`status_${jenis}`])}
                    aria-describedby={
                      errors[`status_${jenis}`] ? `rek-bahaya-${jenis}-error` : undefined
                    }
                    value={soilForm.status_bahaya[jenis]}
                    onChange={(event) => ubahStatus(jenis, event.target.value)}
                  >
                    {STATUS_BAHAYA.map((status) => (
                      <option key={status} value={status}>
                        {labelStatus(status)}
                      </option>
                    ))}
                  </select>
                  {errors[`status_${jenis}`] && (
                    <small id={`rek-bahaya-${jenis}-error`} className="field-error">
                      {errors[`status_${jenis}`]}
                    </small>
                  )}
                </label>
              ))}
            </div>
          </fieldset>

          <fieldset className="dexter-fieldset dexter-form-full">
            <legend>Preferensi gaya dan material (opsional)</legend>
            {prefsError && (
              <Alert title="Gagal memuat pilihan preferensi">{prefsError}</Alert>
            )}
            <p className="dexter-fieldset-note">
              Bila memilih beberapa gaya, opsi disusun mengikuti urutan daftar.
              Pilihan kayu/bambu hanya menggantikan opsi ketiga pada bangunan
              sampai 2 lantai.
            </p>
            <div className="pref-section">
              <h4>Gaya arsitektur</h4>
              <div className="pref-check-grid">
                {gayaOptions.map((gaya) => (
                  <label key={gaya.slug} className="pref-check">
                    <input
                      type="checkbox"
                      checked={prefGaya.includes(gaya.slug)}
                      onChange={(event) =>
                        togglePref(
                          prefGaya,
                          setPrefGaya,
                          gaya.slug,
                          event.target.checked,
                        )
                      }
                    />
                    <span>{gaya.nama}</span>
                  </label>
                ))}
              </div>
            </div>
            <div className="pref-section">
              <h4>Material</h4>
              <div className="pref-check-grid">
                {materialOptions.map((material) => (
                  <label key={material.slug} className="pref-check">
                    <input
                      type="checkbox"
                      checked={prefMaterial.includes(material.slug)}
                      onChange={(event) =>
                        togglePref(
                          prefMaterial,
                          setPrefMaterial,
                          material.slug,
                          event.target.checked,
                        )
                      }
                    />
                    <span>{material.nama}</span>
                  </label>
                ))}
              </div>
            </div>
          </fieldset>

          <div className="dexter-form-full report-actions">
            <button type="submit" disabled={loading}>
              {loading ? "Menyusun rekomendasi..." : "Susun rekomendasi awal"}
            </button>
          </div>
        </form>
      </section>

      {result && (
        <div className="ws-results">
          <WorkspaceShell
            title={`Rekomendasi awal · ${result.lokasi}`}
            kicker="Kanvas opsi"
            meta={`${result.opsi.length} opsi pembanding`}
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
                      id: "opsi",
                      label: "Opsi pembanding",
                      swatch: "struktur",
                      active: result.opsi.length > 0,
                    },
                    {
                      id: "pondasi",
                      label: "Skrining pondasi",
                      swatch: "lahan",
                      active: true,
                    },
                    {
                      id: "rab",
                      label: "RAB dasar & jejak hitung",
                      swatch: "biaya",
                      active: result.rab_dasar.length > 0,
                    },
                  ]}
                />
              </div>
            }
            canvas={
              <div aria-live="polite" aria-label="Hasil rekomendasi awal">
                <p className="dexter-disclaimer">
                  <strong>{result.label}.</strong> {result.disclaimer}
                </p>

                <h3>Opsi pembanding</h3>
                <div className="rekomendasi-grid">
                  {result.opsi.map((opsi) => (
                    <article
                      key={opsi.kode}
                      id={`opsi-${opsi.kode}`}
                      className={`dexter-card rekomendasi-card${
                        highlightedOption === opsi.kode ? " is-highlighted" : ""
                      }`}
                    >
                      <div className="rekomendasi-card-head">
                        <h3>{opsi.judul}</h3>
                        <StatusBadge tone={toneKeyakinan(opsi.tingkat_keyakinan)}>
                          Keyakinan {labelStatus(opsi.tingkat_keyakinan)}
                        </StatusBadge>
                      </div>
                      {highlightedOption === opsi.kode && (
                        <p className="ws-highlight-note" role="status">
                          Disorot dari asisten — opsi {opsi.kode}.
                        </p>
                      )}
                <p className="rekomendasi-biaya">
                  {formatRupiah(opsi.estimasi_biaya)}
                </p>
                <p className="dexter-fieldset-note">
                  Estimasi biaya = RAB dasar x faktor pembanding{" "}
                  {opsi.faktor_biaya.toFixed(2)}
                </p>
                <dl className="dexter-summary">
                  <dt>Struktur</dt>
                  <dd>{opsi.struktur}</dd>
                  <dt>Material</dt>
                  <dd>{opsi.material}</dd>
                  <dt>Gaya</dt>
                  <dd>
                    <Link to={`/gaya/${opsi.gaya}`}>{opsi.gaya_nama}</Link>
                  </dd>
                  <dt>Pondasi</dt>
                  <dd>{opsi.pondasi_indikasi}</dd>
                  <dt>Keyakinan</dt>
                  <dd>{opsi.alasan_keyakinan}</dd>
                </dl>
                <h4>Kelebihan</h4>
                <ul>
                  {opsi.kelebihan.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
                <h4>Risiko</h4>
                <ul>
                  {opsi.risiko.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
                <h4>Alasan dan asumsi</h4>
                <ul>
                  {opsi.alasan.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
                <h4>Data yang masih hilang</h4>
                <ul>
                  {opsi.data_hilang.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </article>
            ))}
          </div>

          <h3>Skrining pondasi &amp; data hilang</h3>
          <div className="tanah-result-grid">
            <article className="dexter-card">
              <h3>Skrining pondasi</h3>
              <dl className="dexter-summary">
                <dt>Status</dt>
                <dd>{labelStatus(result.skrining_pondasi.status)}</dd>
                <dt>Keyakinan</dt>
                <dd>{labelStatus(result.skrining_pondasi.keyakinan)}</dd>
                <dt>Indikasi awal</dt>
                <dd>
                  {result.skrining_pondasi.jenis_indikasi ??
                    "Belum dapat ditentukan tanpa data uji tanah"}
                </dd>
                <dt>Dimensi</dt>
                <dd>
                  {result.skrining_pondasi.dimensi_indikasi ??
                    "Tidak disimpulkan; wajib dihitung ahli"}
                </dd>
              </dl>
              <h4>Alasan</h4>
              <ul>
                {result.skrining_pondasi.alasan.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
              <h4>Asumsi</h4>
              <ul>
                {result.skrining_pondasi.asumsi.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
              <h4>Rujukan</h4>
              <ul>
                {result.skrining_pondasi.rujukan.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
              <h4>Data belum tersedia</h4>
              <ul>
                {result.skrining_pondasi.data_hilang.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </article>

            <article className="dexter-card">
              <h3>Data yang masih hilang (umum)</h3>
              <ul>
                {result.data_hilang_umum.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
              <p className="dexter-fieldset-note">
                Lengkapi data di atas dan konsultasikan dengan insinyur sipil
                serta ahli geoteknik sebelum keputusan desain.
              </p>
            </article>
          </div>

          <section className="panel">
            <h3>RAB dasar dan jejak perhitungan</h3>
            <p className="dexter-fieldset-note">
              Total RAB dasar: <strong>{formatRupiah(result.total_rab_dasar)}</strong>.
              Setiap baris mencantumkan volume, harga satuan, sumber, wilayah,
              tanggal, rumus, dan asumsi.
            </p>
            <div className="dexter-table-wrap">
              <table className="dexter-table">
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
                  {result.rab_dasar.map((line) => (
                    <tr key={line.material}>
                      <td>{line.material}</td>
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
                  ))}
                </tbody>
              </table>
            </div>
          </section>
              </div>
            }
            assistant={
              <AssistantPanel
                suggestions={suggestions}
                heading="Usulan opsi"
                highlightedSuggestionId={highlightedSuggestionId}
                onHighlightSuggestion={sorotUsulan}
                onApply={pilihUsulan}
                onReject={batalkanSorotanUsulan}
                decisions={decisions}
                onDecisionChange={ubahKeputusan}
                persistenceNote={
                  proyekParam && user
                    ? "disimpan ke ruang kerja proyek."
                    : undefined
                }
                emptyMessage="Hasil rekomendasi belum memuat opsi pembanding untuk dibandingkan."
              />
            }
            bottom={
              <BudgetTimeline
                budget={{
                  value: result.total_rab_dasar,
                  label: "RAB dasar",
                  note: "Perkiraan awal — bukan penawaran harga.",
                  source: `Hasil rekomendasi · ${result.rab_dasar.length} baris material`,
                }}
                timeline={timeline}
                links={[{ to: "/rab", label: "Hitung RAB" }]}
              />
            }
          />
        </div>
      )}
    </div>
  );
}
