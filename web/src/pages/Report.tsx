import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";

import { apiUrl, getProject, getProjects } from "../api";
import { useAuth } from "../auth";
import Alert from "../components/Alert";
import PageHeader from "../components/PageHeader";
import type { ProjectOut, ProjectSummaryOut } from "../types";

export default function Report() {
  const [params] = useSearchParams();
  const proyekParam = params.get("proyek") ?? "";
  const { user } = useAuth();
  const [idInput, setIdInput] = useState(proyekParam);
  const [project, setProject] = useState<ProjectOut | null>(null);
  const [myProjects, setMyProjects] = useState<ProjectSummaryOut[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setIdInput(proyekParam);
  }, [proyekParam]);

  useEffect(() => {
    let cancelled = false;
    if (!user) {
      setMyProjects([]);
      return;
    }
    const load = async () => {
      try {
        const data = await getProjects();
        if (!cancelled) {
          setMyProjects(data);
        }
      } catch {
        if (!cancelled) {
          setMyProjects([]);
        }
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, [user]);

  useEffect(() => {
    let cancelled = false;
    const trimmed = idInput.trim();
    if (!trimmed) {
      setProject(null);
      setError(null);
      setLoading(false);
      return;
    }
    if (!/^\d+$/.test(trimmed)) {
      setProject(null);
      setError("ID proyek harus berupa angka.");
      setLoading(false);
      return;
    }
    const load = async () => {
      setLoading(true);
      setError(null);
      try {
        const data = await getProject(trimmed);
        if (!cancelled) {
          setProject(data);
        }
      } catch (caught) {
        if (!cancelled) {
          setProject(null);
          setError(caught instanceof Error ? caught.message : "Proyek tidak ditemukan.");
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
  }, [idInput]);

  return (
    <div className="dexter-page">
      <PageHeader
        eyebrow="Laporan"
        title="Unduh laporan proyek (PDF & Excel)"
        lede="Laporan berisi data proyek, estimasi material (rumus, asumsi, satuan), RAB dengan jejak harga, total, dan disclaimer. Unduhan mengikuti hak akses akun pemilik proyek."
        notes={
          <p className="dexter-disclaimer">
            <strong>Perkiraan awal.</strong> Laporan saat ini memakai harga contoh bawaan
            (wilayah &quot;Contoh&quot;, tanggal 2026-12-03). Ganti harga dengan hasil survei
            Anda di halaman RAB; dimensi dan keputusan desain tetap wajib disahkan
            insinyur sipil berwenang.
          </p>
        }
      />

      {user && myProjects.length > 0 && (
        <section className="panel">
          <h2>Proyek saya</h2>
          <ul className="dexter-list">
            {myProjects.map((item) => (
              <li key={item.id} className="dexter-list-item">
                <button
                  type="button"
                  className="dexter-link-button"
                  onClick={() => setIdInput(String(item.id))}
                >
                  {item.nama}
                </button>
                <span className="dexter-fieldset-note">
                  {" "}
                  — {item.kabupaten}, {item.provinsi}
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}

      <label className="dexter-inline-field panel">
        <span>ID proyek</span>
        <input
          type="text"
          inputMode="numeric"
          value={idInput}
          placeholder="mis. 1"
          aria-invalid={Boolean(error)}
          onChange={(event) => setIdInput(event.target.value)}
        />
      </label>

      {error && <Alert>{error}</Alert>}

      {loading && <p className="empty-state">Memuat proyek…</p>}

      {project && !loading && (
        <section className="panel">
          <h2>{project.nama}</h2>
          <dl className="dexter-summary">
            <dt>Lokasi</dt>
            <dd>
              {project.kabupaten}, {project.provinsi}
            </dd>
            <dt>Luas</dt>
            <dd>{project.luas_m2} m²</dd>
            <dt>Jumlah lantai</dt>
            <dd>{project.jumlah_lantai}</dd>
          </dl>
          <div className="report-actions">
            <a
              className="dexter-button"
              href={apiUrl(`/api/proyek/${project.id}/laporan.pdf`)}
              download={`laporan-proyek-${project.id}.pdf`}
            >
              Unduh PDF
            </a>
            <a
              className="dexter-button"
              href={apiUrl(`/api/proyek/${project.id}/laporan.xlsx`)}
              download={`laporan-proyek-${project.id}.xlsx`}
            >
              Unduh Excel
            </a>
          </div>
        </section>
      )}
    </div>
  );
}
