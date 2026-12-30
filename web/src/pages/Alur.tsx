import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { describeApiError, getProjectSummary, getProjects } from "../api";
import { useAuth } from "../auth";
import MissingDataPanel from "../components/MissingDataPanel";
import PageHeader from "../components/PageHeader";
import type { ProjectSummaryOut, RingkasanOut } from "../types";

const TAHAP_ALUR = [
  {
    nomor: 1,
    judul: "Data proyek dan lahan",
    keterangan:
      "Isi fungsi bangunan, lokasi, luas, jumlah lantai, dan sistem struktur. Data ini menjadi dasar estimasi material dan RAB.",
    tautan: (id: string | null) => (id ? `/proyek/${id}` : "/proyek"),
    label: "Buka data proyek",
  },
  {
    nomor: 2,
    judul: "Data tanah dan bahaya",
    keterangan:
      "Catat hasil sondir/CPT, boring/SPT, muka air tanah, dan status bahaya dari sumber resmi. Kosongkan bila belum ada data uji.",
    tautan: () => "/tanah",
    label: "Isi data tanah",
  },
  {
    nomor: 3,
    judul: "Material dan gaya arsitektur",
    keterangan:
      "Bandingkan katalog material dan gaya untuk memberi preferensi pada tahap rekomendasi.",
    tautan: () => "/material",
    label: "Lihat material",
  },
  {
    nomor: 4,
    judul: "Rekomendasi opsi",
    keterangan:
      "Susun 2–3 opsi struktur, material, gaya, dan biaya beserta risiko, asumsi, dan data yang hilang.",
    tautan: () => "/rekomendasi",
    label: "Susun rekomendasi",
  },
  {
    nomor: 5,
    judul: "Analisis rangka 3D",
    keterangan:
      "Periksa perilaku elastis linier rangka: deformasi, reaksi tumpuan, dan cek awal kelengkapan SNI.",
    tautan: (id: string | null) => (id ? `/analisis?proyek=${id}` : "/analisis"),
    label: "Buka analisis",
  },
  {
    nomor: 6,
    judul: "RAB dan laporan",
    keterangan:
      "Impor harga daerah bertanggal, lihat rentang dan eskalasi, lalu unduh ringkasan keputusan dan lembar diskusi insinyur.",
    tautan: (id: string | null) => (id ? `/rab?proyek=${id}` : "/rab"),
    label: "Susun RAB",
  },
];

const DATA_HILANG_UMUM = [
  "Data uji tanah (sondir/CPT, boring/SPT, muka air tanah) dan status bahaya dari sumber resmi.",
  "Perhitungan beban, kombinasi beban, dan parameter gempa yang berlaku.",
  "Hasil analisis struktur terverifikasi beserta gaya dalam elemen.",
  "Survei harga wilayah, sumber, dan tanggal yang berlaku untuk RAB.",
];

