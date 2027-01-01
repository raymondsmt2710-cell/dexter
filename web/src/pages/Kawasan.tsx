import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { describeApiError, getKawasanList, postKawasan } from "../api";
import { useAuth } from "../auth";
import Alert from "../components/Alert";
import PageHeader from "../components/PageHeader";
import { formatAngka, formatRupiah } from "../format";
import {
  JENIS_KAWASAN,
  labelJenisKawasan,
  validateKawasanForm,
} from "../kawasan";
import type { KawasanIn, KawasanSummaryOut } from "../types";

const KAWASAN_KOSONG: KawasanIn = {
  nama: "",
  jenis: "sekolah",
  alamat: "",
  provinsi: "",
  kabupaten: "",
  luas_tanah_m2: null,
  catatan: "",
};

function bacaLuasOpsional(raw: string): number | null {
  if (raw.trim() === "") {
    return null;
  }
  const nilai = Number(raw);
  return Number.isFinite(nilai) ? nilai : Number.NaN;
}

interface KawasanFormProps {
  nilai: KawasanIn;
  errors: Record<string, string>;
  onChange: (patch: Partial<KawasanIn>) => void;
  onSubmit: () => void;
  saving: boolean;
  teksTombol?: string;
}

export function KawasanForm({
  nilai,
  errors,
  onChange,
  onSubmit,
  saving,
  teksTombol = "Simpan kawasan",
}: KawasanFormProps) {
  return (
    <form
      className="dexter-form kawasan-form"
      onSubmit={(event) => {
        event.preventDefault();
        onSubmit();
      }}
    >
      <label>
        <span>Nama kawasan</span>
        <input
          type="text"
          aria-invalid={Boolean(errors.nama)}
          aria-describedby={errors.nama ? "kawasan-nama-error" : undefined}
          value={nilai.nama}
          onChange={(event) => onChange({ nama: event.target.value })}
        />
        {errors.nama && (
          <small id="kawasan-nama-error" className="field-error">
            {errors.nama}
          </small>
        )}
      </label>

      <label>
        <span>Jenis kawasan</span>
        <select
          aria-invalid={Boolean(errors.jenis)}
          aria-describedby={errors.jenis ? "kawasan-jenis-error" : undefined}
          value={nilai.jenis}
          onChange={(event) =>
            onChange({ jenis: event.target.value as KawasanIn["jenis"] })
          }
        >
          {JENIS_KAWASAN.map((opsi) => (
            <option key={opsi.nilai} value={opsi.nilai}>
              {opsi.label}
            </option>
          ))}
        </select>
        {errors.jenis && (
          <small id="kawasan-jenis-error" className="field-error">
            {errors.jenis}
          </small>
        )}
      </label>

      <label>
        <span>Provinsi</span>
        <input
          type="text"
          aria-invalid={Boolean(errors.provinsi)}
          aria-describedby={errors.provinsi ? "kawasan-provinsi-error" : undefined}
          value={nilai.provinsi}
          onChange={(event) => onChange({ provinsi: event.target.value })}
        />
        {errors.provinsi && (
          <small id="kawasan-provinsi-error" className="field-error">
            {errors.provinsi}
          </small>
        )}
      </label>

      <label>
        <span>Kabupaten / Kota</span>
        <input
          type="text"
          aria-invalid={Boolean(errors.kabupaten)}
          aria-describedby={errors.kabupaten ? "kawasan-kabupaten-error" : undefined}
          value={nilai.kabupaten}
          onChange={(event) => onChange({ kabupaten: event.target.value })}
        />
        {errors.kabupaten && (
          <small id="kawasan-kabupaten-error" className="field-error">
            {errors.kabupaten}
          </small>
        )}
      </label>

      <label>
        <span>Alamat (opsional)</span>
        <input
          type="text"
          value={nilai.alamat}
          onChange={(event) => onChange({ alamat: event.target.value })}
        />
      </label>

      <label>
        <span>Luas tanah (m²)</span>
        <input
          type="number"
          min={0}
          step={1}
          aria-invalid={Boolean(errors.luas_tanah_m2)}
          aria-describedby={
            errors.luas_tanah_m2 ? "kawasan-luas-tanah-error" : undefined
          }
          value={
            nilai.luas_tanah_m2 !== null && Number.isFinite(nilai.luas_tanah_m2)
              ? nilai.luas_tanah_m2
              : ""
          }
          onChange={(event) =>
            onChange({ luas_tanah_m2: bacaLuasOpsional(event.target.value) })
          }
        />
        {errors.luas_tanah_m2 && (
          <small id="kawasan-luas-tanah-error" className="field-error">
            {errors.luas_tanah_m2}
          </small>
        )}
      </label>

      <label className="dexter-form-full">
        <span>Catatan (opsional)</span>
        <textarea
          rows={3}
          value={nilai.catatan}
          onChange={(event) => onChange({ catatan: event.target.value })}
        />
      </label>

      <button type="submit" disabled={saving}>
        {saving ? "Menyimpan…" : teksTombol}
      </button>
    </form>
  );
}

