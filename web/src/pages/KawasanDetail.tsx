import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import {
  apiUrl,
  attachKawasanUnit,
  attachZonaUnit,
  deleteKawasan,
  deleteKoneksi,
  deleteZona,
  describeApiError,
  detachKawasanUnit,
  detachZonaUnit,
  exportKawasan,
  getKawasan,
  getKawasanPetaSvg,
  getProjects,
  importKawasan,
  postKawasanUnit,
  postKoneksi,
  postZona,
  putKawasan,
  putZona,
} from "../api";
import { useAuth } from "../auth";
import Alert from "../components/Alert";
import PageHeader from "../components/PageHeader";
import PetaKawasan from "../components/PetaKawasan";
import { formatAngka, formatRupiah } from "../format";
import {
  JENIS_KONEKSI,
  JENIS_ZONA,
  labelJenisKawasan,
  labelJenisKoneksi,
  labelJenisZona,
  validateKawasanForm,
  validateZonaForm,
} from "../kawasan";
import { validateProjectForm } from "../project";
import type {
  JenisKoneksi,
  KawasanImporIn,
  KawasanIn,
  KawasanOut,
  ProjectIn,
  ProjectSummaryOut,
  UnitRingkasOut,
  ZonaIn,
  ZonaOut,
} from "../types";
import { KawasanForm } from "./Kawasan";

const FUNGSI_OPTIONS = [
  { value: "rumah_tinggal", label: "Rumah tinggal" },
  { value: "komersial", label: "Komersial" },
  { value: "industri", label: "Industri" },
  { value: "publik", label: "Publik" },
];

const UNIT_KOSONG: ProjectIn = {
  nama: "",
  fungsi: "publik",
  provinsi: "",
  kabupaten: "",
  luas_m2: 100,
  jumlah_lantai: 1,
  tinggi_lantai_m: 3.2,
  sistem_struktur: "rangka_beton",
  catatan: "",
};

const ZONA_KOSONG: ZonaIn = {
  nama: "",
  jenis: "pendidikan",
  luas_m2: null,
  posisi_x: null,
  posisi_y: null,
  catatan: "",
};

interface FormKoneksi {
  zona_a: string;
  zona_b: string;
  jenis: JenisKoneksi;
  catatan: string;
}

const KONEKSI_KOSONG: FormKoneksi = {
  zona_a: "",
  zona_b: "",
  jenis: "jalan_lingkungan",
  catatan: "",
};

function bacaAngka(raw: string): number {
  return raw.trim() === "" ? Number.NaN : Number(raw);
}

function bacaAngkaOpsional(raw: string): number | null {
  if (raw.trim() === "") {
    return null;
  }
  const nilai = Number(raw);
  return Number.isFinite(nilai) ? nilai : Number.NaN;
}

function tampilAngkaOpsional(nilai: number | null): number | string {
  return nilai !== null && Number.isFinite(nilai) ? nilai : "";
}

function tampilAngka(nilai: number): number | string {
  return Number.isFinite(nilai) ? nilai : "";
}