export default function Alur() {
  const { user } = useAuth();
  const [params, setParams] = useSearchParams();
  const proyekParam = params.get("proyek") ?? "";
  const [projects, setProjects] = useState<ProjectSummaryOut[]>([]);
  const [selectedId, setSelectedId] = useState(proyekParam);
  const [summary, setSummary] = useState<RingkasanOut | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setSelectedId(proyekParam);
  }, [proyekParam]);

  useEffect(() => {
    let cancelled = false;
    if (!user) {
      setProjects([]);
      return;
    }
    const load = async () => {
      try {
        const data = await getProjects();
        if (!cancelled) {
          setProjects(data);
        }
      } catch {
        if (!cancelled) {
          setProjects([]);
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
    if (!selectedId || !/^\d+$/.test(selectedId)) {
      setSummary(null);
      return;
    }
    const load = async () => {
      setError(null);
      try {
        const data = await getProjectSummary(selectedId);
        if (!cancelled) {
          setSummary(data);
        }
      } catch (caught) {
        if (!cancelled) {
          setSummary(null);
          setError(describeApiError(caught));
        }
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, [selectedId]);

  const pilihProyek = (id: string) => {
    setSelectedId(id);
    const next = new URLSearchParams(params);
    if (id) {
      next.set("proyek", id);
    } else {
      next.delete("proyek");
    }
    setParams(next, { replace: true });
  };

  const dataHilang = summary?.data_hilang?.length ? summary.data_hilang : DATA_HILANG_UMUM;
  const selesai = summary?.timeline.filter((item) => item.selesai).length ?? 0;

  return (
    <div className="dexter-page">
      <PageHeader
        eyebrow="Alur Proyek"
        title="Alur proyek terpadu dari lahan sampai laporan"
        lede="Urutan kerja yang disarankan agar setiap angka dapat ditelusuri: data proyek, tanah, opsi, analisis, RAB, lalu laporan. Panel data hilang selalu ditampilkan agar batas pengetahuan jelas."
        notes={
          <p className="dexter-disclaimer">
            <strong>Perkiraan awal.</strong> Alur ini panduan belajar dan
            perencanaan awal, bukan pengganti proses desain dan pengesahan
            insinyur sipil.
          </p>
        }
      />

      <section className="panel alur-project-picker">
        <h2>Pilih proyek tersimpan</h2>
        {user ? (
          <>
            <label>
              <span>Proyek milik akun Anda</span>
              <select
                value={selectedId}
                onChange={(event) => pilihProyek(event.target.value)}
              >
                <option value="">— Tanpa proyek (panduan umum) —</option>
                {projects.map((project) => (
                  <option key={project.id} value={String(project.id)}>
                    {project.nama} — {project.kabupaten}, {project.provinsi}
                  </option>
                ))}
              </select>
            </label>
            {summary && (
              <p className="dexter-fieldset-note" role="status">
                Proyek <strong>{summary.nama}</strong>: {summary.decisions.length}{" "}
                keputusan tercatat, {selesai} dari {summary.timeline.length || 0}{" "}
                tahap checklist selesai, {summary.jumlah_revisi} revisi ruang kerja.
              </p>
            )}
          </>
        ) : (
          <p className="dexter-fieldset-note">
            Masuk ke akun untuk memilih proyek tersimpan dan melihat keputusan
            serta checklist-nya. Panduan alur di bawah tetap bisa dipakai tanpa
            akun.
          </p>
        )}
        {error && <p className="field-error">{error}</p>}
      </section>

      <ol className="alur-steps">
        {TAHAP_ALUR.map((tahap) => (
          <li key={tahap.nomor} className="dexter-card alur-step">
            <p className="eyebrow">Tahap {tahap.nomor}</p>
            <h2>{tahap.judul}</h2>
            <p>{tahap.keterangan}</p>
            <Link
              className="dexter-button dexter-button-secondary"
              to={tahap.tautan(selectedId || null)}
            >
              {tahap.label}
            </Link>
          </li>
        ))}
      </ol>

      <MissingDataPanel
        items={dataHilang}
        title="Data hilang pada alur proyek"
        note="Data ini tidak diisi otomatis oleh Dexter. Tanpa data uji tanah, Dexter tidak menentukan jenis, dimensi, atau tulangan pondasi."
      />

      {summary && summary.peringatan.length > 0 && (
        <section className="panel" aria-label="Peringatan proyek">
          <h2>Peringatan proyek</h2>
          <ul className="dexter-list">
            {summary.peringatan.map((item) => (
              <li key={item} className="dexter-list-item">
                {item}
              </li>
            ))}
          </ul>
        </section>
      )}

      {summary && summary.decisions.length > 0 && (
        <section className="panel" aria-label="Keputusan proyek">
          <h2>Keputusan tercatat</h2>
          <ul className="dexter-list">
            {summary.decisions.map((item) => (
              <li key={item.id} className="dexter-list-item">
                <strong>{item.judul}</strong>{" "}
                <span className="status-pill">{item.status}</span>
                <p>{item.keputusan}</p>
                {item.alasan && (
                  <p className="dexter-fieldset-note">Alasan: {item.alasan}</p>
                )}
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
