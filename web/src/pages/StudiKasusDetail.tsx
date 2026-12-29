import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { deleteStudiKasus, describeApiError, getStudiKasus, patchStudiKasus } from "../api";
import { useAuth } from "../auth";
import Alert from "../components/Alert";
import AssistantPanel from "../components/AssistantPanel";
import BudgetTimeline from "../components/BudgetTimeline";
import PageHeader from "../components/PageHeader";
import PetaIndonesia from "../components/PetaIndonesia";
import LahanPreview from "../components/LahanPreview";
import WorkspaceShell from "../components/WorkspaceShell";
import { LayerList, StageChecklist } from "../components/WorkspacePanels";
import { formatAngka } from "../format";
import { parseNumericInput } from "../numeric";
import {
  ARAH_HADAP_OPTIONS,
  KEMIRINGAN_OPTIONS,
  RIWAYAT_BANJIR_OPTIONS,
  initialStudiKasusForm,
  parseStudiKasusPatch,
  requestGeolocation,
  type StudiKasusFormValues,
  type SumberKoordinat,
} from "../studiKasusForm";
import type { StudiKasusOut } from "../types";
import { buildStudiKasusInsights, buildTimeline } from "../workspace";

function fromOut(out: StudiKasusOut): StudiKasusFormValues {
  return {
    nama: out.nama,
    alamat: out.alamat,
    latitude: out.latitude !== null ? String(out.latitude) : "",
    longitude: out.longitude !== null ? String(out.longitude) : "",
    sumberKoordinat: (out.sumber_koordinat as SumberKoordinat) ?? "",
    panjang: String(out.panjang_m),
    lebar: String(out.lebar_m),
    arahHadap: out.arah_hadap,
    kemiringan: out.kemiringan,
    riwayatBanjir: out.riwayat_banjir,
    catatan: out.catatan,
  };
}

