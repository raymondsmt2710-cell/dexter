import { useState } from "react";

import { postCalculator } from "../api";
import Alert from "../components/Alert";
import PageHeader from "../components/PageHeader";
import { parseNumericInput } from "../numeric";
import type { EstimateOut, KalkulatorIn } from "../types";

type GroupKey = "kolom" | "balok" | "pelat" | "pondasi" | "sloof" | "besi" | "bata" | "mortar";

interface FieldDef {
  key: string;
  label: string;
  defaultValue: string;
  step?: number;
}

interface GroupDef {
  key: GroupKey;
  judul: string;
  keterangan: string;
  fields: FieldDef[];
}

const GROUPS: GroupDef[] = [
  {
    key: "kolom",
    judul: "Beton kolom",
    keterangan: "V = b x h x tinggi x n (m³)",
    fields: [
      { key: "b_m", label: "Lebar b (m)", defaultValue: "0.25", step: 0.01 },
      { key: "h_m", label: "Tinggi penampang h (m)", defaultValue: "0.25", step: 0.01 },
      { key: "tinggi_m", label: "Tinggi kolom (m)", defaultValue: "3.2", step: 0.1 },
      { key: "jumlah", label: "Jumlah (buah)", defaultValue: "4" },
    ],
  },
  {
    key: "balok",
    judul: "Beton balok",
    keterangan: "V = b x h x L x n (m³)",
    fields: [
      { key: "b_m", label: "Lebar b (m)", defaultValue: "0.2", step: 0.01 },
      { key: "h_m", label: "Tinggi h (m)", defaultValue: "0.3", step: 0.01 },
      { key: "panjang_m", label: "Panjang L (m)", defaultValue: "6", step: 0.1 },
      { key: "jumlah", label: "Jumlah (buah)", defaultValue: "2" },
    ],
  },
  {
    key: "pelat",
    judul: "Beton pelat",
    keterangan: "V = A x t (m³)",
    fields: [
      { key: "luas_m2", label: "Luas A (m²)", defaultValue: "100", step: 1 },
      { key: "tebal_m", label: "Tebal t (m)", defaultValue: "0.12", step: 0.01 },
    ],
  },
  {
    key: "pondasi",
    judul: "Beton pondasi telapak",
    keterangan: "V = p x l x t x n (m³)",
    fields: [
      { key: "p_m", label: "Panjang p (m)", defaultValue: "1", step: 0.1 },
      { key: "l_m", label: "Lebar l (m)", defaultValue: "1", step: 0.1 },
      { key: "t_m", label: "Tebal t (m)", defaultValue: "0.3", step: 0.01 },
      { key: "jumlah", label: "Jumlah (buah)", defaultValue: "4" },
    ],
  },
  {
    key: "sloof",
    judul: "Beton sloof",
    keterangan: "V = b x h x L x n (m³)",
    fields: [
      { key: "b_m", label: "Lebar b (m)", defaultValue: "0.15", step: 0.01 },
      { key: "h_m", label: "Tinggi h (m)", defaultValue: "0.2", step: 0.01 },
      { key: "panjang_m", label: "Panjang L (m)", defaultValue: "40", step: 0.5 },
      { key: "jumlah", label: "Jumlah (buah)", defaultValue: "1" },
    ],
  },
  {
    key: "besi",
    judul: "Berat besi beton",
    keterangan: "berat = d² / 162 x L x n (kg)",
    fields: [
      { key: "diameter_mm", label: "Diameter d (mm)", defaultValue: "10", step: 0.1 },
      { key: "panjang_m", label: "Panjang per batang L (m)", defaultValue: "12", step: 0.1 },
      { key: "jumlah", label: "Jumlah batang", defaultValue: "10" },
    ],
  },
  {
    key: "bata",
    judul: "Jumlah bata",
    keterangan: "n = luas / ((p + nat) x (t + nat))",
    fields: [
      { key: "luas_dinding_m2", label: "Luas dinding (m²)", defaultValue: "50", step: 1 },
      { key: "panjang_bata_mm", label: "Panjang bata (mm)", defaultValue: "200", step: 1 },
      { key: "tinggi_bata_mm", label: "Tinggi bata (mm)", defaultValue: "100", step: 1 },
      { key: "tebal_mortar_mm", label: "Tebal nat (mm)", defaultValue: "10", step: 1 },
    ],
  },
  {
    key: "mortar",
    judul: "Semen & pasir mortar",
    keterangan: "Volume kering x rasio campuran",
    fields: [
      { key: "volume_mortar_m3", label: "Volume mortar (m³)", defaultValue: "2", step: 0.1 },
      { key: "rasio_semen", label: "Rasio semen", defaultValue: "1", step: 0.5 },
      { key: "rasio_pasir", label: "Rasio pasir", defaultValue: "4", step: 0.5 },
      { key: "faktor_kembang", label: "Faktor kembang", defaultValue: "1.3", step: 0.05 },
      {
        key: "berat_semen_kg_per_m3",
        label: "Berat semen lepas (kg/m³)",
        defaultValue: "1300",
        step: 10,
      },
      { key: "berat_sak_kg", label: "Berat 1 sak (kg)", defaultValue: "40", step: 1 },
    ],
  },
];

