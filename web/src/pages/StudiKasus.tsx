import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";

import { deleteStudiKasus, describeApiError, getStudiKasusList, postStudiKasus } from "../api";
import { useAuth } from "../auth";
import Alert from "../components/Alert";
import PageHeader from "../components/PageHeader";
import PetaIndonesia from "../components/PetaIndonesia";
import LahanPreview from "../components/LahanPreview";
import StudiKasusList from "../components/StudiKasusList";
import { parseNumericInput } from "../numeric";
import {
  ARAH_HADAP_OPTIONS,
  KEMIRINGAN_OPTIONS,
  RIWAYAT_BANJIR_OPTIONS,
  initialStudiKasusForm,
  parseStudiKasusForm,
  requestGeolocation,
  type StudiKasusFormValues,
  type SumberKoordinat,
} from "../studiKasusForm";
import type { StudiKasusSummaryOut } from "../types";

const KETENTUAN_LOKAL_TEKS =
  "Ketentuan setempat (PBG, garis sempadan, KDB) belum tersedia di Dexter - " +
  "perlu dicek ke dinas terkait.";

export default function StudiKasus() {
  const navigate = useNavigate();
  const { user, loading: authLoading } = useAuth();
  const [items, setItems] = useState<StudiKasusSummaryOut[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState<StudiKasusFormValues>(initialStudiKasusForm);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [geoMessage, setGeoMessage] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    if (authLoading) {
      return;
    }
    if (!user) {
      setItems([]);
      setLoading(false);
      return;
    }
    const load = async () => {
      try {
        const data = await getStudiKasusList();
        if (!cancelled) {
          setItems(data);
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
  }, [user, authLoading]);

  const update = (patch: Partial<StudiKasusFormValues>) => {
    setForm((prev) => ({ ...prev, ...patch }));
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

  const handleDelete = async (id: number) => {
    const yakin =
      typeof window !== "undefined" &&
      window.confirm("Hapus permanen studi kasus ini termasuk lokasi dan data lahannya?");
    if (!yakin) {
      return;
    }
    setError(null);
    try {
      await deleteStudiKasus(id);
      setItems((prev) => prev.filter((item) => item.id !== id));
    } catch (caught) {
      setError(describeApiError(caught));
    }
  };

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setSubmitError(null);
    const parsed = parseStudiKasusForm(form);
    setErrors(parsed.errors);
    if (!parsed.valid || parsed.payload === null) {
      return;
    }
    setSaving(true);
    try {
      const saved = await postStudiKasus(parsed.payload);
      navigate(`/studi-kasus/${saved.id}`);
    } catch (caught) {
      setSubmitError(describeApiError(caught));
    } finally {
      setSaving(false);
    }
  };

  const latParsed = parseNumericInput(form.latitude);
  const lonParsed = parseNumericInput(form.longitude);
  const penanda =
    latParsed.valid &&
    lonParsed.valid &&
    latParsed.value !== null &&
    lonParsed.value !== null
      ? { lat: latParsed.value, lon: lonParsed.value }
      : null;
  const panjangParsed = parseNumericInput(form.panjang);
  const lebarParsed = parseNumericInput(form.lebar);

  return (
    <div className="dexter-page dexter-page-wide">
      <PageHeader
        eyebrow="Studi Kasus Rumah Saya"
        title="Rencanakan rumah Anda dari lokasi dan lahan"
        lede="Catat lokasi dan data lahan rumah Anda sebagai studi kasus. Tahap berikutnya (denah, analisis, RAB, dan 3D) akan menyusul."
        notes={
          <p className="dexter-disclaimer">
            <strong>Perkiraan awal.</strong> {KETENTUAN_LOKAL_TEKS} Data lokasi
            bersifat pribadi dan hanya dapat dilihat serta dihapus oleh akun Anda.
          </p>
        }
      />

      {authLoading ? (
        <p className="empty-state">Memeriksa sesi…</p>
      ) : !user ? (
        <section className="panel">
          <h2>Masuk untuk melihat studi kasus</h2>
          <p className="lede">
            Studi kasus terikat pada akun Anda agar data lokasi pribadi bisa
            dihapus kapan saja.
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
      ) : (
        <>
          {error && <Alert>{error}</Alert>}

          <section className="panel studi-kasus-header-panel">
            <div className="studi-kasus-header-row">
              <h2>Studi kasus saya</h2>
              <button
                type="button"
                onClick={() => {
                  setShowForm((prev) => !prev);
                  setSubmitError(null);
                  setErrors({});
                }}
              >
                {showForm ? "Tutup form" : "Buat studi kasus baru"}
              </button>
            </div>
            {loading ? (
              <p className="empty-state">Memuat studi kasus…</p>
            ) : (
              <StudiKasusList items={items} onDelete={(id) => void handleDelete(id)} />
            )}
          </section>

          {showForm && (
            <section className="panel">
              <h2>Buat studi kasus baru</h2>
              {submitError && <Alert>{submitError}</Alert>}
              <form className="dexter-form" onSubmit={(event) => void handleSubmit(event)}>
                <label className="dexter-form-full">
                  <span>Nama studi kasus</span>
                  <input
                    type="text"
                    value={form.nama}
                    aria-invalid={Boolean(errors.nama)}
                    aria-describedby={errors.nama ? "studi-nama-error" : undefined}
                    placeholder="mis. Rumah Budi"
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
                    placeholder="mis. Jl. Melati No. 10, Medan"
                    onChange={(event) => update({ alamat: event.target.value })}
                  />
                  {errors.alamat && (
                    <small id="studi-alamat-error" className="field-error">
                      {errors.alamat}
                    </small>
                  )}
                </label>

                <fieldset className="dexter-fieldset dexter-form-full">
                  <legend>Lokasi</legend>
                  <p className="dexter-fieldset-note">
                    Klik peta, pakai GPS (hanya setelah tombol ditekan), atau isi
                    koordinat manual. Koordinat bisa dikoreksi.
                  </p>
                  <div className="studi-kasus-lokasi-grid">
                    <div className="studi-kasus-map">
                      <PetaIndonesia
                        penanda={penanda}
                        onPilih={(lat, lon) => pilihKoordinat(lat, lon, "peta")}
                        caption="Peta skematis untuk perkiraan lokasi awal, bukan batas wilayah resmi. Klik peta atau isi koordinat manual."
                      />
                    </div>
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
                            update({
                              latitude: event.target.value,
                              sumberKoordinat: "koreksi",
                            })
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
                            update({
                              longitude: event.target.value,
                              sumberKoordinat: "koreksi",
                            })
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
                          Sumber koordinat: {form.sumberKoordinat}. Bisa dikoreksi.
                        </p>
                      )}
                    </div>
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
                        placeholder="mis. 15"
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
                        placeholder="mis. 10"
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
                  {panjangParsed.valid && lebarParsed.valid && (
                    <LahanPreview
                      panjang={panjangParsed.value ?? 0}
                      lebar={lebarParsed.value ?? 0}
                      arahHadap={form.arahHadap}
                    />
                  )}
                </fieldset>

                <div className="dexter-form-full project-links">
                  <button type="submit" disabled={saving}>
                    {saving ? "Menyimpan…" : "Simpan studi kasus"}
                  </button>
                  <button
                    type="button"
                    className="dexter-button-secondary"
                    onClick={() => {
                      setForm(initialStudiKasusForm());
                      setErrors({});
                      setGeoMessage(null);
                      setSubmitError(null);
                    }}
                  >
                    Kosongkan form
                  </button>
                </div>
              </form>
            </section>
          )}
        </>
      )}
    </div>
  );
}