export default function Kawasan() {
  const navigate = useNavigate();
  const { user, loading: authLoading } = useAuth();
  const [daftar, setDaftar] = useState<KawasanSummaryOut[] | null>(null);
  const [daftarError, setDaftarError] = useState<string | null>(null);
  const [form, setForm] = useState<KawasanIn>(KAWASAN_KOSONG);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let cancelled = false;
    if (authLoading) {
      return;
    }
    if (!user) {
      setDaftar(null);
      setDaftarError(null);
      return;
    }
    const load = async () => {
      setDaftarError(null);
      try {
        const data = await getKawasanList();
        if (!cancelled) {
          setDaftar(data);
        }
      } catch (caught) {
        if (!cancelled) {
          setDaftarError(describeApiError(caught));
        }
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, [user, authLoading]);

  const handleSubmit = async () => {
    setSubmitError(null);
    const hasil = validateKawasanForm(form);
    setErrors(hasil.errors);
    if (!hasil.valid) {
      return;
    }
    setSaving(true);
    try {
      const tersimpan = await postKawasan(form);
      navigate(`/kawasan/${tersimpan.id}`);
    } catch (caught) {
      setSubmitError(describeApiError(caught));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="dexter-page">
      <PageHeader
        eyebrow="Kawasan"
        title="Kawasan multi-unit"
        lede="Kelompokkan beberapa unit bangunan dan fasilitas dalam satu tapak: atur zona, konektivitas antarzona, peta skematis 2D, dan total perkiraan awal. Setiap unit tetap proyek Dexter biasa dengan RAB dan laporan sendiri."
        notes={
          <p className="dexter-disclaimer">
            <strong>Perkiraan awal.</strong> Total kawasan memakai harga contoh
            bawaan, bukan harga wilayah. Buka RAB tiap unit untuk harga daerah
            yang bersumber dan bertanggal. Peta kawasan bersifat skematis, bukan
            denah to-scale.
          </p>
        }
      />

      {!user ? (
        <section className="panel">
          <h2>Masuk untuk mengelola kawasan</h2>
          <p className="dexter-fieldset-note">
            Masuk ke akun untuk mengelola kawasan multi-unit: simpan data tapak,
            tambahkan unit bangunan, atur zona dan koneksi antarzona, lalu
            unduh peta skematis serta ringkasan kawasan.{" "}
            <Link to="/masuk">Masuk</Link> atau <Link to="/daftar">daftar akun</Link>.
          </p>
        </section>
      ) : (
        <>
          <section className="panel">
            <h2>Daftar kawasan</h2>
            {daftarError && <Alert>{daftarError}</Alert>}
            {daftar === null && !daftarError ? (
              <p className="empty-state">Memuat kawasan…</p>
            ) : daftar && daftar.length > 0 ? (
              <ul className="dexter-list kawasan-list">
                {daftar.map((item) => (
                  <li key={item.id} className="dexter-list-item kawasan-card">
                    <h3>
                      <Link to={`/kawasan/${item.id}`}>{item.nama}</Link>{" "}
                      <span className="status-pill">{item.label}</span>
                    </h3>
                    <p>
                      {labelJenisKawasan(item.jenis)} · {item.kabupaten},{" "}
                      {item.provinsi}
                      {item.luas_tanah_m2 !== null
                        ? ` · luas tanah ${formatAngka(item.luas_tanah_m2)} m²`
                        : ""}
                    </p>
                    <p className="kawasan-meta">
                      {item.jumlah_unit} unit · {item.jumlah_zona} zona ·{" "}
                      {formatAngka(item.luas_lantai_total_m2)} m² luas lantai ·
                      perkiraan RAB contoh {formatRupiah(item.perkiraan_rab_total)}
                    </p>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="dexter-fieldset-note">
                Belum ada kawasan tersimpan di akun ini. Buat kawasan pertama
                lewat formulir di bawah.
              </p>
            )}
          </section>

          {submitError && <Alert>{submitError}</Alert>}

          <section className="panel">
            <h2>Buat kawasan baru</h2>
            <p className="dexter-fieldset-note">
              Lokasi provinsi dan kabupaten/kota kawasan menjadi acuan lokasi
              seluruh unit di dalamnya.
            </p>
            <KawasanForm
              nilai={form}
              errors={errors}
              onChange={(patch) => setForm((prev) => ({ ...prev, ...patch }))}
              onSubmit={() => void handleSubmit()}
              saving={saving}
            />
          </section>
        </>
      )}
    </div>
  );
}