function unduhJson(namaBerkas: string, data: unknown): void {
  if (typeof document === "undefined") {
    return;
  }
  const blob = new Blob([JSON.stringify(data, null, 2)], {
    type: "application/json",
  });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = namaBerkas;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

export default function KawasanDetail() {
  const { id } = useParams<{ id: string }>();
  const kawasanId = id ?? "";
  const navigate = useNavigate();
  const { user } = useAuth();

  const [detail, setDetail] = useState<KawasanOut | null>(null);
  const [petaSvg, setPetaSvg] = useState<string | null>(null);
  const [petaError, setPetaError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [aksiError, setAksiError] = useState<string | null>(null);
  const [pesan, setPesan] = useState<string | null>(null);

  const [editKawasan, setEditKawasan] = useState(false);
  const [formKawasan, setFormKawasan] = useState<KawasanIn>({
    nama: "",
    jenis: "lainnya",
    alamat: "",
    provinsi: "",
    kabupaten: "",
    luas_tanah_m2: null,
    catatan: "",
  });
  const [errorsKawasan, setErrorsKawasan] = useState<Record<string, string>>({});

  const [formUnit, setFormUnit] = useState<ProjectIn>(UNIT_KOSONG);
  const [errorsUnit, setErrorsUnit] = useState<Record<string, string>>({});

  const [proyekMandiri, setProyekMandiri] = useState<ProjectSummaryOut[] | null>(null);
  const [pilihProyek, setPilihProyek] = useState("");
  const [errorsTempel, setErrorsTempel] = useState<string | null>(null);

  const [formZona, setFormZona] = useState<ZonaIn>(ZONA_KOSONG);
  const [errorsZona, setErrorsZona] = useState<Record<string, string>>({});
  const [editZonaId, setEditZonaId] = useState<number | null>(null);
  const [hapusZonaId, setHapusZonaId] = useState<number | null>(null);

  const [formKoneksi, setFormKoneksi] = useState<FormKoneksi>(KONEKSI_KOSONG);
  const [errorsKoneksi, setErrorsKoneksi] = useState<Record<string, string>>({});

  const [imporError, setImporError] = useState<string | null>(null);
  const [konfirmasiHapus, setKonfirmasiHapus] = useState(false);

  const muat = useCallback(async () => {
    if (!kawasanId) {
      return;
    }
    try {
      const data = await getKawasan(kawasanId);
      setDetail(data);
      setError(null);
      try {
        const svg = await getKawasanPetaSvg(kawasanId);
        setPetaSvg(svg);
        setPetaError(null);
      } catch (caught) {
        setPetaError(describeApiError(caught));
      }
    } catch (caught) {
      setError(describeApiError(caught));
    } finally {
      setLoading(false);
    }
  }, [kawasanId]);

  const muatProyekMandiri = useCallback(async () => {
    try {
      setProyekMandiri(await getProjects());
    } catch {
      setProyekMandiri(null);
    }
  }, []);

  useEffect(() => {
    if (!user) {
      setLoading(false);
      setDetail(null);
      return;
    }
    setLoading(true);
    void muat();
  }, [user, muat]);

  useEffect(() => {
    if (!user) {
      setProyekMandiri(null);
      return;
    }
    void muatProyekMandiri();
  }, [user, muatProyekMandiri]);

  const jalankanAksi = async (aksi: () => Promise<void>, pesanSukses?: string) => {
    setBusy(true);
    setAksiError(null);
    setPesan(null);
    try {
      await aksi();
      if (pesanSukses) {
        setPesan(pesanSukses);
      }
      await muat();
    } catch (caught) {
      setAksiError(describeApiError(caught));
    } finally {
      setBusy(false);
    }
  };

  const mulaiUbahKawasan = () => {
    if (!detail) {
      return;
    }
    setFormKawasan({
      nama: detail.nama,
      jenis: detail.jenis as KawasanIn["jenis"],
      alamat: detail.alamat,
      provinsi: detail.provinsi,
      kabupaten: detail.kabupaten,
      luas_tanah_m2: detail.luas_tanah_m2,
      catatan: detail.catatan,
    });
    setErrorsKawasan({});
    setEditKawasan(true);
  };

  const simpanKawasan = async () => {
    const hasil = validateKawasanForm(formKawasan);
    setErrorsKawasan(hasil.errors);
    if (!hasil.valid) {
      return;
    }
    setBusy(true);
    setAksiError(null);
    setPesan(null);
    try {
      await putKawasan(kawasanId, formKawasan);
      setEditKawasan(false);
      setPesan("Data kawasan diperbarui. Lokasi seluruh unit ikut diperbarui.");
      await muat();
    } catch (caught) {
      setAksiError(describeApiError(caught));
    } finally {
      setBusy(false);
    }
  };

  const tambahUnit = async () => {
    if (!detail) {
      return;
    }
    const payload: ProjectIn = {
      ...formUnit,
      provinsi: detail.provinsi,
      kabupaten: detail.kabupaten,
    };
    const hasil = validateProjectForm(payload);
    setErrorsUnit(hasil.errors);
    if (!hasil.valid) {
      return;
    }
    await jalankanAksi(async () => {
      await postKawasanUnit(kawasanId, payload);
      setFormUnit((prev) => ({ ...UNIT_KOSONG, fungsi: prev.fungsi }));
    }, "Unit bangunan ditambahkan ke kawasan.");
  };

  const tempelProyek = async () => {
    if (!pilihProyek) {
      setErrorsTempel("Pilih proyek mandiri lebih dulu.");
      return;
    }
    setErrorsTempel(null);
    await jalankanAksi(async () => {
      await attachKawasanUnit(kawasanId, pilihProyek);
      setPilihProyek("");
      await muatProyekMandiri();
    }, "Proyek ditempel sebagai unit kawasan.");
  };

  const lepasUnit = async (unitId: number, nama: string) => {
    await jalankanAksi(async () => {
      await detachKawasanUnit(kawasanId, unitId);
      await muatProyekMandiri();
    }, `Unit ${nama} dilepas; proyeknya tetap tersimpan sebagai proyek mandiri.`);
  };

  const pindahZona = async (unit: UnitRingkasOut, nilai: string) => {
    if (nilai === "" && unit.zona_id === null) {
      return;
    }
    await jalankanAksi(async () => {
      if (nilai === "") {
        if (unit.zona_id !== null) {
          await detachZonaUnit(kawasanId, unit.zona_id, unit.id);
        }
      } else {
        await attachZonaUnit(kawasanId, Number(nilai), unit.id);
      }
    }, `Zona unit ${unit.nama} diperbarui.`);
  };

  const mulaiUbahZona = (zona: ZonaOut) => {
    setFormZona({
      nama: zona.nama,
      jenis: zona.jenis as ZonaIn["jenis"],
      luas_m2: zona.luas_m2,
      posisi_x: zona.posisi_x,
      posisi_y: zona.posisi_y,
      catatan: zona.catatan,
    });
    setErrorsZona({});
    setEditZonaId(zona.id);
  };

  const batalUbahZona = () => {
    setFormZona(ZONA_KOSONG);
    setErrorsZona({});
    setEditZonaId(null);
  };

  const simpanZona = async () => {
    const hasil = validateZonaForm(formZona);
    setErrorsZona(hasil.errors);
    if (!hasil.valid) {
      return;
    }
    const sedangUbah = editZonaId !== null;
    await jalankanAksi(async () => {
      if (editZonaId !== null) {
        await putZona(kawasanId, editZonaId, formZona);
      } else {
        await postZona(kawasanId, formZona);
      }
      batalUbahZona();
    }, sedangUbah ? "Zona diperbarui." : "Zona ditambahkan.");
  };

  const hapusZona = async (zona: ZonaOut) => {
    await jalankanAksi(async () => {
      await deleteZona(kawasanId, zona.id);
      setHapusZonaId(null);
      if (editZonaId === zona.id) {
        batalUbahZona();
      }
    }, `Zona ${zona.nama} dihapus; unit di dalamnya tetap menjadi unit kawasan.`);
  };

  const simpanKoneksi = async () => {
    const errors: Record<string, string> = {};
    if (!formKoneksi.zona_a) {
      errors.zona_a = "Pilih zona pertama.";
    }
    if (!formKoneksi.zona_b) {
      errors.zona_b = "Pilih zona kedua.";
    }
    if (
      formKoneksi.zona_a &&
      formKoneksi.zona_b &&
      formKoneksi.zona_a === formKoneksi.zona_b
    ) {
      errors.zona_b = "Zona A dan Zona B tidak boleh sama.";
    }
    setErrorsKoneksi(errors);
    if (Object.keys(errors).length > 0) {
      return;
    }
    await jalankanAksi(async () => {
      await postKoneksi(kawasanId, {
        zona_a: Number(formKoneksi.zona_a),
        zona_b: Number(formKoneksi.zona_b),
        jenis: formKoneksi.jenis,
        catatan: formKoneksi.catatan,
      });
      setFormKoneksi(KONEKSI_KOSONG);
    }, "Koneksi antarzona ditambahkan.");
  };

  const hapusKoneksi = async (koneksiId: number) => {
    await jalankanAksi(
      () => deleteKoneksi(kawasanId, koneksiId),
      "Koneksi antarzona dihapus.",
    );
  };

  const ekspor = async () => {
    setBusy(true);
    setAksiError(null);
    setPesan(null);
    try {
      const data = await exportKawasan(kawasanId);
      unduhJson(`kawasan-dexter-${kawasanId}.json`, data);
      setPesan("Berkas ekspor JSON kawasan diunduh.");
    } catch (caught) {
      setAksiError(describeApiError(caught));
    } finally {
      setBusy(false);
    }
  };

  const imporBerkas = async (file: File) => {
    setImporError(null);
    setAksiError(null);
    try {
      const teks = await file.text();
      const parsed = JSON.parse(teks) as unknown;
      const hasil = await importKawasan(parsed as KawasanImporIn);
      navigate(`/kawasan/${hasil.id}`);
    } catch (caught) {
      setImporError(
        caught instanceof SyntaxError
          ? "Berkas bukan JSON yang valid."
          : describeApiError(caught),
      );
    }
  };

  const hapusKawasan = async () => {
    setBusy(true);
    setAksiError(null);
    try {
      await deleteKawasan(kawasanId);
      navigate("/kawasan");
    } catch (caught) {
      setAksiError(describeApiError(caught));
    } finally {
      setBusy(false);
    }
  };

  if (!user) {
    return (
      <div className="dexter-page">
        <PageHeader
          eyebrow="Kawasan"
          title="Detail kawasan"
          lede="Data tapak, unit bangunan, zona, konektivitas antarzona, peta skematis 2D, dan ringkasan agregat kawasan."
        />
        <section className="panel">
          <h2>Masuk untuk mengelola kawasan</h2>
          <p className="dexter-fieldset-note">
            Masuk ke akun untuk mengelola kawasan multi-unit beserta unit, zona,
            koneksi, peta, dan ringkasannya.{" "}
            <Link to="/masuk">Masuk</Link> atau <Link to="/daftar">daftar akun</Link>.
          </p>
        </section>
        <Link to="/kawasan" className="back-link">
          ← Kembali ke daftar kawasan
        </Link>
      </div>
    );
  }

  if (loading) {
    return (
      <div className="dexter-page">
        <PageHeader
          eyebrow="Kawasan"
          title="Detail kawasan"
          lede="Memuat data kawasan…"
        />
        <p className="empty-state">Memuat kawasan…</p>
      </div>
    );
  }

  if (error || !detail) {
    return (
      <div className="dexter-page">
        <PageHeader
          eyebrow="Kawasan"
          title="Detail kawasan"
          lede="Data kawasan tidak dapat dimuat."
        />
        <Alert>{error ?? "Kawasan tidak ditemukan."}</Alert>
        <Link to="/kawasan" className="back-link">
          ← Kembali ke daftar kawasan
        </Link>
      </div>
    );
  }

  const namaZona = new Map(detail.zona.map((zona) => [zona.id, zona.nama]));
  const zonaAkanDihapus =
    hapusZonaId === null
      ? null
      : detail.zona.find((zona) => zona.id === hapusZonaId) ?? null;
  const kandidatProyek = (proyekMandiri ?? []).filter(
    (proyek) =>
      !proyek.kawasan_id &&
      proyek.provinsi === detail.provinsi &&
      proyek.kabupaten === detail.kabupaten,
  );

  return (
    <div className="dexter-page">
      <PageHeader
        eyebrow="Kawasan multi-unit"
        title={detail.nama}
        lede={`${labelJenisKawasan(detail.jenis)} · ${detail.kabupaten}, ${detail.provinsi}`}
        notes={
          <p className="dexter-disclaimer">
            <strong>Perkiraan awal.</strong> {detail.disclaimer} Total kawasan
            memakai harga contoh bawaan, bukan harga wilayah; buka RAB tiap unit
            untuk harga daerah yang bersumber dan bertanggal.
          </p>
        }
      />

      <Link to="/kawasan" className="back-link">
        ← Kembali ke daftar kawasan
      </Link>

      {pesan && (
        <p className="dexter-fieldset-note" role="status">
          {pesan}
        </p>
      )}
      {aksiError && <Alert title="Aksi kawasan">{aksiError}</Alert>}

      <section className="panel" aria-label="Data tapak kawasan">
        <h2>Data tapak</h2>
        <dl className="dexter-summary">
          <dt>Jenis kawasan</dt>
          <dd>{labelJenisKawasan(detail.jenis)}</dd>
          <dt>Lokasi</dt>
          <dd>
            {detail.kabupaten}, {detail.provinsi}
          </dd>
          <dt>Alamat</dt>
          <dd>{detail.alamat || "Belum diisi."}</dd>
          <dt>Luas tanah</dt>
          <dd>
            {detail.luas_tanah_m2 !== null
              ? `${formatAngka(detail.luas_tanah_m2)} m²`
              : "Belum diketahui."}
          </dd>
          <dt>Catatan</dt>
          <dd>{detail.catatan || "Belum ada catatan."}</dd>
        </dl>
        <button
          type="button"
          className="dexter-button-secondary"
          disabled={busy}
          onClick={() => (editKawasan ? setEditKawasan(false) : mulaiUbahKawasan())}
        >
          {editKawasan ? "Tutup form ubah" : "Ubah data kawasan"}
        </button>
        {editKawasan && (
          <div className="kawasan-form-wrap">
            <h3>Ubah data kawasan</h3>
            <p className="dexter-fieldset-note">
              Mengubah provinsi atau kabupaten/kota ikut memperbarui lokasi
              seluruh unit di kawasan ini.
            </p>
            <KawasanForm
              nilai={formKawasan}
              errors={errorsKawasan}
              onChange={(patch) =>
                setFormKawasan((prev) => ({ ...prev, ...patch }))
              }
              onSubmit={() => void simpanKawasan()}
              saving={busy}
              teksTombol="Simpan perubahan kawasan"
            />
          </div>
        )}
      </section>

      <section className="panel" aria-label="Ringkasan agregat kawasan">
        <h2>Ringkasan agregat kawasan</h2>
        <dl className="dexter-summary kawasan-agregat">
          <dt>Jumlah unit</dt>
          <dd>{detail.jumlah_unit}</dd>
          <dt>Jumlah zona</dt>
          <dd>{detail.jumlah_zona}</dd>
          <dt>Total luas lantai</dt>
          <dd>{formatAngka(detail.luas_lantai_total_m2)} m²</dd>
          <dt>Perkiraan RAB contoh</dt>
          <dd>
            {formatRupiah(detail.perkiraan_rab_total)}{" "}
            <span className="status-pill">{detail.label}</span>
          </dd>
        </dl>

        {detail.peringatan.length > 0 && (
          <>
            <h3>Peringatan</h3>
            <ul className="dexter-list-bullet">
              {detail.peringatan.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </>
        )}
        {detail.data_hilang.length > 0 && (
          <>
            <h3>Data yang masih hilang</h3>
            <ul className="dexter-list-bullet">
              {detail.data_hilang.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </>
        )}

        <h3>Ringkasan per zona</h3>
        {detail.zona.length === 0 ? (
          <p className="dexter-fieldset-note">
            Belum ada zona. Tambahkan zona di bagian bawah untuk mengelompokkan
            unit menurut fungsi.
          </p>
        ) : (
          <div className="dexter-table-wrap">
            <table className="dexter-table">
              <caption className="sr-only">
                Ringkasan luas lantai dan perkiraan RAB per zona
              </caption>
              <thead>
                <tr>
                  <th scope="col">Zona</th>
                  <th scope="col">Jenis</th>
                  <th scope="col">Unit</th>
                  <th scope="col">Luas lantai (m²)</th>
                  <th scope="col">Perkiraan RAB contoh</th>
                </tr>
              </thead>
              <tbody>
                {detail.zona.map((zona) => (
                  <tr key={zona.id}>
                    <td>{zona.nama}</td>
                    <td>{labelJenisZona(zona.jenis)}</td>
                    <td>{zona.jumlah_unit}</td>
                    <td>{formatAngka(zona.luas_lantai_m2)}</td>
                    <td>{formatRupiah(zona.perkiraan_rab)}</td>
                  </tr>
                ))}
                <tr>
                  <td>
                    <strong>Total kawasan</strong>
                  </td>
                  <td />
                  <td>{detail.jumlah_unit}</td>
                  <td>{formatAngka(detail.luas_lantai_total_m2)}</td>
                  <td>{formatRupiah(detail.perkiraan_rab_total)}</td>
                </tr>
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="panel" aria-label="Peta skematis kawasan">
        <h2>Peta skematis 2D</h2>
        <PetaKawasan
          svg={petaSvg}
          nama={detail.nama}
          loading={busy && !petaSvg}
          error={petaError}
        />
      </section>

      <section className="panel" aria-label="Unit bangunan kawasan">
        <h2>Unit bangunan ({detail.jumlah_unit})</h2>
        {detail.unit.length === 0 ? (
          <p className="dexter-fieldset-note">
            Belum ada unit bangunan. Tambahkan unit baru atau tempel proyek
            mandiri yang lokasinya sama.
          </p>
        ) : (
          <div className="dexter-table-wrap">
            <table className="dexter-table">
              <caption className="sr-only">Daftar unit bangunan kawasan</caption>
              <thead>
                <tr>
                  <th scope="col">Nama unit</th>
                  <th scope="col">Fungsi</th>
                  <th scope="col">Zona</th>
                  <th scope="col">Luas lantai (m²)</th>
                  <th scope="col">Perkiraan RAB contoh</th>
                  <th scope="col">Aksi</th>
                </tr>
              </thead>
              <tbody>
                {detail.unit.map((unit) => (
                  <tr key={unit.id}>
                    <td>
                      <Link to={`/proyek/${unit.id}`}>{unit.nama}</Link>
                    </td>
                    <td>{unit.fungsi}</td>
                    <td>
                      <label>
                        <span className="sr-only">Zona unit {unit.nama}</span>
                        <select
                          value={unit.zona_id ?? ""}
                          disabled={busy}
                          onChange={(event) =>
                            void pindahZona(unit, event.target.value)
                          }
                        >
                          <option value="">Belum di zona</option>
                          {detail.zona.map((zona) => (
                            <option key={zona.id} value={zona.id}>
                              {zona.nama}
                            </option>
                          ))}
                        </select>
                      </label>
                    </td>
                    <td>{formatAngka(unit.luas_lantai_m2)}</td>
                    <td>{formatRupiah(unit.perkiraan_rab)}</td>
                    <td>
                      <button
                        type="button"
                        className="dexter-button-tertiary"
                        disabled={busy}
                        onClick={() => void lepasUnit(unit.id, unit.nama)}
                      >
                        Lepas
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <h3>Tambah unit baru</h3>
        <p className="dexter-fieldset-note">
          Unit baru tetap proyek Dexter biasa: RAB, laporan, analisis, dan ruang
          kerjanya dibuka lewat halaman proyek masing-masing. Lokasi provinsi dan
          kabupaten/kota mengikuti kawasan.
        </p>
        <form
          className="dexter-form kawasan-form"
          onSubmit={(event) => {
            event.preventDefault();
            void tambahUnit();
          }}
        >
          <label>
            <span>Nama unit</span>
            <input
              type="text"
              aria-invalid={Boolean(errorsUnit.nama)}
              aria-describedby={errorsUnit.nama ? "unit-nama-error" : undefined}
              value={formUnit.nama}
              onChange={(event) =>
                setFormUnit((prev) => ({ ...prev, nama: event.target.value }))
              }
            />
            {errorsUnit.nama && (
              <small id="unit-nama-error" className="field-error">
                {errorsUnit.nama}
              </small>
            )}
          </label>

          <label>
            <span>Fungsi bangunan</span>
            <select
              value={formUnit.fungsi}
              onChange={(event) =>
                setFormUnit((prev) => ({ ...prev, fungsi: event.target.value }))
              }
            >
              {FUNGSI_OPTIONS.map((opsi) => (
                <option key={opsi.value} value={opsi.value}>
                  {opsi.label}
                </option>
              ))}
            </select>
          </label>

          <label>
            <span>Provinsi (mengikuti kawasan)</span>
            <input type="text" value={detail.provinsi} readOnly />
          </label>

          <label>
            <span>Kabupaten / Kota (mengikuti kawasan)</span>
            <input type="text" value={detail.kabupaten} readOnly />
          </label>

          <label>
            <span>Luas unit (m²)</span>
            <input
              type="number"
              min={0}
              step={1}
              aria-invalid={Boolean(errorsUnit.luas_m2)}
              aria-describedby={errorsUnit.luas_m2 ? "unit-luas-error" : undefined}
              value={tampilAngka(formUnit.luas_m2)}
              onChange={(event) =>
                setFormUnit((prev) => ({
                  ...prev,
                  luas_m2: bacaAngka(event.target.value),
                }))
              }
            />
            {errorsUnit.luas_m2 && (
              <small id="unit-luas-error" className="field-error">
                {errorsUnit.luas_m2}
              </small>
            )}
          </label>

          <label>
            <span>Jumlah lantai</span>
            <input
              type="number"
              min={1}
              step={1}
              aria-invalid={Boolean(errorsUnit.jumlah_lantai)}
              aria-describedby={
                errorsUnit.jumlah_lantai ? "unit-lantai-error" : undefined
              }
              value={tampilAngka(formUnit.jumlah_lantai)}
              onChange={(event) =>
                setFormUnit((prev) => ({
                  ...prev,
                  jumlah_lantai: bacaAngka(event.target.value),
                }))
              }
            />
            {errorsUnit.jumlah_lantai && (
              <small id="unit-lantai-error" className="field-error">
                {errorsUnit.jumlah_lantai}
              </small>
            )}
          </label>

          <label>
            <span>Tinggi lantai (m)</span>
            <input
              type="number"
              min={0}
              step={0.1}
              aria-invalid={Boolean(errorsUnit.tinggi_lantai_m)}
              aria-describedby={
                errorsUnit.tinggi_lantai_m ? "unit-tinggi-error" : undefined
              }
              value={tampilAngka(formUnit.tinggi_lantai_m)}
              onChange={(event) =>
                setFormUnit((prev) => ({
                  ...prev,
                  tinggi_lantai_m: bacaAngka(event.target.value),
                }))
              }
            />
            {errorsUnit.tinggi_lantai_m && (
              <small id="unit-tinggi-error" className="field-error">
                {errorsUnit.tinggi_lantai_m}
              </small>
            )}
          </label>

          <label>
            <span>Sistem struktur</span>
            <input
              type="text"
              aria-invalid={Boolean(errorsUnit.sistem_struktur)}
              aria-describedby={
                errorsUnit.sistem_struktur ? "unit-struktur-error" : undefined
              }
              value={formUnit.sistem_struktur}
              onChange={(event) =>
                setFormUnit((prev) => ({
                  ...prev,
                  sistem_struktur: event.target.value,
                }))
              }
            />
            {errorsUnit.sistem_struktur && (
              <small id="unit-struktur-error" className="field-error">
                {errorsUnit.sistem_struktur}
              </small>
            )}
          </label>

          <label className="dexter-form-full">
            <span>Catatan unit (opsional)</span>
            <textarea
              rows={2}
              value={formUnit.catatan}
              onChange={(event) =>
                setFormUnit((prev) => ({ ...prev, catatan: event.target.value }))
              }
            />
          </label>

          <button type="submit" disabled={busy}>
            {busy ? "Menyimpan…" : "Tambah unit"}
          </button>
        </form>

        <h3>Tempel proyek mandiri</h3>
        {kandidatProyek.length === 0 ? (
          <p className="dexter-fieldset-note">
            Tidak ada proyek mandiri lain di lokasi {detail.kabupaten},{" "}
            {detail.provinsi}. Proyek yang sudah menjadi unit kawasan lain harus
            dilepas dulu dari kawasan asalnya.
          </p>
        ) : (
          <div className="inline-fields">
            <label>
              <span>Proyek mandiri berlokasi sama</span>
              <select
                value={pilihProyek}
                onChange={(event) => setPilihProyek(event.target.value)}
              >
                <option value="">Pilih proyek…</option>
                {kandidatProyek.map((proyek) => (
                  <option key={proyek.id} value={proyek.id}>
                    {proyek.nama} ({formatAngka(proyek.luas_m2)} m²)
                  </option>
                ))}
              </select>
            </label>
            <button
              type="button"
              className="dexter-button-secondary"
              disabled={busy}
              onClick={() => void tempelProyek()}
            >
              Tempel sebagai unit
            </button>
          </div>
        )}
        {errorsTempel && <p className="field-error">{errorsTempel}</p>}
      </section>

      <section className="panel" aria-label="Zona kawasan">
        <h2>Zona kawasan ({detail.jumlah_zona})</h2>
        {detail.zona.length === 0 ? (
          <p className="dexter-fieldset-note">
            Belum ada zona. Zona mengelompokkan unit menurut fungsi lingkungan
            (pendidikan, permukiman, komersial, pelayanan, rekreasi,
            infrastruktur).
          </p>
        ) : (
          <div className="dexter-table-wrap">
            <table className="dexter-table">
              <caption className="sr-only">Daftar zona kawasan</caption>
              <thead>
                <tr>
                  <th scope="col">Nama zona</th>
                  <th scope="col">Jenis</th>
                  <th scope="col">Luas zona (m²)</th>
                  <th scope="col">Posisi skematis</th>
                  <th scope="col">Unit</th>
                  <th scope="col">Perkiraan RAB contoh</th>
                  <th scope="col">Aksi</th>
                </tr>
              </thead>
              <tbody>
                {detail.zona.map((zona) => (
                  <tr key={zona.id}>
                    <td>{zona.nama}</td>
                    <td>{labelJenisZona(zona.jenis)}</td>
                    <td>
                      {zona.luas_m2 !== null
                        ? formatAngka(zona.luas_m2)
                        : "Belum diketahui"}
                    </td>
                    <td>
                      {zona.posisi_x !== null && zona.posisi_y !== null
                        ? `${formatAngka(zona.posisi_x, 0)}, ${formatAngka(zona.posisi_y, 0)}`
                        : "Belum ditentukan"}
                    </td>
                    <td>{zona.jumlah_unit}</td>
                    <td>{formatRupiah(zona.perkiraan_rab)}</td>
                    <td className="kawasan-aksi-sel">
                      <button
                        type="button"
                        className="dexter-button-tertiary"
                        disabled={busy}
                        onClick={() => mulaiUbahZona(zona)}
                      >
                        Ubah zona {zona.nama}
                      </button>
                      <button
                        type="button"
                        className="dexter-button-tertiary"
                        disabled={busy}
                        onClick={() => setHapusZonaId(zona.id)}
                      >
                        Hapus zona {zona.nama}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {zonaAkanDihapus && (
          <div className="kawasan-konfirmasi" role="alert">
            <p>
              Hapus zona {zonaAkanDihapus.nama}? Unit di dalamnya tetap menjadi
              unit kawasan tanpa zona. Koneksi antarzona yang terkait ikut
              terhapus.
            </p>
            <button
              type="button"
              className="dexter-button-secondary"
              disabled={busy}
              onClick={() => void hapusZona(zonaAkanDihapus)}
            >
              Ya, hapus zona
            </button>
            <button
              type="button"
              className="dexter-button-tertiary"
              disabled={busy}
              onClick={() => setHapusZonaId(null)}
            >
              Batal hapus zona
            </button>
          </div>
        )}

        <h3>{editZonaId !== null ? "Ubah zona" : "Tambah zona"}</h3>
        <form
          className="dexter-form kawasan-form"
          onSubmit={(event) => {
            event.preventDefault();
            void simpanZona();
          }}
        >
          <label>
            <span>Nama zona</span>
            <input
              type="text"
              aria-invalid={Boolean(errorsZona.nama)}
              aria-describedby={errorsZona.nama ? "zona-nama-error" : undefined}
              value={formZona.nama}
              onChange={(event) =>
                setFormZona((prev) => ({ ...prev, nama: event.target.value }))
              }
            />
            {errorsZona.nama && (
              <small id="zona-nama-error" className="field-error">
                {errorsZona.nama}
              </small>
            )}
          </label>

          <label>
            <span>Jenis zona</span>
            <select
              aria-invalid={Boolean(errorsZona.jenis)}
              aria-describedby={errorsZona.jenis ? "zona-jenis-error" : undefined}
              value={formZona.jenis}
              onChange={(event) =>
                setFormZona((prev) => ({
                  ...prev,
                  jenis: event.target.value as ZonaIn["jenis"],
                }))
              }
            >
              {JENIS_ZONA.map((opsi) => (
                <option key={opsi.nilai} value={opsi.nilai}>
                  {opsi.label}
                </option>
              ))}
            </select>
            {errorsZona.jenis && (
              <small id="zona-jenis-error" className="field-error">
                {errorsZona.jenis}
              </small>
            )}
          </label>

          <label>
            <span>Luas zona (m², opsional)</span>
            <input
              type="number"
              min={0}
              step={1}
              aria-invalid={Boolean(errorsZona.luas_m2)}
              aria-describedby={errorsZona.luas_m2 ? "zona-luas-error" : undefined}
              value={tampilAngkaOpsional(formZona.luas_m2)}
              onChange={(event) =>
                setFormZona((prev) => ({
                  ...prev,
                  luas_m2: bacaAngkaOpsional(event.target.value),
                }))
              }
            />
            {errorsZona.luas_m2 && (
              <small id="zona-luas-error" className="field-error">
                {errorsZona.luas_m2}
              </small>
            )}
          </label>

          <label>
            <span>Posisi X skematis (0–100)</span>
            <input
              type="number"
              min={0}
              max={100}
              step={1}
              aria-invalid={Boolean(errorsZona.posisi_x)}
              aria-describedby={errorsZona.posisi_x ? "zona-x-error" : undefined}
              value={tampilAngkaOpsional(formZona.posisi_x)}
              onChange={(event) =>
                setFormZona((prev) => ({
                  ...prev,
                  posisi_x: bacaAngkaOpsional(event.target.value),
                }))
              }
            />
            {errorsZona.posisi_x && (
              <small id="zona-x-error" className="field-error">
                {errorsZona.posisi_x}
              </small>
            )}
          </label>

          <label>
            <span>Posisi Y skematis (0–100)</span>
            <input
              type="number"
              min={0}
              max={100}
              step={1}
              aria-invalid={Boolean(errorsZona.posisi_y)}
              aria-describedby={errorsZona.posisi_y ? "zona-y-error" : undefined}
              value={tampilAngkaOpsional(formZona.posisi_y)}
              onChange={(event) =>
                setFormZona((prev) => ({
                  ...prev,
                  posisi_y: bacaAngkaOpsional(event.target.value),
                }))
              }
            />
            {errorsZona.posisi_y && (
              <small id="zona-y-error" className="field-error">
                {errorsZona.posisi_y}
              </small>
            )}
          </label>

          <label className="dexter-form-full">
            <span>Catatan zona (opsional)</span>
            <textarea
              rows={2}
              value={formZona.catatan}
              onChange={(event) =>
                setFormZona((prev) => ({ ...prev, catatan: event.target.value }))
              }
            />
          </label>

          <div className="kawasan-form-aksi">
            <button type="submit" disabled={busy}>
              {busy
                ? "Menyimpan…"
                : editZonaId !== null
                  ? "Simpan perubahan zona"
                  : "Simpan zona"}
            </button>
            {editZonaId !== null && (
              <button
                type="button"
                className="dexter-button-tertiary"
                onClick={batalUbahZona}
              >
                Batal ubah zona
              </button>
            )}
          </div>
        </form>
      </section>

      <section className="panel" aria-label="Koneksi antarzona">
        <h2>Koneksi antarzona</h2>
        <p className="dexter-fieldset-note">
          Konektivitas berupa data adjacency sederhana: daftar pasangan zona yang
          berbatasan atau terhubung. Ini bukan routing jalan atau GIS nyata.
        </p>
        {detail.koneksi.length === 0 ? (
          <p className="dexter-fieldset-note">
            Belum ada koneksi antarzona tercatat.
          </p>
        ) : (
          <ul className="dexter-list">
            {detail.koneksi.map((koneksi) => (
              <li key={koneksi.id} className="dexter-list-item">
                <strong>
                  {namaZona.get(koneksi.zona_a) ?? `Zona #${koneksi.zona_a}`} —{" "}
                  {namaZona.get(koneksi.zona_b) ?? `Zona #${koneksi.zona_b}`}
                </strong>{" "}
                <span className="status-pill">
                  {labelJenisKoneksi(koneksi.jenis)}
                </span>
                {koneksi.catatan && <p>{koneksi.catatan}</p>}
                <button
                  type="button"
                  className="dexter-button-tertiary"
                  disabled={busy}
                  onClick={() => void hapusKoneksi(koneksi.id)}
                >
                  Hapus koneksi
                </button>
              </li>
            ))}
          </ul>
        )}

        <h3>Tambah koneksi</h3>
        {detail.zona.length < 2 ? (
          <p className="dexter-fieldset-note">
            Buat minimal dua zona untuk menambah koneksi antarzona.
          </p>
        ) : (
          <form
            className="dexter-form kawasan-form"
            onSubmit={(event) => {
              event.preventDefault();
              void simpanKoneksi();
            }}
          >
            <label>
              <span>Zona A</span>
              <select
                aria-invalid={Boolean(errorsKoneksi.zona_a)}
                aria-describedby={
                  errorsKoneksi.zona_a ? "koneksi-zona-a-error" : undefined
                }
                value={formKoneksi.zona_a}
                onChange={(event) =>
                  setFormKoneksi((prev) => ({
                    ...prev,
                    zona_a: event.target.value,
                  }))
                }
              >
                <option value="">Pilih zona…</option>
                {detail.zona.map((zona) => (
                  <option key={zona.id} value={zona.id}>
                    {zona.nama}
                  </option>
                ))}
              </select>
              {errorsKoneksi.zona_a && (
                <small id="koneksi-zona-a-error" className="field-error">
                  {errorsKoneksi.zona_a}
                </small>
              )}
            </label>

            <label>
              <span>Zona B</span>
              <select
                aria-invalid={Boolean(errorsKoneksi.zona_b)}
                aria-describedby={
                  errorsKoneksi.zona_b ? "koneksi-zona-b-error" : undefined
                }
                value={formKoneksi.zona_b}
                onChange={(event) =>
                  setFormKoneksi((prev) => ({
                    ...prev,
                    zona_b: event.target.value,
                  }))
                }
              >
                <option value="">Pilih zona…</option>
                {detail.zona.map((zona) => (
                  <option key={zona.id} value={zona.id}>
                    {zona.nama}
                  </option>
                ))}
              </select>
              {errorsKoneksi.zona_b && (
                <small id="koneksi-zona-b-error" className="field-error">
                  {errorsKoneksi.zona_b}
                </small>
              )}
            </label>

            <label>
              <span>Jenis koneksi</span>
              <select
                value={formKoneksi.jenis}
                onChange={(event) =>
                  setFormKoneksi((prev) => ({
                    ...prev,
                    jenis: event.target.value as JenisKoneksi,
                  }))
                }
              >
                {JENIS_KONEKSI.map((opsi) => (
                  <option key={opsi.nilai} value={opsi.nilai}>
                    {opsi.label}
                  </option>
                ))}
              </select>
            </label>

            <label>
              <span>Catatan koneksi (opsional)</span>
              <input
                type="text"
                value={formKoneksi.catatan}
                onChange={(event) =>
                  setFormKoneksi((prev) => ({
                    ...prev,
                    catatan: event.target.value,
                  }))
                }
              />
            </label>

            <button type="submit" disabled={busy}>
              {busy ? "Menyimpan…" : "Simpan koneksi"}
            </button>
          </form>
        )}
      </section>

      <section className="panel" aria-label="Unduh, ekspor, impor, dan hapus kawasan">
        <h2>Unduh, ekspor, impor, dan hapus</h2>
        <div className="report-actions">
          <a
            className="dexter-button-secondary"
            href={apiUrl(`/api/kawasan/${detail.id}/ringkasan.md`)}
            download={`ringkasan-kawasan-${detail.id}.md`}
          >
            Unduh ringkasan (.md)
          </a>
          <a
            className="dexter-button-secondary"
            href={apiUrl(`/api/kawasan/${detail.id}/peta.svg`)}
            download={`peta-kawasan-${detail.id}.svg`}
          >
            Unduh peta skematis (.svg)
          </a>
          <button
            type="button"
            className="dexter-button-secondary"
            disabled={busy}
            onClick={() => void ekspor()}
          >
            Ekspor kawasan (.json)
          </button>
        </div>

        <div className="file-import-box" style={{ marginTop: "0.75rem" }}>
          <label>
            <span>Impor kawasan dari berkas JSON ekspor Dexter</span>
            <input
              type="file"
              accept="application/json,.json"
              onChange={(event) => {
                const file = event.target.files?.[0];
                if (file) {
                  void imporBerkas(file);
                }
                event.target.value = "";
              }}
            />
          </label>
          {imporError && <p className="field-error">{imporError}</p>}
          <p className="dexter-fieldset-note">
            Impor membuat kawasan baru beserta zona, koneksi, unit, dan ruang
            kerja tiap unit. Semua data divalidasi lebih dulu; lokasi unit wajib
            sama dengan kawasan.
          </p>
        </div>

        <h3>Hapus kawasan</h3>
        {!konfirmasiHapus ? (
          <button
            type="button"
            className="dexter-button-secondary"
            disabled={busy}
            onClick={() => setKonfirmasiHapus(true)}
          >
            Hapus kawasan
          </button>
        ) : (
          <div className="kawasan-konfirmasi" role="alert">
            <p>
              Hapus kawasan {detail.nama}? {detail.jumlah_unit} unit tidak ikut
              dihapus dan tetap tersimpan sebagai proyek mandiri. Zona dan
              koneksi antarzona ikut dihapus.
            </p>
            <button
              type="button"
              className="dexter-button-secondary"
              disabled={busy}
              onClick={() => void hapusKawasan()}
            >
              Ya, hapus kawasan
            </button>
            <button
              type="button"
              className="dexter-button-tertiary"
              disabled={busy}
              onClick={() => setKonfirmasiHapus(false)}
            >
              Batal hapus kawasan
            </button>
          </div>
        )}
      </section>
    </div>
  );
}
