import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { getProjects, postProject } from "../api";
import { useAuth } from "../auth";
import { parseNumericInput } from "../numeric";
import { validateProjectForm } from "../project";
import type { ProjectIn, ProjectSummaryOut } from "../types";

const FUNGSI_OPTIONS = [
  { value: "rumah_tinggal", label: "Rumah tinggal" },
  { value: "komersial", label: "Komersial" },
  { value: "industri", label: "Industri" },
  { value: "publik", label: "Publik" },
];

export default function ProjectForm() {
  const navigate = useNavigate();
  const { user, loading: authLoading } = useAuth();
  const [projects, setProjects] = useState<ProjectSummaryOut[] | null>(null);
  const [projectsError, setProjectsError] = useState<string | null>(null);
  const [form, setForm] = useState<ProjectIn>({
    nama: "",
    fungsi: "rumah_tinggal",
    provinsi: "",
    kabupaten: "",
    luas_m2: 100,
    jumlah_lantai: 1,
    tinggi_lantai_m: 3.2,
    sistem_struktur: "rangka_beton",
    catatan: "",
  });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let cancelled = false;
    if (authLoading) {
      return;
    }
    if (!user) {
      setProjects(null);
      setProjectsError(null);
      return;
    }
    const load = async () => {
      setProjectsError(null);
      try {
        const data = await getProjects();
        if (!cancelled) {
          setProjects(data);
        }
      } catch (caught) {
        if (!cancelled) {
          setProjectsError(
            caught instanceof Error ? caught.message : "Gagal memuat proyek.",
          );
        }
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, [user, authLoading]);

  const update = (patch: Partial<ProjectIn>) => {
    setForm((prev) => ({ ...prev, ...patch }));
  };

  const handleNumeric = (
    field: "luas_m2" | "jumlah_lantai" | "tinggi_lantai_m",
    raw: string,
  ) => {
    const parsed = parseNumericInput(raw, 0);
    if (parsed.valid && parsed.value !== null) {
      update({ [field]: parsed.value });
    }
  };

  const handleSubmit = async () => {
    setSubmitError(null);
    const result = validateProjectForm(form);
    setErrors(result.errors);
    if (!result.valid) {
      return;
    }
    setSaving(true);
    try {
      const saved = await postProject(form);
      navigate(`/proyek/${saved.id}`);
    } catch (caught) {
      setSubmitError(
        caught instanceof Error ? caught.message : "Gagal menyimpan proyek.",
      );
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="dexter-page">
      <p className="eyebrow">Data Proyek</p>
      <h2>Isi data bangunan</h2>
      <p className="lede">
        Data ini dipakai untuk menampilkan komponen yang perlu diperhatikan dan
        estimasi material. Semua hasil adalah perkiraan awal.
      </p>

      {user && (
        <section>
          <h3>Proyek saya</h3>
          {projectsError && (
            <div className="alert" role="alert">
              <strong>Perhatian.</strong> {projectsError}
            </div>
          )}
          {projects === null && !projectsError ? (
            <p>Memuat proyek…</p>
          ) : projects && projects.length > 0 ? (
            <ul className="dexter-list">
              {projects.map((project) => (
                <li key={project.id} className="dexter-list-item">
                  <h4>
                    <Link to={`/proyek/${project.id}`}>{project.nama}</Link>
                  </h4>
                  <p className="lede">
                    {project.kabupaten}, {project.provinsi} · {project.luas_m2} m² ·{" "}
                    {project.jumlah_lantai} lantai
                  </p>
                </li>
              ))}
            </ul>
          ) : (
            <p className="lede">Belum ada proyek tersimpan di akun ini.</p>
          )}
        </section>
      )}

      {submitError && (
        <div className="alert" role="alert">
          <strong>Perhatian.</strong> {submitError}
        </div>
      )}

      <form
        className="dexter-form"
        onSubmit={(event) => {
          event.preventDefault();
          void handleSubmit();
        }}
      >
        <label>
          <span>Nama proyek</span>
          <input
            type="text"
            value={form.nama}
            onChange={(event) => update({ nama: event.target.value })}
          />
          {errors.nama && <small className="field-error">{errors.nama}</small>}
        </label>

        <label>
          <span>Fungsi bangunan</span>
          <select
            value={form.fungsi}
            onChange={(event) => update({ fungsi: event.target.value })}
          >
            {FUNGSI_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
          {errors.fungsi && <small className="field-error">{errors.fungsi}</small>}
        </label>

        <label>
          <span>Provinsi</span>
          <input
            type="text"
            value={form.provinsi}
            onChange={(event) => update({ provinsi: event.target.value })}
          />
          {errors.provinsi && <small className="field-error">{errors.provinsi}</small>}
        </label>

        <label>
          <span>Kabupaten / Kota</span>
          <input
            type="text"
            value={form.kabupaten}
            onChange={(event) => update({ kabupaten: event.target.value })}
          />
          {errors.kabupaten && <small className="field-error">{errors.kabupaten}</small>}
        </label>

        <label>
          <span>Luas (m²)</span>
          <input
            type="number"
            min={0}
            step={1}
            defaultValue={form.luas_m2}
            onChange={(event) => handleNumeric("luas_m2", event.target.value)}
          />
          {errors.luas_m2 && <small className="field-error">{errors.luas_m2}</small>}
        </label>

        <label>
          <span>Jumlah lantai</span>
          <input
            type="number"
            min={1}
            step={1}
            defaultValue={form.jumlah_lantai}
            onChange={(event) => handleNumeric("jumlah_lantai", event.target.value)}
          />
          {errors.jumlah_lantai && (
            <small className="field-error">{errors.jumlah_lantai}</small>
          )}
        </label>

        <label>
          <span>Tinggi lantai (m)</span>
          <input
            type="number"
            min={0}
            step={0.1}
            defaultValue={form.tinggi_lantai_m}
            onChange={(event) => handleNumeric("tinggi_lantai_m", event.target.value)}
          />
          {errors.tinggi_lantai_m && (
            <small className="field-error">{errors.tinggi_lantai_m}</small>
          )}
        </label>

        <label>
          <span>Sistem struktur</span>
          <input
            type="text"
            value={form.sistem_struktur}
            onChange={(event) => update({ sistem_struktur: event.target.value })}
          />
          {errors.sistem_struktur && (
            <small className="field-error">{errors.sistem_struktur}</small>
          )}
        </label>

        <label className="dexter-form-full">
          <span>Catatan (opsional)</span>
          <textarea
            rows={3}
            value={form.catatan}
            onChange={(event) => update({ catatan: event.target.value })}
          />
        </label>

        <button type="submit" disabled={saving}>
          {saving ? "Menyimpan…" : "Simpan proyek"}
        </button>
      </form>
    </div>
  );
}
