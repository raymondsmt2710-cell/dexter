import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";

import {
  apiUrl,
  describeApiError,
  exportProject,
  getProject,
  getProjectSummary,
  getProjects,
  importProject,
} from "../api";
import { useAuth } from "../auth";
import Alert from "../components/Alert";
import PageHeader from "../components/PageHeader";
import type { ProjectOut, ProjectSummaryOut, RingkasanOut } from "../types";

export default function Report() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const proyekParam = params.get("proyek") ?? "";
  const { user } = useAuth();
  const [summary, setSummary] = useState<RingkasanOut | null>(null);
  const [summaryError, setSummaryError] = useState<string | null>(null);
  const [importError, setImportError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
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

  const muatRingkasan = async () => {
    if (!project) {
      return;
    }
    setSummaryError(null);
    setBusy(true);
    try {
      setSummary(await getProjectSummary(project.id));
    } catch (caught) {
      setSummaryError(describeApiError(caught));
    } finally {
      setBusy(false);
    }
  };

  const eksporProyek = async () => {
    if (!project) {
      return;
    }
    setSummaryError(null);
    setBusy(true);
    try {
      const data = await exportProject(project.id);
      if (typeof document !== "undefined") {
        const blob = new Blob([JSON.stringify(data, null, 2)], {
          type: "application/json",
        });
        const url = URL.createObjectURL(blob);
        const anchor = document.createElement("a");
        anchor.href = url;
        anchor.download = `proyek-dexter-${project.id}.json`;
        document.body.appendChild(anchor);
        anchor.click();
        anchor.remove();
        URL.revokeObjectURL(url);
      }
    } catch (caught) {
      setSummaryError(describeApiError(caught));
    } finally {
      setBusy(false);
    }
  };

  const imporProyek = async (file: File) => {
    setImportError(null);
    try {
      const teks = await file.text();
      const hasil = await importProject(JSON.parse(teks) as never);
      navigate(`/proyek/${hasil.id}`);
    } catch (caught) {
      setImportError(
        caught instanceof SyntaxError
          ? "Berkas bukan JSON yang valid."
          : describeApiError(caught),
      );
    }
  };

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
            <a
              className="dexter-button dexter-button-secondary"
              href={apiUrl(`/api/proyek/${project.id}/ringkasan.md`)}
              download={`ringkasan-proyek-${project.id}.md`}
            >
              Ringkasan keputusan (.md)
            </a>
            <a
              className="dexter-button dexter-button-secondary"
              href={apiUrl(`/api/proyek/${project.id}/diskusi.md`)}
              download={`diskusi-insinyur-${project.id}.md`}
            >
              Lembar diskusi insinyur (.md)
            </a>
            <button
              type="button"
              className="dexter-button-secondary"
              disabled={busy}
              onClick={() => void muatRingkasan()}
            >
              Muat ringkasan keputusan
            </button>
            <button
              type="button"
              className="dexter-button-secondary"
              disabled={busy}
              onClick={() => void eksporProyek()}
            >
              Ekspor proyek (.json)
            </button>
          </div>
          {summaryError && <Alert title="Ringkasan proyek">{summaryError}</Alert>}
          {summary && (
            <div style={{ marginTop: "0.75rem" }}>
              <h3>{summary.nama}</h3>
              <p className="dexter-fieldset-note">
                {summary.decisions.length} keputusan · {summary.timeline.length} tahap ·{" "}
                {summary.jumlah_revisi} revisi ruang kerja.
              </p>
              {summary.peringatan.length > 0 && (
                <>
                  <h4>Peringatan</h4>
                  <ul>
                    {summary.peringatan.map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                </>
              )}
              <h4>Data yang masih hilang</h4>
              <ul>
                {summary.data_hilang.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
              {summary.decisions.length > 0 && (
                <>
                  <h4>Keputusan tercatat</h4>
                  <ul>
                    {summary.decisions.map((item) => (
                      <li key={item.id}>
                        <strong>{item.judul}</strong> ({item.status}): {item.keputusan}
                      </li>
                    ))}
                  </ul>
                </>
              )}
            </div>
          )}
        </section>
      )}

      {user && (
        <section className="panel" aria-label="Impor proyek dari berkas ekspor">
          <h2>Impor proyek (.json)</h2>
          <div className="file-import-box">
            <label>
              <span>Berkas JSON ekspor Dexter</span>
              <input
                type="file"
                accept="application/json,.json"
                onChange={(event) => {
                  const file = event.target.files?.[0];
                  if (file) {
                    void imporProyek(file);
                  }
                  event.target.value = "";
                }}
              />
            </label>
            {importError && <Alert title="Impor proyek gagal">{importError}</Alert>}
            <p className="dexter-fieldset-note">
              Impor membuat proyek baru milik akun Anda beserta ruang kerjanya.
              Format harus <code>dexter-proyek</code> versi 1; proyek contoh
              tidak dapat diekspor.
            </p>
          </div>
        </section>
      )}
    </div>
  );
}
