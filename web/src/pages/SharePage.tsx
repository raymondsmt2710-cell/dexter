import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";

import { describeApiError, getPublicShare } from "../api";
import Alert from "../components/Alert";
import PageHeader from "../components/PageHeader";
import type { BagikanPublikOut } from "../types";

/** Tautan baca-saja: menampilkan ringkasan proyek tanpa kontrol ubah. */
export default function SharePage() {
  const { token } = useParams<{ token: string }>();
  const [data, setData] = useState<BagikanPublikOut | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      if (!token) {
        setError("Tautan tidak valid.");
        setLoading(false);
        return;
      }
      setLoading(true);
      try {
        const hasil = await getPublicShare(token);
        if (!cancelled) {
          setData(hasil);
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
  }, [token]);

  if (loading) {
    return (
      <div className="dexter-page">
        <PageHeader
          eyebrow="Tautan Baca-Saja"
          title="Memuat ringkasan proyek"
        />
        <p className="empty-state" role="status">
          Memuat ringkasan baca-saja…
        </p>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="dexter-page">
        <PageHeader
          eyebrow="Tautan Baca-Saja"
          title="Tautan tidak tersedia"
        />
        <Alert>{error ?? "Tautan bagikan tidak ditemukan atau sudah dicabut."}</Alert>
      </div>
    );
  }

  return (
    <div className="dexter-page">
      <PageHeader
        eyebrow="Tautan Baca-Saja"
        title={data.proyek.nama}
        lede={`${data.proyek.kabupaten}, ${data.proyek.provinsi} · ${data.proyek.luas_m2} m² · ${data.proyek.jumlah_lantai} lantai · ${data.proyek.sistem_struktur}`}
        notes={
          <p className="dexter-disclaimer">
            <strong>{data.label}.</strong> Halaman ini hanya untuk dibaca. Data
            yang tampil adalah ringkasan keputusan yang dibagikan pemilik proyek,
            bukan dokumen desain final.
          </p>
        }
      />
      <section className="panel">
        <h2>Keputusan tercatat</h2>
        {data.ruang_kerja.decisions.length === 0 ? (
          <p className="dexter-fieldset-note">Belum ada keputusan yang dicatat.</p>
        ) : (
          <ul className="dexter-list">
            {data.ruang_kerja.decisions.map((item) => (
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
        )}
      </section>
      <section className="panel">
        <h2>Ringkasan proyek (Markdown)</h2>
        <pre className="markdown-preview">{data.ringkasan_markdown}</pre>
      </section>
      <section className="panel">
        <h2>Lembar diskusi insinyur</h2>
        <pre className="markdown-preview">{data.diskusi_markdown}</pre>
      </section>
      <p className="dexter-fieldset-note">
        Dibagikan pada {new Date(data.dibuat_pada).toLocaleString("id-ID")}.
        Pemilik proyek dapat mencabut tautan ini kapan saja.
      </p>
    </div>
  );
}