export default function StudiKasusDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { user, loading: authLoading } = useAuth();

  const [data, setData] = useState<StudiKasusOut | null>(null);
  const [form, setForm] = useState<StudiKasusFormValues>(initialStudiKasusForm);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [geoMessage, setGeoMessage] = useState<string | null>(null);
  const [savedMessage, setSavedMessage] = useState<string | null>(null);
  const [highlightedInsightId, setHighlightedInsightId] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    if (authLoading) {
      return;
    }
    if (!user) {
      setLoading(false);
      return;
    }
    if (!id) {
      setLoading(false);
      return;
    }
    const load = async () => {
      setLoading(true);
      setError(null);
      try {
        const out = await getStudiKasus(id);
        if (!cancelled) {
          setData(out);
          setForm(fromOut(out));
        }
      } catch (caught) {
        if (!cancelled) {
          setError(describeApiError(caught));
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, [id, user, authLoading]);

  const update = (patch: Partial<StudiKasusFormValues>) => {
    setForm((prev) => ({ ...prev, ...patch }));
    setSavedMessage(null);
  };

  const pilihKoordinat = (lat: number, lon: number, sumber: SumberKoordinat) => {
    update({
      latitude: lat.toFixed(4),
      longitude: lon.toFixed(4),
      sumberKoordinat: sumber,
    });
    setGeoMessage(null);
  };

  const pakaiGps = () => {
    const geo =
      typeof navigator !== "undefined" && "geolocation" in navigator
        ? navigator.geolocation
        : null;
    requestGeolocation(
      geo,
      (lat, lon) => pilihKoordinat(lat, lon, "gps"),
      (message) => setGeoMessage(message),
    );
  };

  const hapusKoordinat = () => {
    update({ latitude: "", longitude: "", sumberKoordinat: "" });
    setGeoMessage(null);
  };

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    setSavedMessage(null);
    const parsed = parseStudiKasusPatch(form);
    setErrors(parsed.errors);
    if (!parsed.valid || parsed.payload === null || !data) {
      return;
    }
    setSaving(true);
    try {
      const updated = await patchStudiKasus(data.id, parsed.payload);
      setData(updated);
      setForm(fromOut(updated));
      setSavedMessage("Perubahan disimpan.");
    } catch (caught) {
      setError(describeApiError(caught));
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async () => {
    if (!data) {
      return;
    }
    const yakin =
      typeof window !== "undefined" &&
      window.confirm("Hapus permanen studi kasus ini termasuk lokasi dan data lahannya?");
    if (!yakin) {
      return;
    }
    setError(null);
    try {
      await deleteStudiKasus(data.id);
      navigate("/studi-kasus");
    } catch (caught) {
      setError(describeApiError(caught));
    }
  };

  if (authLoading) {
    return (
      <div className="dexter-page">
        <p className="empty-state">Memeriksa sesi…</p>
      </div>
    );
  }

  if (!user) {
    return (
      <div className="dexter-page">
        <PageHeader eyebrow="Studi Kasus" title="Masuk untuk melihat studi kasus" />
        <section className="panel">
          <p className="lede">
            Studi kasus terikat pada akun Anda. Silakan masuk atau daftar terlebih
            dahulu.
          </p>
          <div className="project-links">
            <Link to="/masuk" className="dexter-button">
              Masuk
            </Link>
            <Link to="/daftar" className="dexter-button dexter-button-secondary">
              Daftar
            </Link>
          </div>
        </section>
      </div>
    );
  }

  if (loading) {
    return (
      <div className="dexter-page">
        <p className="empty-state">Memuat studi kasus…</p>
      </div>
    );
  }

  if (error && !data) {
    return (
      <div className="dexter-page">
        <Alert>{error}</Alert>
        <Link to="/studi-kasus" className="back-link">
          ← Kembali ke daftar studi kasus
        </Link>
      </div>
    );
  }

  if (!data) {
    return null;
  }

  const latParsed = parseNumericInput(form.latitude);
  const lonParsed = parseNumericInput(form.longitude);
  const penanda =
    latParsed.valid && lonParsed.valid && latParsed.value !== null && lonParsed.value !== null
      ? { lat: latParsed.value, lon: lonParsed.value }
      : null;
  const panjangParsed = parseNumericInput(form.panjang);
  const lebarParsed = parseNumericInput(form.lebar);
  const panjangValid = panjangParsed.valid && lebarParsed.valid;
  const timeline = buildTimeline("A", { belumTersedia: ["B", "C", "R", "D", "E"] });
  const insights = buildStudiKasusInsights(data);
  const highlightedKind = insights.find(
    (insight) => insight.id === highlightedInsightId,
  )?.highlight?.kind;
  const highlightLahan = highlightedKind === "lahan";
  const highlightPeta = highlightedKind === "peta";

  return (
    <div className="dexter-page dexter-page-wide">
      <Link to="/studi-kasus" className="back-link">
        ← Kembali ke daftar studi kasus
      </Link>

      <PageHeader eyebrow="Studi Kasus Rumah Saya" title={data.nama} />

      {error && <Alert>{error}</Alert>}
      {savedMessage && (
        <p className="dexter-disclaimer" role="status">
          <strong>OK.</strong> {savedMessage}
        </p>
      )}

      <WorkspaceShell
        title={data.nama}
        kicker="Kanvas studi kasus"
        meta={`${formatAngka(data.panjang_m, 2)} × ${formatAngka(data.lebar_m, 2)} m · Tahap A`}
        left={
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
                  {
                    id: "lahan",
                    label: "Dimensi lahan",
                    swatch: "lahan",
                    active: panjangValid,
                  },
                  {
                    id: "lokasi",
                    label: "Koordinat & peta",
                    swatch: "struktur",
                    active: Boolean(penanda),
                  },
                  {
                    id: "ketentuan",
                    label: "Ketentuan lokal",
                    swatch: "catatan",
                    active: Boolean(data.ketentuan_lokal.catatan.trim()),
                  },
                ]}
              />
            </div>
            <div className="ws-panel">
              <p className="ws-panel-kicker">Catatan</p>
              <p className="dexter-disclaimer">
                <strong>{data.ketentuan_lokal.status.replace(/_/g, " ")}.</strong>{" "}
                {data.ketentuan_lokal.catatan}
              </p>
            </div>
          </>
        }
        canvas={
          <div className="studi-kanvas">
            {highlightLahan && panjangValid && (
              <p className="ws-highlight-note studi-highlight-note" role="status">
                Disorot dari asisten — dimensi lahan pada denah.
              </p>
            )}
            {highlightPeta && (
              <p className="ws-highlight-note studi-highlight-note" role="status">
                Disorot dari asisten — koordinat lokasi pada peta.
              </p>
            )}
            {panjangValid && (
              <LahanPreview
                panjang={panjangParsed.value ?? 0}
                lebar={lebarParsed.value ?? 0}
                arahHadap={form.arahHadap}
                highlighted={highlightLahan}
              />
            )}
            <div className="studi-kasus-map">
              <PetaIndonesia
                penanda={penanda}
                onPilih={(lat, lon) => pilihKoordinat(lat, lon, "peta")}
                caption="Peta skematis untuk perkiraan lokasi awal, bukan batas wilayah resmi."
                highlighted={highlightPeta}
              />
            </div>
          </div>
        }
        assistant={
          <AssistantPanel
            insights={insights}
            heading="Temuan studi kasus"
            highlightedInsightId={highlightedInsightId}
            onHighlightInsight={(insight) =>
              setHighlightedInsightId(insight ? insight.id : null)
            }
            emptyMessage="Belum ada data studi kasus untuk dirangkum."
          />
        }
        bottom={
          <BudgetTimeline
            budget={null}
            timeline={timeline}
            links={[
              { to: "/rekomendasi", label: "Susun rekomendasi" },
              { to: "/rab", label: "Hitung RAB" },
            ]}
            emptyMessage="Anggaran belum dihitung. Studi kasus belum tersambung ke RAB."
          />
        }
      />

      <form
        className="dexter-form panel ws-results"
        onSubmit={(event) => void handleSubmit(event)}
      >
        <h2>Lokasi</h2>
        <label className="dexter-form-full">
          <span>Nama studi kasus</span>
          <input
            type="text"
            value={form.nama}
            aria-invalid={Boolean(errors.nama)}
            aria-describedby={errors.nama ? "studi-nama-error" : undefined}
            onChange={(event) => update({ nama: event.target.value })}
          />
          {errors.nama && (
            <small id="studi-nama-error" className="field-error">
              {errors.nama}
            </small>
          )}
        </label>

        <label className="dexter-form-full">
          <span>Alamat (opsional)</span>
          <input
            type="text"
            value={form.alamat}
            aria-invalid={Boolean(errors.alamat)}
            aria-describedby={errors.alamat ? "studi-alamat-error" : undefined}
            onChange={(event) => update({ alamat: event.target.value })}
          />
          {errors.alamat && (
            <small id="studi-alamat-error" className="field-error">
              {errors.alamat}
            </small>
          )}
        </label>

        <fieldset className="dexter-fieldset dexter-form-full">
          <legend>Koordinat</legend>
          <p className="dexter-fieldset-note">
            Klik peta di kanvas, pakai GPS (hanya setelah tombol ditekan), atau isi
            koordinat manual. Koordinat bisa dihapus untuk kembali ke &quot;alamat
            saja&quot;.
          </p>
          <div className="dexter-form">
              <label>
                <span>Latitude (-90 s.d. 90)</span>
                <input
                  type="text"
                  inputMode="decimal"
                  value={form.latitude}
                  aria-invalid={Boolean(errors.latitude)}
                  aria-describedby={errors.latitude ? "studi-latitude-error" : undefined}
                  onChange={(event) =>
                    update({ latitude: event.target.value, sumberKoordinat: "koreksi" })
                  }
                />
                {errors.latitude && (
                  <small id="studi-latitude-error" className="field-error">
                    {errors.latitude}
                  </small>
                )}
              </label>
              <label>
                <span>Longitude (-180 s.d. 180)</span>
                <input
                  type="text"
                  inputMode="decimal"
                  value={form.longitude}
                  aria-invalid={Boolean(errors.longitude)}
                  aria-describedby={errors.longitude ? "studi-longitude-error" : undefined}
                  onChange={(event) =>
                    update({ longitude: event.target.value, sumberKoordinat: "koreksi" })
                  }
                />
                {errors.longitude && (
                  <small id="studi-longitude-error" className="field-error">
                    {errors.longitude}
                  </small>
                )}
              </label>
              <div className="dexter-form-full project-links">
                <button type="button" className="dexter-button-secondary" onClick={pakaiGps}>
                  Pakai lokasi saya (GPS)
                </button>
                <button type="button" className="button-quiet" onClick={hapusKoordinat}>
                  Hapus koordinat
                </button>
              </div>
              {geoMessage && (
                <p className="dexter-fieldset-note dexter-form-full" role="status">
                  {geoMessage}
                </p>
              )}
              {form.sumberKoordinat && penanda && (
                <p className="dexter-fieldset-note dexter-form-full">
                  Sumber koordinat: {form.sumberKoordinat}.
                </p>
              )}
          </div>
        </fieldset>

        <fieldset className="dexter-fieldset dexter-form-full">
          <legend>Lahan</legend>
          <div className="dexter-form">
            <label>
              <span>Panjang (m)</span>
              <input
                type="text"
                inputMode="decimal"
                value={form.panjang}
                aria-invalid={Boolean(errors.panjang)}
                aria-describedby={errors.panjang ? "studi-panjang-error" : undefined}
                onChange={(event) => update({ panjang: event.target.value })}
              />
              {errors.panjang && (
                <small id="studi-panjang-error" className="field-error">
                  {errors.panjang}
                </small>
              )}
            </label>
            <label>
              <span>Lebar (m)</span>
              <input
                type="text"
                inputMode="decimal"
                value={form.lebar}
                aria-invalid={Boolean(errors.lebar)}
                aria-describedby={errors.lebar ? "studi-lebar-error" : undefined}
                onChange={(event) => update({ lebar: event.target.value })}
              />
              {errors.lebar && (
                <small id="studi-lebar-error" className="field-error">
                  {errors.lebar}
                </small>
              )}
            </label>
            <label>
              <span>Arah hadap</span>
              <select
                value={form.arahHadap}
                aria-invalid={Boolean(errors.arahHadap)}
                onChange={(event) => update({ arahHadap: event.target.value })}
              >
                {ARAH_HADAP_OPTIONS.map((opsi) => (
                  <option key={opsi.value} value={opsi.value}>
                    {opsi.label}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <span>Kemiringan lahan</span>
              <select
                value={form.kemiringan}
                aria-invalid={Boolean(errors.kemiringan)}
                onChange={(event) => update({ kemiringan: event.target.value })}
              >
                {KEMIRINGAN_OPTIONS.map((opsi) => (
                  <option key={opsi.value} value={opsi.value}>
                    {opsi.label}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <span>Riwayat banjir</span>
              <select
                value={form.riwayatBanjir}
                onChange={(event) => update({ riwayatBanjir: event.target.value })}
              >
                {RIWAYAT_BANJIR_OPTIONS.map((opsi) => (
                  <option key={opsi.value} value={opsi.value}>
                    {opsi.label}
                  </option>
                ))}
              </select>
            </label>
            <label className="dexter-form-full">
              <span>Catatan (opsional, maks. 2000)</span>
              <textarea
                rows={3}
                maxLength={2000}
                value={form.catatan}
                onChange={(event) => update({ catatan: event.target.value })}
              />
            </label>
          </div>
        </fieldset>

        <div className="dexter-form-full project-links">
          <button type="submit" disabled={saving}>
            {saving ? "Menyimpan…" : "Simpan perubahan"}
          </button>
          <button type="button" className="button-quiet" onClick={() => void handleDelete()}>
            Hapus studi kasus
          </button>
        </div>
      </form>
    </div>
  );
}
