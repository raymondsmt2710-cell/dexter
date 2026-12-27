import { useEffect, useState, type MouseEvent } from "react";
import { Link } from "react-router-dom";

import { describeApiError, getSumberGeologi, postSkriningGeologi } from "../api";
import Alert from "../components/Alert";
import PageHeader from "../components/PageHeader";
import StatusBadge from "../components/StatusBadge";
import { toneStatusBahaya } from "../status";
import { koordinatDariKlik, titikDariKoordinat } from "../map";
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

const TITIK_CONTOH: { nama: string; lat: number; lon: number }[] = [
  { nama: "Aceh", lat: 5.55, lon: 95.32 },
  { nama: "Padang", lat: -0.95, lon: 100.35 },
  { nama: "Jakarta", lat: -6.2, lon: 106.82 },
  { nama: "Semarang", lat: -6.97, lon: 110.42 },
  { nama: "Makassar", lat: -5.15, lon: 119.43 },
  { nama: "Jayapura", lat: -2.53, lon: 140.72 },
];

const PETA_LEBAR = 640;
const PETA_TINGGI = 360;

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

function PetaIndonesia({
  penanda,
  onPilih,
}: {
  penanda: { lat: number; lon: number } | null;
  onPilih: (lat: number, lon: number) => void;
}) {
  const titik = penanda ? titikDariKoordinat(penanda.lat, penanda.lon) : null;

  const handleKlik = (event: MouseEvent<SVGSVGElement>) => {
    const kotak = event.currentTarget.getBoundingClientRect();
    if (kotak.width <= 0 || kotak.height <= 0) {
      return;
    }
    const fx = (event.clientX - kotak.left) / kotak.width;
    const fy = (event.clientY - kotak.top) / kotak.height;
    const koordinat = koordinatDariKlik(fx, fy);
    onPilih(koordinat.lat, koordinat.lon);
  };

  return (
    <figure className="tanah-map-figure">
      <svg
        className="tanah-map"
        viewBox={`0 0 ${PETA_LEBAR} ${PETA_TINGGI}`}
        role="img"
        aria-label="Peta skematis Indonesia. Klik pada peta untuk memilih perkiraan koordinat, atau isi latitude dan longitude secara manual."
        onClick={handleKlik}
      >
        <rect x="0" y="0" width={PETA_LEBAR} height={PETA_TINGGI} rx="16" fill="#0b2238" />
        <g stroke="#1d3b57" strokeWidth="1" strokeDasharray="4 6">
          <line x1="93" y1="0" x2="93" y2={PETA_TINGGI} />
          <line x1="318" y1="0" x2="318" y2={PETA_TINGGI} />
          <line x1="543" y1="0" x2="543" y2={PETA_TINGGI} />
          <line x1="0" y1="130" x2={PETA_LEBAR} y2="130" />
          <line x1="0" y1="230" x2={PETA_LEBAR} y2="230" />
        </g>
        <g fill="#1b5e63" stroke="#2dd4bf" strokeWidth="1.5" strokeLinejoin="round">
          <polygon points="18,40 62,26 108,72 160,150 168,214 146,246 106,196 70,136 34,88" />
          <polygon points="150,246 200,240 248,254 284,268 276,286 222,286 170,274 148,262" />
          <polygon points="210,72 258,44 312,52 336,92 332,150 300,196 252,206 218,176 200,124" />
          <polygon points="352,108 382,92 394,120 376,150 388,176 368,206 348,232 336,204 358,172 342,150" />
          <polygon points="398,238 420,228 440,246 460,238 468,260 440,268 412,260" />
          <polygon points="286,296 314,290 336,302 316,314 290,310" />
          <polygon points="350,298 382,292 406,306 380,320 352,314" />
          <polygon points="420,300 450,294 474,310 444,322 422,316" />
          <polygon points="438,118 460,104 482,124 470,156 448,162" />
          <ellipse cx="478" cy="196" rx="16" ry="24" />
          <polygon points="510,150 558,132 606,146 632,184 624,238 592,282 546,304 512,280 500,232 520,192" />
        </g>
        <g fill="#8ec5c9" fontSize="12" fontWeight="700" opacity="0.8">
          <text x="34" y="140">Sumatra</text>
          <text x="158" y="322">Jawa</text>
          <text x="222" y="118">Kalimantan</text>
          <text x="334" y="96">Sulawesi</text>
          <text x="296" y="340">Nusa Tenggara</text>
          <text x="530" y="118">Papua</text>
        </g>
        {titik && (
          <g>
            <circle
              cx={titik.fx * PETA_LEBAR}
              cy={titik.fy * PETA_TINGGI}
              r="14"
              fill="rgba(245, 158, 11, 0.25)"
            />
            <circle
              cx={titik.fx * PETA_LEBAR}
              cy={titik.fy * PETA_TINGGI}
              r="6"
              fill="#f59e0b"
              stroke="#fff7ed"
              strokeWidth="2"
            />
          </g>
        )}
      </svg>
      <figcaption className="dexter-fieldset-note">
        Peta skematis untuk penyaringan awal, bukan batas wilayah resmi dan bukan
        peta bahaya. Klik peta dengan penunjuk, atau gunakan tombol titik contoh
        dan isi koordinat manual dengan papan ketik. Status bahaya diisi pengguna
        dari sumber resmi.
      </figcaption>
      <div className="tanah-presets" aria-label="Titik koordinat contoh">
        {TITIK_CONTOH.map((titikContoh) => (
          <button
            key={titikContoh.nama}
            type="button"
            className="tanah-preset-button"
            onClick={() => onPilih(titikContoh.lat, titikContoh.lon)}
          >
            {titikContoh.nama}
          </button>
        ))}
      </div>
    </figure>
  );
}

