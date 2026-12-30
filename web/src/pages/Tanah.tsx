import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import {
  describeApiError,
  getSumberGeologi,
  postImportTanah,
  postSkriningGeologi,
} from "../api";
import Alert from "../components/Alert";
import PageHeader from "../components/PageHeader";
import PetaIndonesia from "../components/PetaIndonesia";
import SoilDepthChart from "../components/SoilDepthChart";
import StatusBadge from "../components/StatusBadge";
import { readImportFile } from "../fileImport";
import { toneStatusBahaya } from "../status";
import { parseNumericInput } from "../numeric";
import {
  HAZARD_KINDS,
  initialSoilForm,
  parseSoilForm,
  STATUS_BAHAYA,
  type SoilFormValues,
} from "../soilForm";
import type {
  GeotechScreeningOut,
  HazardKind,
  ImporTanahOut,
  SourceOut,
  StatusBahaya,
} from "../types";

const LABEL_STATUS: Record<string, string> = {
  belum_dicek: "Belum dicek",
  rendah: "Rendah",
  sedang: "Sedang",
  tinggi: "Tinggi",
  data_tanah_kurang: "Data tanah kurang",
  indikasi_awal: "Indikasi awal",
  rendah_keyakinan: "Rendah",
};

const LABEL_BAHAYA: Record<HazardKind, string> = {
  geologi: "Geologi dan litologi",
  gempa: "Gempa bumi",
  banjir: "Banjir",
  longsor: "Gerakan tanah / longsor",
  likuefaksi: "Likuefaksi",
};

function labelStatus(nilai: string): string {
  return LABEL_STATUS[nilai] ?? nilai;
}

function koordinatDariForm(values: SoilFormValues): { lat: number; lon: number } | null {
  const lat = parseNumericInput(values.latitude);
  const lon = parseNumericInput(values.longitude);
  if (
    !lat.valid ||
    !lon.valid ||
    lat.value === null ||
    lon.value === null ||
    lat.value < -90 ||
    lat.value > 90 ||
    lon.value < -180 ||
    lon.value > 180
  ) {
    return null;
  }
  return { lat: lat.value, lon: lon.value };
}

