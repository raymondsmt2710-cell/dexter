import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { getProject } from "../api";
import Alert from "../components/Alert";
import PageHeader from "../components/PageHeader";
import type { ProjectOut } from "../types";

export default function ProjectDetail() {
  const { id } = useParams<{ id: string }>();
  const [project, setProject] = useState<ProjectOut | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      if (!id) {
        return;
      }
      setLoading(true);
      setError(null);
      try {
        const data = await getProject(id);
        if (!cancelled) {
          setProject(data);
        }
      } catch (caught) {
        if (!cancelled) {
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
  }, [id]);

  if (loading) {
    return (
      <div className="dexter-page">
        <p className="empty-state">Memuat proyek…</p>
      </div>
    );
  }

  if (error || !project) {
    return (
      <div className="dexter-page">
        <Alert>{error ?? "Proyek tidak ditemukan."}</Alert>
        <Link to="/proyek" className="back-link">
          ← Kembali ke data proyek
        </Link>
      </div>
    );
  }

  return (
    <div className="dexter-page">
      <PageHeader eyebrow="Ringkasan Proyek" title={project.nama} />

      <dl className="dexter-summary panel">
        <dt>Fungsi</dt>
        <dd>{project.fungsi}</dd>
        <dt>Lokasi</dt>
        <dd>
          {project.kabupaten}, {project.provinsi}
        </dd>
        <dt>Luas</dt>
        <dd>{project.luas_m2} m²</dd>
        <dt>Jumlah lantai</dt>
        <dd>{project.jumlah_lantai}</dd>
        <dt>Tinggi lantai</dt>
        <dd>{project.tinggi_lantai_m} m</dd>
        <dt>Sistem struktur</dt>
        <dd>{project.sistem_struktur}</dd>
      </dl>

      <section className="panel">
        <h2>Komponen yang perlu diperhatikan</h2>
        <ul className="dexter-list">
          {project.komponen_perhatian.map((k) => (
            <li key={k.kode} className="dexter-list-item">
              <h3>
                {k.judul}{" "}
                <span
                  className={
                    k.prioritas === "tinggi"
                      ? "status-pill status-warn"
                      : "status-pill"
                  }
                >
                  prioritas {k.prioritas}
                </span>
              </h3>
              <p>{k.alasan}</p>
            </li>
          ))}
        </ul>
      </section>

      <div className="project-links">
        <Link to="/estimasi" className="dexter-button dexter-button-secondary">
          Lanjut ke estimasi material
        </Link>
        <Link to={`/rab?proyek=${project.id}`} className="dexter-button dexter-button-secondary">
          Susun RAB proyek ini
        </Link>
        <Link
          to={`/laporan?proyek=${project.id}`}
          className="dexter-button dexter-button-secondary"
        >
          Unduh laporan PDF/Excel
        </Link>
      </div>
    </div>
  );
}
