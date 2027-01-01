import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { getProjects, postProject } from "../api";
import { useAuth } from "../auth";
import Alert from "../components/Alert";
import PageHeader from "../components/PageHeader";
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
      <PageHeader
        eyebrow="Data Proyek"
        title="Isi data bangunan"
        lede="Data ini dipakai untuk menampilkan komponen yang perlu diperhatikan dan estimasi material. Semua hasil adalah perkiraan awal."
      />

      {user && (
        <section className="panel">
          <h2>Proyek saya</h2>
          <p className="dexter-fieldset-note">
            Mengelola beberapa bangunan dalam satu tapak?{" "}
            <Link to="/kawasan">Buka kawasan multi-unit</Link>.
          </p>
          {projectsError && <Alert>{projectsError}</Alert>}
          {projects === null && !projectsError ? (
            <p className="empty-state">Memuat proyek…</p>
          ) : projects && projects.length > 0 ? (
            <ul className="dexter-list">
              {projects.map((project) => (
                <li key={project.id} className="dexter-list-item">
                  <h3>
                    <Link to={`/proyek/${project.id}`}>{project.nama}</Link>
                  </h3>
                  <p>
                    {project.kabupaten}, {project.provinsi} · {project.luas_m2} m² ·{" "}
                    {project.jumlah_lantai} lantai
                    {project.kawasan_id ? (
                      <>
                        {" "}
                        ·{" "}
                        <Link to={`/kawasan/${project.kawasan_id}`}>
                          Kawasan: {project.kawasan_nama ?? `#${project.kawasan_id}`}
                        </Link>
                      </>
                    ) : null}
                  </p>
                  {project.zona_nama && (
                    <p className="dexter-fieldset-note">Zona: {project.zona_nama}</p>
                  )}
                </li>
              ))}
            </ul>
          ) : (
            <p className="dexter-fieldset-note">
              Belum ada proyek tersimpan di akun ini.
            </p>
          )}
        </section>
      )}

      {submitError && <Alert>{submitError}</Alert>}

      <form
        className="dexter-form panel"
        onSubmit={(event) => {
          event.preventDefault();
          void handleSubmit();
        }}
      >
        <label>
          <span>Nama proyek</span>
          <input
            type="text"
            aria-invalid={Boolean(errors.nama)}
            aria-describedby={errors.nama ? "proyek-nama-error" : undefined}
            value={form.nama}
            onChange={(event) => update({ nama: event.target.value })}
          />
          {errors.nama && (
            <small id="proyek-nama-error" className="field-error">
              {errors.nama}
            </small>
          )}
        </label>

        <label>
          <span>Fungsi bangunan</span>
          <select
            aria-invalid={Boolean(errors.fungsi)}
            aria-describedby={errors.fungsi ? "proyek-fungsi-error" : undefined}
            value={form.fungsi}
            onChange={(event) => update({ fungsi: event.target.value })}
          >
            {FUNGSI_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
          {errors.fungsi && (
            <small id="proyek-fungsi-error" className="field-error">
              {errors.fungsi}
            </small>
          )}
        </label>

        <label>
          <span>Provinsi</span>
          <input
            type="text"
            aria-invalid={Boolean(errors.provinsi)}
            aria-describedby={errors.provinsi ? "proyek-provinsi-error" : undefined}
            value={form.provinsi}
            onChange={(event) => update({ provinsi: event.target.value })}
          />
          {errors.provinsi && (
            <small id="proyek-provinsi-error" className="field-error">
              {errors.provinsi}
            </small>
          )}
        </label>

        <label>
          <span>Kabupaten / Kota</span>
          <input
            type="text"
            aria-invalid={Boolean(errors.kabupaten)}
            aria-describedby={errors.kabupaten ? "proyek-kabupaten-error" : undefined}
            value={form.kabupaten}
            onChange={(event) => update({ kabupaten: event.target.value })}
          />
          {errors.kabupaten && (
            <small id="proyek-kabupaten-error" className="field-error">
              {errors.kabupaten}
            </small>
          )}
        </label>

        <label>
          <span>Luas (m²)</span>
          <input
            type="number"
            min={0}
            step={1}
            aria-invalid={Boolean(errors.luas_m2)}
            aria-describedby={errors.luas_m2 ? "proyek-luas-error" : undefined}
            defaultValue={form.luas_m2}
            onChange={(event) => handleNumeric("luas_m2", event.target.value)}
          />
          {errors.luas_m2 && (
            <small id="proyek-luas-error" className="field-error">
              {errors.luas_m2}
            </small>
          )}
        </label>

        <label>
          <span>Jumlah lantai</span>
          <input
            type="number"
            min={1}
            step={1}
            aria-invalid={Boolean(errors.jumlah_lantai)}
            aria-describedby={errors.jumlah_lantai ? "proyek-lantai-error" : undefined}
            defaultValue={form.jumlah_lantai}
            onChange={(event) => handleNumeric("jumlah_lantai", event.target.value)}
          />
          {errors.jumlah_lantai && (
            <small id="proyek-lantai-error" className="field-error">
              {errors.jumlah_lantai}
            </small>
          )}
        </label>

        <label>
          <span>Tinggi lantai (m)</span>
          <input
            type="number"
            min={0}
            step={0.1}
            aria-invalid={Boolean(errors.tinggi_lantai_m)}
            aria-describedby={
              errors.tinggi_lantai_m ? "proyek-tinggi-error" : undefined
            }
            defaultValue={form.tinggi_lantai_m}
            onChange={(event) => handleNumeric("tinggi_lantai_m", event.target.value)}
          />
          {errors.tinggi_lantai_m && (
            <small id="proyek-tinggi-error" className="field-error">
              {errors.tinggi_lantai_m}
            </small>
          )}
        </label>

        <label>
          <span>Sistem struktur</span>
          <input
            type="text"
            aria-invalid={Boolean(errors.sistem_struktur)}
            aria-describedby={
              errors.sistem_struktur ? "proyek-struktur-error" : undefined
            }
            value={form.sistem_struktur}
            onChange={(event) => update({ sistem_struktur: event.target.value })}
          />
          {errors.sistem_struktur && (
            <small id="proyek-struktur-error" className="field-error">
              {errors.sistem_struktur}
            </small>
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