export default function Tanah() {
  const [form, setForm] = useState<SoilFormValues>(initialSoilForm);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [sources, setSources] = useState<SourceOut[]>([]);
  const [sourcesError, setSourcesError] = useState<string | null>(null);
  const [result, setResult] = useState<GeotechScreeningOut | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [importResult, setImportResult] = useState<ImporTanahOut | null>(null);
  const [importError, setImportError] = useState<string | null>(null);
  const [importing, setImporting] = useState(false);

  const handleImportTanah = async (file: File) => {
    setImportError(null);
    setImporting(true);
    try {
      const payload = await readImportFile(file);
      const data = await postImportTanah(payload);
      setImportResult(data);
    } catch (caught) {
      setImportResult(null);
      setImportError(describeApiError(caught));
    } finally {
      setImporting(false);
    }
  };

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      try {
        const data = await getSumberGeologi();
        if (!cancelled) {
          setSources(data);
        }
      } catch (caught) {
        if (!cancelled) {
          setSourcesError(describeApiError(caught));
        }
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, []);

  const update = (patch: Partial<SoilFormValues>) => {
    setForm((prev) => ({ ...prev, ...patch }));
  };

  const pilihKoordinat = (lat: number, lon: number) => {
    update({ latitude: lat.toFixed(4), longitude: lon.toFixed(4) });
  };

  const ubahStatus = (jenis: HazardKind, nilai: string) => {
    setForm((prev) => ({
      ...prev,
      status_bahaya: {
        ...prev.status_bahaya,
        [jenis]: nilai as StatusBahaya,
      },
    }));
  };

  const ubahCatatan = (jenis: HazardKind, nilai: string) => {
    setForm((prev) => ({
      ...prev,
      catatan_bahaya: { ...prev.catatan_bahaya, [jenis]: nilai },
    }));
  };

  const handleSubmit = async () => {
    setError(null);
    const parsed = parseSoilForm(form);
    setErrors(parsed.errors);
    if (!parsed.valid || parsed.payload === null) {
      setResult(null);
      return;
    }
    setLoading(true);
    try {
      const data = await postSkriningGeologi(parsed.payload);
      setResult(data);
    } catch (caught) {
      setResult(null);
      setError(describeApiError(caught));
    } finally {
      setLoading(false);
    }
  };

  const penanda = koordinatDariForm(form);

  return (
    <div className="dexter-page dexter-page-wide">
      <PageHeader
        eyebrow="Geologi dan Tanah"
        title="Skrining awal lokasi, bahaya, dan pondasi"
        lede="Pilih perkiraan lokasi pada peta skematis, isi data uji tanah bila ada, lalu catat status bahaya dari sumber resmi. Tanpa data uji tanah, Dexter tidak menentukan jenis atau dimensi pondasi."
        notes={
          <p className="dexter-disclaimer">
            <strong>Perkiraan awal.</strong> Hasil skrining hanya untuk edukasi dan
            penyaringan awal. Bukan penetapan tingkat bahaya resmi, bukan
            pengganti peta resmi, dan wajib divalidasi ahli geoteknik.
          </p>
        }
        actions={
          <>
            <Link to="/rekomendasi" className="dexter-button">
              Lanjut ke rekomendasi
            </Link>
            <Link to="/material" className="dexter-button dexter-button-secondary">
              Lihat katalog material
            </Link>
          </>
        }
      />

      {error && <Alert>{error}</Alert>}

      <section className="panel" aria-label="Impor data uji tanah">
        <h2>Impor data uji tanah (CSV / Excel)</h2>
        <p className="dexter-fieldset-note">
          Unggah berkas bacaan sondir/CPT atau boring/SPT dengan kolom titik,
          jenis, kedalaman, nilai, dan satuan. Dexter hanya memvalidasi dan
          menggambar kurva kedalaman; tidak menyimpulkan jenis, dimensi, atau
          tulangan pondasi.
        </p>
        <div className="file-import-box">
          <label>
            <span>Berkas data tanah (.csv atau .xlsx, maks. 2 MB)</span>
            <input
              type="file"
              accept=".csv,.xlsx"
              disabled={importing}
              onChange={(event) => {
                const file = event.target.files?.[0];
                if (file) {
                  void handleImportTanah(file);
                }
                event.target.value = "";
              }}
            />
          </label>
          {importing && <p role="status">Memvalidasi berkas data tanah…</p>}
          {importError && <Alert title="Impor data tanah gagal">{importError}</Alert>}
        </div>
        {importResult && (
          <div style={{ marginTop: "0.85rem" }}>
            <p className="dexter-disclaimer">
              <strong>{importResult.label}.</strong> {importResult.catatan}
            </p>
            <p className="dexter-fieldset-note" role="status">
              {importResult.jumlah_bacaan} bacaan dalam {importResult.seri.length}{" "}
              seri. {importResult.semua_valid
                ? "Semua baris valid."
                : `${importResult.ditolak.length} baris ditolak.`}
            </p>
            {importResult.ditolak.length > 0 && (
              <div className="dexter-table-wrap">
                <table className="dexter-table">
                  <caption>Baris data tanah yang ditolak</caption>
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
            <SoilDepthChart seri={importResult.seri} />
          </div>
        )}
      </section>

      <section className="panel tanah-layout tanah-panel">
        <div className="tanah-form-column">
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
                aria-describedby={errors.provinsi ? "tanah-provinsi-error" : undefined}
                onChange={(event) => update({ provinsi: event.target.value })}
              />
              {errors.provinsi && (
                <small id="tanah-provinsi-error" className="field-error">
                  {errors.provinsi}
                </small>
              )}
            </label>
            <label>
              <span>Kabupaten / Kota</span>
              <input
                type="text"
                aria-invalid={Boolean(errors.kabupaten)}
                aria-describedby={errors.kabupaten ? "tanah-kabupaten-error" : undefined}
                onChange={(event) => update({ kabupaten: event.target.value })}
              />
              {errors.kabupaten && (
                <small id="tanah-kabupaten-error" className="field-error">
                  {errors.kabupaten}
                </small>
              )}
            </label>
            <label>
              <span>Latitude (derajat, -90 s.d. 90)</span>
              <input
                type="text"
                inputMode="decimal"
                aria-invalid={Boolean(errors.latitude)}
                aria-describedby={errors.latitude ? "tanah-latitude-error" : undefined}
                onChange={(event) => update({ latitude: event.target.value })}
              />
              {errors.latitude && (
                <small id="tanah-latitude-error" className="field-error">
                  {errors.latitude}
                </small>
              )}
            </label>
            <label>
              <span>Longitude (derajat, -180 s.d. 180)</span>
              <input
                type="text"
                inputMode="decimal"
                aria-invalid={Boolean(errors.longitude)}
                aria-describedby={errors.longitude ? "tanah-longitude-error" : undefined}
                onChange={(event) => update({ longitude: event.target.value })}
              />
              {errors.longitude && (
                <small id="tanah-longitude-error" className="field-error">
                  {errors.longitude}
                </small>
              )}
            </label>
            <label>
              <span>Jumlah lantai (untuk skrining pondasi)</span>
              <input
                type="text"
                inputMode="numeric"
                aria-invalid={Boolean(errors.jumlah_lantai)}
                aria-describedby={
                  errors.jumlah_lantai ? "tanah-jumlah-lantai-error" : undefined
                }
                onChange={(event) => update({ jumlah_lantai: event.target.value })}
              />
              {errors.jumlah_lantai && (
                <small id="tanah-jumlah-lantai-error" className="field-error">
                  {errors.jumlah_lantai}
                </small>
              )}
            </label>

            <fieldset className="dexter-fieldset dexter-form-full">
              <legend>Data uji tanah (opsional)</legend>
              <p className="dexter-fieldset-note">
                Isi hanya bila Anda memiliki hasil sondir/CPT atau boring/SPT.
                Kosongkan bila belum ada; Dexter tidak akan menyimpulkan pondasi.
              </p>
              <div className="dexter-form">
                <label>
                  <span>Sondir qc (kg/cm²)</span>
                  <input
                    type="text"
                    inputMode="decimal"
                    aria-invalid={Boolean(errors.sondir_qc)}
                    aria-describedby={
                      errors.sondir_qc ? "tanah-sondir-qc-error" : undefined
                    }
                    value={form.sondir_qc}
                    onChange={(event) => update({ sondir_qc: event.target.value })}
                  />
                  {errors.sondir_qc && (
                    <small id="tanah-sondir-qc-error" className="field-error">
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
                      errors.sondir_kedalaman
                        ? "tanah-sondir-kedalaman-error"
                        : undefined
                    }
                    value={form.sondir_kedalaman}
                    onChange={(event) =>
                      update({ sondir_kedalaman: event.target.value })
                    }
                  />
                  {errors.sondir_kedalaman && (
                    <small id="tanah-sondir-kedalaman-error" className="field-error">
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
                    aria-describedby={
                      errors.boring_spt ? "tanah-boring-spt-error" : undefined
                    }
                    value={form.boring_spt}
                    onChange={(event) => update({ boring_spt: event.target.value })}
                  />
                  {errors.boring_spt && (
                    <small id="tanah-boring-spt-error" className="field-error">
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
                      errors.boring_kedalaman
                        ? "tanah-boring-kedalaman-error"
                        : undefined
                    }
                    value={form.boring_kedalaman}
                    onChange={(event) =>
                      update({ boring_kedalaman: event.target.value })
                    }
                  />
                  {errors.boring_kedalaman && (
                    <small id="tanah-boring-kedalaman-error" className="field-error">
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
                    aria-describedby={
                      errors.muka_air_tanah ? "tanah-mat-error" : undefined
                    }
                    value={form.muka_air_tanah}
                    onChange={(event) =>
                      update({ muka_air_tanah: event.target.value })
                    }
                  />
                  {errors.muka_air_tanah && (
                    <small id="tanah-mat-error" className="field-error">
                      {errors.muka_air_tanah}
                    </small>
                  )}
                </label>
              </div>
            </fieldset>

            <fieldset className="dexter-fieldset dexter-form-full">
              <legend>Status bahaya dari sumber resmi (catatan pengguna)</legend>
              <p className="dexter-fieldset-note">
                Dexter tidak menetapkan tingkat bahaya dari koordinat. Buka tautan
                sumber resmi di bawah, lalu catat status yang Anda temukan. Pilih
                &quot;Belum dicek&quot; bila belum memeriksa.
              </p>
              <div className="tanah-hazard-form-grid">
                {HAZARD_KINDS.map((jenis) => (
                  <div key={jenis} className="tanah-hazard-input">
                    <label>
                      <span>{LABEL_BAHAYA[jenis]}</span>
                      <select
                        aria-invalid={Boolean(errors[`status_${jenis}`])}
                        aria-describedby={
                          errors[`status_${jenis}`]
                            ? `tanah-status-${jenis}-error`
                            : undefined
                        }
                        value={form.status_bahaya[jenis]}
                        onChange={(event) => ubahStatus(jenis, event.target.value)}
                      >
                        {STATUS_BAHAYA.map((status) => (
                          <option key={status} value={status}>
                            {labelStatus(status)}
                          </option>
                        ))}
                      </select>
                    </label>
                    <label>
                      <span>Catatan {LABEL_BAHAYA[jenis].toLowerCase()} (opsional, maks. 300)</span>
                      <input
                        type="text"
                        maxLength={300}
                        aria-invalid={Boolean(errors[`catatan_${jenis}`])}
                        aria-describedby={
                          errors[`catatan_${jenis}`]
                            ? `tanah-catatan-${jenis}-error`
                            : undefined
                        }
                        value={form.catatan_bahaya[jenis]}
                        onChange={(event) => ubahCatatan(jenis, event.target.value)}
                      />
                      {errors[`catatan_${jenis}`] && (
                        <small
                          id={`tanah-catatan-${jenis}-error`}
                          className="field-error"
                        >
                          {errors[`catatan_${jenis}`]}
                        </small>
                      )}
                      {errors[`status_${jenis}`] && (
                        <small
                          id={`tanah-status-${jenis}-error`}
                          className="field-error"
                        >
                          {errors[`status_${jenis}`]}
                        </small>
                      )}
                    </label>
                  </div>
                ))}
              </div>
            </fieldset>

            <div className="dexter-form-full report-actions">
              <button type="submit" disabled={loading}>
                {loading ? "Menyaring..." : "Skrining lokasi dan tanah"}
              </button>
              <button
                type="button"
                className="button-secondary"
                onClick={() => {
                  setForm(initialSoilForm());
                  setErrors({});
                  setResult(null);
                  setError(null);
                }}
              >
                Kosongkan form
              </button>
            </div>
          </form>
        </div>

        <div className="tanah-map-column">
          <PetaIndonesia penanda={penanda} onPilih={pilihKoordinat} />
          {penanda && (
            <p className="dexter-fieldset-note">
              Koordinat terpilih: {penanda.lat.toFixed(4)}, {penanda.lon.toFixed(4)}
            </p>
          )}
        </div>
      </section>

      {result && (
        <section className="hasil-skrining" aria-label="Hasil skrining awal" aria-live="polite">
          <div className="dexter-hero">
            <p className="eyebrow">Hasil penyaringan awal</p>
            <h3>{result.lokasi}</h3>
            {result.koordinat && (
              <p className="lede">
                Koordinat tercatat: {result.koordinat.latitude.toFixed(4)},{" "}
                {result.koordinat.longitude.toFixed(4)}
              </p>
            )}
            <p className="dexter-disclaimer">
              <strong>{result.label}.</strong> {result.disclaimer}
            </p>
          </div>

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
              <h3>Data yang masih hilang</h3>
              {result.data_hilang.length > 0 ? (
                <ul>
                  {result.data_hilang.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              ) : (
                <p>Semua status bahaya sudah diisi dan data dasar tersedia.</p>
              )}
              <p className="dexter-fieldset-note">
                Hasil ini bukan pengganti penyelidikan tanah, peta bahaya resmi,
                atau kajian ahli geoteknik.
              </p>
            </article>
          </div>

          <h3>Kartu bahaya</h3>
          <div className="tanah-result-grid">
            {result.kartu_bahaya.map((kartu) => (
              <article key={kartu.jenis} className="dexter-card">
                <h3>{kartu.judul}</h3>
                <p>
                  <StatusBadge tone={toneStatusBahaya(kartu.status_pengguna)}>
                    {labelStatus(kartu.status_pengguna)}
                  </StatusBadge>
                </p>
                {kartu.catatan_pengguna && (
                  <p className="dexter-fieldset-note">
                    Catatan pengguna: {kartu.catatan_pengguna}
                  </p>
                )}
                <p className="dexter-fieldset-note">{kartu.peringatan}</p>
                <ul>
                  {kartu.sumber_resmi.map((sumber) => (
                    <li key={sumber.id}>
                      <a href={sumber.url} target="_blank" rel="noreferrer noopener">
                        {sumber.nama}
                      </a>{" "}
                      ({sumber.institusi})
                    </li>
                  ))}
                </ul>
              </article>
            ))}
          </div>
        </section>
      )}

      <section className="panel">
        <h3>Sumber resmi geologi dan bahaya</h3>
        <p className="dexter-fieldset-note">
          Dexter hanya menyimpan tautan. Data risiko tidak disalin; buka sumber
          resmi dan ikuti ketentuan penggunaannya.
        </p>
        {sourcesError && (
          <Alert title="Gagal memuat sumber">{sourcesError}</Alert>
        )}
        {sources.length === 0 && !sourcesError ? (
          <p className="lede">Memuat daftar sumber...</p>
        ) : (
          <div className="dexter-table-wrap">
            <table className="dexter-table">
              <thead>
                <tr>
                  <th>Nama</th>
                  <th>Institusi</th>
                  <th>Jenis</th>
                  <th>Kegunaan</th>
                  <th>Izin penggunaan</th>
                </tr>
              </thead>
              <tbody>
                {sources.map((sumber) => (
                  <tr key={sumber.id}>
                    <td>
                      <a href={sumber.url} target="_blank" rel="noreferrer noopener">
                        {sumber.nama}
                      </a>
                    </td>
                    <td>{sumber.institusi}</td>
                    <td>{sumber.jenis.join(", ")}</td>
                    <td>
                      {sumber.kegunaan}
                      <br />
                      <small className="dexter-fieldset-note">{sumber.catatan}</small>
                    </td>
                    <td>{sumber.izin_penggunaan}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