export default function Tanah() {
  const [form, setForm] = useState<SoilFormValues>(initialSoilForm);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [sources, setSources] = useState<SourceOut[]>([]);
  const [sourcesError, setSourcesError] = useState<string | null>(null);
  const [result, setResult] = useState<GeotechScreeningOut | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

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
                onChange={(event) => update({ provinsi: event.target.value })}
              />
              {errors.provinsi && <small className="field-error">{errors.provinsi}</small>}
            </label>
            <label>
              <span>Kabupaten / Kota</span>
              <input
                type="text"
                aria-invalid={Boolean(errors.kabupaten)}
                onChange={(event) => update({ kabupaten: event.target.value })}
              />
              {errors.kabupaten && (
                <small className="field-error">{errors.kabupaten}</small>
              )}
            </label>
            <label>
              <span>Latitude (derajat, -90 s.d. 90)</span>
              <input
                type="text"
                inputMode="decimal"
                aria-invalid={Boolean(errors.latitude)}
                onChange={(event) => update({ latitude: event.target.value })}
              />
              {errors.latitude && <small className="field-error">{errors.latitude}</small>}
            </label>
            <label>
              <span>Longitude (derajat, -180 s.d. 180)</span>
              <input
                type="text"
                inputMode="decimal"
                aria-invalid={Boolean(errors.longitude)}
                onChange={(event) => update({ longitude: event.target.value })}
              />
              {errors.longitude && (
                <small className="field-error">{errors.longitude}</small>
              )}
            </label>
            <label>
              <span>Jumlah lantai (untuk skrining pondasi)</span>
              <input
                type="text"
                inputMode="numeric"
                aria-invalid={Boolean(errors.jumlah_lantai)}
                onChange={(event) => update({ jumlah_lantai: event.target.value })}
              />
              {errors.jumlah_lantai && (
                <small className="field-error">{errors.jumlah_lantai}</small>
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
                    value={form.sondir_qc}
                    onChange={(event) => update({ sondir_qc: event.target.value })}
                  />
                  {errors.sondir_qc && (
                    <small className="field-error">{errors.sondir_qc}</small>
                  )}
                </label>
                <label>
                  <span>Kedalaman sondir (m)</span>
                  <input
                    type="text"
                    inputMode="decimal"
                    aria-invalid={Boolean(errors.sondir_kedalaman)}
                    value={form.sondir_kedalaman}
                    onChange={(event) =>
                      update({ sondir_kedalaman: event.target.value })
                    }
                  />
                  {errors.sondir_kedalaman && (
                    <small className="field-error">{errors.sondir_kedalaman}</small>
                  )}
                </label>
                <label>
                  <span>Boring SPT N</span>
                  <input
                    type="text"
                    inputMode="numeric"
                    aria-invalid={Boolean(errors.boring_spt)}
                    value={form.boring_spt}
                    onChange={(event) => update({ boring_spt: event.target.value })}
                  />
                  {errors.boring_spt && (
                    <small className="field-error">{errors.boring_spt}</small>
                  )}
                </label>
                <label>
                  <span>Kedalaman boring (m)</span>
                  <input
                    type="text"
                    inputMode="decimal"
                    aria-invalid={Boolean(errors.boring_kedalaman)}
                    value={form.boring_kedalaman}
                    onChange={(event) =>
                      update({ boring_kedalaman: event.target.value })
                    }
                  />
                  {errors.boring_kedalaman && (
                    <small className="field-error">{errors.boring_kedalaman}</small>
                  )}
                </label>
                <label>
                  <span>Muka air tanah (m, kedalaman)</span>
                  <input
                    type="text"
                    inputMode="decimal"
                    aria-invalid={Boolean(errors.muka_air_tanah)}
                    value={form.muka_air_tanah}
                    onChange={(event) =>
                      update({ muka_air_tanah: event.target.value })
                    }
                  />
                  {errors.muka_air_tanah && (
                    <small className="field-error">{errors.muka_air_tanah}</small>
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
                        aria-invalid={Boolean(errors["status_${jenis}"])}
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
                        aria-invalid={Boolean(errors["catatan_${jenis}"])}
                        value={form.catatan_bahaya[jenis]}
                        onChange={(event) => ubahCatatan(jenis, event.target.value)}
                      />
                      {errors[`catatan_${jenis}`] && (
                        <small className="field-error">
                          {errors[`catatan_${jenis}`]}
                        </small>
                      )}
                      {errors[`status_${jenis}`] && (
                        <small className="field-error">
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