function initialValues(): Record<GroupKey, Record<string, string>> {
  const out = {} as Record<GroupKey, Record<string, string>>;
  for (const group of GROUPS) {
    const fields: Record<string, string> = {};
    for (const field of group.fields) {
      fields[field.key] = field.defaultValue;
    }
    out[group.key] = fields;
  }
  return out;
}

function initialEnabled(): Record<GroupKey, boolean> {
  const out = {} as Record<GroupKey, boolean>;
  for (const group of GROUPS) {
    out[group.key] = true;
  }
  return out;
}

export default function Calculator() {
  const [enabled, setEnabled] = useState<Record<GroupKey, boolean>>(initialEnabled);
  const [values, setValues] = useState<Record<GroupKey, Record<string, string>>>(initialValues);
  const [result, setResult] = useState<EstimateOut | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const updateField = (group: GroupKey, key: string, raw: string) => {
    setValues((prev) => ({ ...prev, [group]: { ...prev[group], [key]: raw } }));
  };

  const handleSubmit = async () => {
    setError(null);
    const payload: KalkulatorIn = {};
    let adaYangDipilih = false;

    for (const group of GROUPS) {
      if (!enabled[group.key]) {
        continue;
      }
      adaYangDipilih = true;
      const data: Record<string, number> = {};
      for (const field of group.fields) {
        const parsed = parseNumericInput(values[group.key][field.key] ?? "", 0);
        if (!parsed.valid || parsed.value === null) {
          setError(
            `Nilai "${field.label}" pada ${group.judul} harus angka yang valid.`,
          );
          setResult(null);
          return;
        }
        if (field.key === "jumlah") {
          if (!Number.isInteger(parsed.value) || parsed.value < 1) {
            setError(
              `Nilai "${field.label}" pada ${group.judul} harus bilangan bulat minimal 1.`,
            );
            setResult(null);
            return;
          }
        } else if (parsed.value <= 0) {
          setError(`Nilai "${field.label}" pada ${group.judul} harus lebih dari 0.`);
          setResult(null);
          return;
        }
        data[field.key] = parsed.value;
      }
      (payload as Record<string, unknown>)[group.key] = data;
    }

    if (!adaYangDipilih) {
      setError("Pilih minimal satu kelompok perhitungan.");
      return;
    }

    setLoading(true);
    try {
      const data = await postCalculator(payload);
      setResult(data);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Gagal menghitung material.");
      setResult(null);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="dexter-page dexter-page-wide">
      <PageHeader
        eyebrow="Kalkulator"
        title="Kalkulator material (perkiraan awal)"
        lede="Isi dimensi yang Anda ketahui, lalu pilih kelompok yang ingin dihitung. Setiap hasil menampilkan rumus dan asumsi; angka bukan ketentuan SNI dan wajib diverifikasi insinyur sipil berwenang."
      />

      {error && <Alert>{error}</Alert>}

      <form
        onSubmit={(event) => {
          event.preventDefault();
          void handleSubmit();
        }}
        className="dexter-calculator panel"
      >
        <div className="dexter-menu">
          {GROUPS.map((group) => (
            <fieldset key={group.key} className="dexter-fieldset">
              <legend>
                <label className="dexter-checkbox">
                  <input
                    type="checkbox"
                    checked={enabled[group.key]}
                    onChange={(event) =>
                      setEnabled((prev) => ({ ...prev, [group.key]: event.target.checked }))
                    }
                  />
                  <span>{group.judul}</span>
                </label>
              </legend>
              <p className="dexter-fieldset-note">{group.keterangan}</p>
              <div className="dexter-fieldset-fields">
                {group.fields.map((field) => (
                  <label key={field.key}>
                    <span>{field.label}</span>
                    <input
                      type="number"
                      min={field.key === "jumlah" ? 1 : 0}
                      step={field.key === "jumlah" ? 1 : (field.step ?? 1)}
                      value={values[group.key][field.key] ?? ""}
                      disabled={!enabled[group.key]}
                      onChange={(event) => updateField(group.key, field.key, event.target.value)}
                    />
                  </label>
                ))}
              </div>
            </fieldset>
          ))}
        </div>

        <button type="submit" disabled={loading}>
          {loading ? "Menghitung…" : "Hitung material"}
        </button>
      </form>

      {result && (
        <section className="panel hasil-section">
          <h2>Hasil perhitungan</h2>
          <p className="dexter-disclaimer">
            <strong>Perkiraan awal.</strong> {result.disclaimer}
          </p>
          <div className="dexter-table-wrap">
            <table className="dexter-table">
              <caption className="sr-only">Volume dan jumlah material hasil kalkulator</caption>
              <thead>
                <tr>
                  <th>Kelompok</th>
                  <th>Material</th>
                  <th>Volume / Jumlah</th>
                  <th>Satuan</th>
                  <th>Rumus</th>
                  <th>Asumsi</th>
                </tr>
              </thead>
              <tbody>
                {result.lines.map((line, index) => (
                  <tr key={`${line.komponen}-${line.material}-${index}`}>
                    <td>{line.komponen}</td>
                    <td>{line.material}</td>
                    <td>
                      {line.volume.toLocaleString("id-ID", { maximumFractionDigits: 3 })}
                    </td>
                    <td>{line.satuan}</td>
                    <td>{line.rumus}</td>
                    <td>{line.asumsi}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}
