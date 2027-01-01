import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import {
  apiUrl,
  createShareLink,
  deleteShareLink,
  describeApiError,
  exportProject,
  getProject,
  getProjectSummary,
  getProjectWorkspace,
  getShareLinks,
  getWorkspaceRevisions,
  importProject,
  putProjectWorkspace,
  restoreWorkspaceRevision,
} from "../api";
import { useAuth } from "../auth";
import Alert from "../components/Alert";
import PageHeader from "../components/PageHeader";
import type {
  KeputusanIn,
  ProjectOut,
  RevisiRuangKerjaOut,
  RingkasanOut,
  RuangKerjaOut,
  StatusKeputusan,
  TahapIn,
  TautanBagikanOut,
} from "../types";
import { TAHAP_PROYEK } from "../workspace";

const STATUS_KEPUTUSAN: { value: StatusKeputusan; label: string }[] = [
  { value: "catatan", label: "Catatan" },
  { value: "diterapkan", label: "Diterapkan" },
  { value: "ditolak", label: "Ditolak" },
];

function timelineAwal(): TahapIn[] {
  return TAHAP_PROYEK.map((tahap) => ({
    kode: tahap.kode,
    label: tahap.label,
    selesai: false,
    catatan: "",
  }));
}

function bacaParameter(teks: string): Record<string, unknown> | null {
  try {
    const parsed: unknown = JSON.parse(teks);
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
      return null;
    }
    return parsed as Record<string, unknown>;
  } catch {
    return null;
  }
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

export default function ProjectDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { user } = useAuth();
  const [project, setProject] = useState<ProjectOut | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const [workspace, setWorkspace] = useState<RuangKerjaOut | null>(null);
  const [workspaceError, setWorkspaceError] = useState<string | null>(null);
  const [decisions, setDecisions] = useState<KeputusanIn[]>([]);
  const [timeline, setTimeline] = useState<TahapIn[]>(() => timelineAwal());
  const [parametersText, setParametersText] = useState("{}");
  const [catatan, setCatatan] = useState("");
  const [revisions, setRevisions] = useState<RevisiRuangKerjaOut[]>([]);
  const [shares, setShares] = useState<TautanBagikanOut[]>([]);
  const [summary, setSummary] = useState<RingkasanOut | null>(null);
  const [status, setStatus] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const [newJudul, setNewJudul] = useState("");
  const [newKeputusan, setNewKeputusan] = useState("");
  const [newAlasan, setNewAlasan] = useState("");
  const [newStatus, setNewStatus] = useState<StatusKeputusan>("catatan");
  const [importError, setImportError] = useState<string | null>(null);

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
          setError(describeApiError(caught));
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

  useEffect(() => {
    let cancelled = false;
    if (!id || !user) {
      setWorkspace(null);
      return;
    }
    const load = async () => {
      setWorkspaceError(null);
      try {
        const [data, revisi, tautan] = await Promise.all([
          getProjectWorkspace(id),
          getWorkspaceRevisions(id),
          getShareLinks(id),
        ]);
        if (cancelled) {
          return;
        }
        setWorkspace(data);
        setDecisions(data.decisions);
        setTimeline(data.timeline.length > 0 ? data.timeline : timelineAwal());
        setParametersText(JSON.stringify(data.parameters, null, 2));
        setRevisions(revisi);
        setShares(tautan);
      } catch (caught) {
        if (!cancelled) {
          setWorkspaceError(describeApiError(caught));
        }
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, [id, user]);

  const jumlahSelesai = useMemo(
    () => timeline.filter((item) => item.selesai).length,
    [timeline],
  );

  const tambahKeputusan = () => {
    const judul = newJudul.trim();
    const isi = newKeputusan.trim();
    if (!judul || !isi) {
      setWorkspaceError("Judul dan isi keputusan wajib diisi.");
      return;
    }
    const idKeputusan = `keputusan-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
    setDecisions((prev) => [
      ...prev,
      {
        id: idKeputusan,
        judul,
        keputusan: isi,
        alasan: newAlasan.trim(),
        status: newStatus,
      },
    ]);
    setNewJudul("");
    setNewKeputusan("");
    setNewAlasan("");
    setNewStatus("catatan");
    setWorkspaceError(null);
  };

  const ubahStatusKeputusan = (index: number, statusBaru: StatusKeputusan) => {
    setDecisions((prev) =>
      prev.map((item, i) => (i === index ? { ...item, status: statusBaru } : item)),
    );
  };

  const hapusKeputusan = (index: number) => {
    setDecisions((prev) => prev.filter((_, i) => i !== index));
  };

  const simpanWorkspace = async () => {
    if (!id) {
      return;
    }
    const params = bacaParameter(parametersText);
    if (!params) {
      setWorkspaceError("Parameter harus objek JSON yang valid (bukan array/null).");
      return;
    }
    setBusy(true);
    setWorkspaceError(null);
    setStatus(null);
    try {
      const data = await putProjectWorkspace(id, {
        decisions,
        timeline,
        parameters: params,
        catatan,
      });
      setWorkspace(data);
      setCatatan("");
      setStatus(`Ruang kerja tersimpan sebagai revisi nomor ${data.nomor_revisi}.`);
      setRevisions(await getWorkspaceRevisions(id));
    } catch (caught) {
      setWorkspaceError(describeApiError(caught));
    } finally {
      setBusy(false);
    }
  };

  const pulihkanRevisi = async (nomor: number) => {
    if (!id) {
      return;
    }
    setBusy(true);
    setWorkspaceError(null);
    setStatus(null);
    try {
      const data = await restoreWorkspaceRevision(id, nomor);
      setWorkspace(data);
      setDecisions(data.decisions);
      setTimeline(data.timeline.length > 0 ? data.timeline : timelineAwal());
      setParametersText(JSON.stringify(data.parameters, null, 2));
      setStatus(`Revisi ${nomor} dipulihkan menjadi revisi nomor ${data.nomor_revisi}.`);
      setRevisions(await getWorkspaceRevisions(id));
    } catch (caught) {
      setWorkspaceError(describeApiError(caught));
    } finally {
      setBusy(false);
    }
  };

  const buatTautan = async () => {
    if (!id) {
      return;
    }
    setBusy(true);
    setWorkspaceError(null);
    try {
      const link = await createShareLink(id);
      setShares((prev) => [link, ...prev]);
      setStatus("Tautan baca-saja dibuat. Salin tautan di daftar bawah.");
    } catch (caught) {
      setWorkspaceError(describeApiError(caught));
    } finally {
      setBusy(false);
    }
  };

  const cabutTautan = async (shareId: number) => {
    if (!id) {
      return;
    }
    setBusy(true);
    setWorkspaceError(null);
    try {
      await deleteShareLink(id, shareId);
      setShares((prev) =>
        prev.map((item) =>
          item.id === shareId
            ? { ...item, aktif: false, dicabut_pada: new Date().toISOString() }
            : item,
        ),
      );
      setStatus("Tautan berbagi dicabut.");
    } catch (caught) {
      setWorkspaceError(describeApiError(caught));
    } finally {
      setBusy(false);
    }
  };

  const muatRingkasan = async () => {
    if (!id) {
      return;
    }
    setBusy(true);
    setWorkspaceError(null);
    try {
      setSummary(await getProjectSummary(id));
    } catch (caught) {
      setWorkspaceError(describeApiError(caught));
    } finally {
      setBusy(false);
    }
  };

  const ekspor = async () => {
    if (!id) {
      return;
    }
    setBusy(true);
    setWorkspaceError(null);
    try {
      const data = await exportProject(id);
      unduhJson(`proyek-dexter-${id}.json`, data);
      setStatus("Berkas ekspor JSON diunduh.");
    } catch (caught) {
      setWorkspaceError(describeApiError(caught));
    } finally {
      setBusy(false);
    }
  };

  const imporBerkas = async (file: File) => {
    setImportError(null);
    setWorkspaceError(null);
    try {
      const teks = await file.text();
      const parsed = JSON.parse(teks) as unknown;
      const hasil = await importProject(parsed as never);
      navigate(`/proyek/${hasil.id}`);
    } catch (caught) {
      setImportError(
        caught instanceof SyntaxError
          ? "Berkas bukan JSON yang valid."
          : describeApiError(caught),
      );
    }
  };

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
      <PageHeader
        eyebrow="Ringkasan Proyek"
        title={project.nama}
        notes={
          <p className="dexter-disclaimer">
            <strong>Perkiraan awal.</strong> Data proyek dan ruang kerja ini
            membantu mencatat keputusan, bukan pengganti perhitungan dan
            pengesahan insinyur sipil.
          </p>
        }
      />

      {project.kawasan_id && (
        <p className="dexter-fieldset-note">
          <Link to={`/kawasan/${project.kawasan_id}`}>
            Bagian dari kawasan {project.kawasan_nama ?? `#${project.kawasan_id}`}
          </Link>
          {project.zona_nama ? ` · Zona ${project.zona_nama}` : ""}
        </p>
      )}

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
        <Link
          to={`/alur?proyek=${project.id}`}
          className="dexter-button dexter-button-secondary"
        >
          Lihat alur proyek
        </Link>
      </div>

      <section className="panel" aria-label="Ruang kerja proyek">
        <h2>Ruang kerja Tahap 2</h2>
        {!user ? (
          <p className="dexter-fieldset-note">
            <Link to="/masuk">Masuk</Link> untuk menyimpan keputusan, checklist,
            parameter, revisi, dan tautan baca-saja pada proyek ini. Anda tetap
            dapat mengunduh ringkasan, lembar diskusi, dan ekspor JSON.
          </p>
        ) : workspaceError ? (
          <Alert title="Ruang kerja">{workspaceError}</Alert>
        ) : (
          <>
            {status && (
              <p className="dexter-fieldset-note" role="status">
                {status}
              </p>
            )}
            <div className="workspace-panel-grid">
              <div className="workspace-subpanel">
                <h3>Keputusan</h3>
                {decisions.length === 0 ? (
                  <p className="dexter-fieldset-note">
                    Belum ada keputusan tercatat.
                  </p>
                ) : (
                  <ul className="dexter-list">
                    {decisions.map((item, index) => (
                      <li key={item.id} className="dexter-list-item">
                        <strong>{item.judul}</strong>
                        <p>{item.keputusan}</p>
                        {item.alasan && (
                          <p className="dexter-fieldset-note">Alasan: {item.alasan}</p>
                        )}
                        <div className="inline-fields">
                          <label>
                            <span>Status</span>
                            <select
                              value={item.status}
                              aria-label={`Status keputusan ${item.judul}`}
                              onChange={(event) =>
                                ubahStatusKeputusan(
                                  index,
                                  event.target.value as StatusKeputusan,
                                )
                              }
                            >
                              {STATUS_KEPUTUSAN.map((opsi) => (
                                <option key={opsi.value} value={opsi.value}>
                                  {opsi.label}
                                </option>
                              ))}
                            </select>
                          </label>
                          <button
                            type="button"
                            className="dexter-button-tertiary"
                            onClick={() => hapusKeputusan(index)}
                          >
                            Hapus dari daftar
                          </button>
                        </div>
                      </li>
                    ))}
                  </ul>
                )}
                <div className="inline-fields">
                  <label>
                    <span>Judul keputusan</span>
                    <input
                      type="text"
                      value={newJudul}
                      maxLength={300}
                      onChange={(event) => setNewJudul(event.target.value)}
                    />
                  </label>
                  <label>
                    <span>Status</span>
                    <select
                      value={newStatus}
                      onChange={(event) =>
                        setNewStatus(event.target.value as StatusKeputusan)
                      }
                    >
                      {STATUS_KEPUTUSAN.map((opsi) => (
                        <option key={opsi.value} value={opsi.value}>
                          {opsi.label}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label>
                    <span>Keputusan</span>
                    <input
                      type="text"
                      value={newKeputusan}
                      maxLength={500}
                      onChange={(event) => setNewKeputusan(event.target.value)}
                    />
                  </label>
                  <label>
                    <span>Alasan (opsional)</span>
                    <input
                      type="text"
                      value={newAlasan}
                      maxLength={1000}
                      onChange={(event) => setNewAlasan(event.target.value)}
                    />
                  </label>
                </div>
                <button
                  type="button"
                  className="dexter-button-secondary"
                  onClick={tambahKeputusan}
                >
                  Tambah keputusan ke daftar
                </button>
              </div>

              <div className="workspace-subpanel">
                <h3>Checklist tahap ({jumlahSelesai}/{timeline.length})</h3>
                <ul className="dexter-list">
                  {timeline.map((tahap, index) => (
                    <li key={tahap.kode} className="dexter-list-item">
                      <label className="pref-check">
                        <input
                          type="checkbox"
                          checked={tahap.selesai}
                          onChange={(event) =>
                            setTimeline((prev) =>
                              prev.map((item, i) =>
                                i === index
                                  ? { ...item, selesai: event.target.checked }
                                  : item,
                              ),
                            )
                          }
                        />
                        <span>
                          {tahap.kode} — {tahap.label}
                        </span>
                      </label>
                      <input
                        type="text"
                        aria-label={`Catatan tahap ${tahap.label}`}
                        placeholder="Catatan singkat tahap (opsional)"
                        maxLength={500}
                        value={tahap.catatan}
                        onChange={(event) =>
                          setTimeline((prev) =>
                            prev.map((item, i) =>
                              i === index ? { ...item, catatan: event.target.value } : item,
                            ),
                          )
                        }
                      />
                    </li>
                  ))}
                </ul>
              </div>

              <div className="workspace-subpanel">
                <h3>Parameter &amp; simpan</h3>
                <label>
                  <span>Parameter ruang kerja (JSON objek, maks. 50 KB)</span>
                  <textarea
                    rows={8}
                    value={parametersText}
                    spellCheck={false}
                    onChange={(event) => setParametersText(event.target.value)}
                  />
                </label>
                <label>
                  <span>Catatan revisi (opsional)</span>
                  <input
                    type="text"
                    value={catatan}
                    maxLength={500}
                    placeholder="mis. Sikap pindah ke opsi B"
                    onChange={(event) => setCatatan(event.target.value)}
                  />
                </label>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void simpanWorkspace()}
                >
                  {busy ? "Menyimpan…" : "Simpan ruang kerja"}
                </button>
                <p className="dexter-fieldset-note">
                  {workspace?.updated_at
                    ? `Terakhir disimpan: ${new Date(workspace.updated_at).toLocaleString("id-ID")} · revisi ${workspace.nomor_revisi}.`
                    : "Belum pernah disimpan; revisi pertama akan dibuat saat menyimpan."}
                </p>
              </div>
            </div>

            <div className="workspace-panel-grid" style={{ marginTop: "1rem" }}>
              <div className="workspace-subpanel">
                <h3>Riwayat revisi</h3>
                {revisions.length === 0 ? (
                  <p className="dexter-fieldset-note">Belum ada revisi.</p>
                ) : (
                  <ul className="revision-list">
                    {revisions.slice(0, 10).map((revisi) => (
                      <li key={revisi.nomor} className="revision-item">
                        <div>
                          <strong>Revisi {revisi.nomor}</strong>{" "}
                          <small>
                            {new Date(revisi.dibuat_pada).toLocaleString("id-ID")}
                          </small>
                          {revisi.catatan && <p>{revisi.catatan}</p>}
                        </div>
                        <button
                          type="button"
                          className="dexter-button-secondary"
                          disabled={busy}
                          onClick={() => void pulihkanRevisi(revisi.nomor)}
                        >
                          Pulihkan
                        </button>
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              <div className="workspace-subpanel">
                <h3>Berbagi baca-saja</h3>
                <button
                  type="button"
                  className="dexter-button-secondary"
                  disabled={busy}
                  onClick={() => void buatTautan()}
                >
                  Buat tautan baca-saja
                </button>
                {shares.length === 0 ? (
                  <p className="dexter-fieldset-note">
                    Belum ada tautan. Tautan hanya menampilkan ringkasan dan
                    lembar diskusi; tidak memberi akses ubah.
                  </p>
                ) : (
                  <ul className="revision-list">
                    {shares.map((tautan) => {
                      const alamat =
                        typeof window !== "undefined"
                          ? `${window.location.origin}${tautan.tautan}`
                          : tautan.tautan;
                      return (
                        <li key={tautan.id} className="revision-item">
                          <div className="share-link-row">
                            <code>{alamat}</code>
                            <span
                              className={
                                tautan.aktif
                                  ? "status-pill status-ok"
                                  : "status-pill status-warn"
                              }
                            >
                              {tautan.aktif ? "Aktif" : "Dicabut"}
                            </span>
                            {tautan.aktif && (
                              <Link
                                className="dexter-link-button"
                                to={tautan.tautan}
                              >
                                Buka
                              </Link>
                            )}
                          </div>
                          {tautan.aktif && (
                            <button
                              type="button"
                              className="dexter-button-tertiary"
                              disabled={busy}
                              onClick={() => void cabutTautan(tautan.id)}
                            >
                              Cabut
                            </button>
                          )}
                        </li>
                      );
                    })}
                  </ul>
                )}
              </div>
            </div>
          </>
        )}
      </section>

      <section className="panel" aria-label="Ringkasan dan ekspor proyek">
        <h2>Ringkasan, diskusi, dan ekspor/impor</h2>
        <div className="report-actions">
          <button
            type="button"
            className="dexter-button-secondary"
            disabled={busy}
            onClick={() => void muatRingkasan()}
          >
            Muat ringkasan keputusan
          </button>
          <a
            className="dexter-button-secondary"
            href={apiUrl(`/api/proyek/${project.id}/ringkasan.md`)}
            download={`ringkasan-proyek-${project.id}.md`}
          >
            Unduh ringkasan (.md)
          </a>
          <a
            className="dexter-button-secondary"
            href={apiUrl(`/api/proyek/${project.id}/diskusi.md`)}
            download={`diskusi-insinyur-${project.id}.md`}
          >
            Unduh lembar diskusi (.md)
          </a>
          <button
            type="button"
            className="dexter-button-secondary"
            disabled={busy}
            onClick={() => void ekspor()}
          >
            Ekspor proyek (.json)
          </button>
        </div>

        {user && (
          <div className="file-import-box" style={{ marginTop: "0.75rem" }}>
            <label>
              <span>Impor proyek dari berkas JSON ekspor Dexter</span>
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
            {importError && <p className="field-error">{importError}</p>}
            <p className="dexter-fieldset-note">
              Impor membuat proyek baru milik akun Anda beserta ruang kerjanya.
              Proyek bertanda data contoh tidak dapat diekspor.
            </p>
          </div>
        )}

        {summary && (
          <div style={{ marginTop: "1rem" }}>
            <h3>Ringkasan: {summary.nama}</h3>
            <p className="dexter-fieldset-note">
              {summary.decisions.length} keputusan · {summary.timeline.length}{" "}
              tahap checklist · {summary.jumlah_revisi} revisi.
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
                <h4>Daftar keputusan</h4>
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
    </div>
  );
}
