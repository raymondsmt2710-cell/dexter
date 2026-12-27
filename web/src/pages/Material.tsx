import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { describeApiError, getMaterialKatalog } from "../api";
import Alert from "../components/Alert";
import PageHeader from "../components/PageHeader";
import type { MaterialOut } from "../types";

export default function Material() {
  const [katalog, setKatalog] = useState<MaterialOut[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      try {
        const data = await getMaterialKatalog();
        if (!cancelled) {
          setKatalog(data);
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
  }, []);

  const atribut = katalog[0]?.atribut ?? [];

  return (
    <div className="dexter-page dexter-page-wide">
      <PageHeader
        eyebrow="Katalog Material"
        title="Perbandingan tujuh material bangunan"
        lede="Bandingkan kekuatan, berat, ketahanan, perawatan, harga lokal, dan dampak lingkungan untuk beton, baja, baja ringan, kayu, bambu, bata, dan bata ringan. Setiap sel mencantumkan sumber datanya."
        notes={
          <p className="dexter-disclaimer">
            <strong>Perkiraan awal.</strong> Nilai kualitatif di katalog ini adalah
            ringkasan edukatif, bukan angka desain atau ketentuan SNI. Harga lokal
            belum disurvei dan wajib diperiksa sesuai wilayah, mutu, volume, serta
            tanggal sebelum menyusun RAB.
          </p>
        }
        actions={
          <>
            <Link to="/rekomendasi" className="dexter-button">
              Susun rekomendasi awal
            </Link>
            <Link to="/gaya" className="dexter-button dexter-button-secondary">
              Lihat galeri gaya
            </Link>
          </>
        }
      />

      {error && <Alert>{error}</Alert>}

      {loading ? (
        <p className="empty-state">Memuat katalog material...</p>
      ) : katalog.length > 0 ? (
        <section className="panel">
          <h2>Matriks perbandingan material</h2>
          <p className="dexter-fieldset-note">
            Geser tabel ke kanan bila layar sempit. Arahkan kursor ke sumber
            untuk memeriksa tautan; sumber tercantum di setiap sel.
          </p>
          <div className="dexter-table-wrap">
            <table className="dexter-table material-table">
              <caption className="sr-only">
                Perbandingan tujuh material bangunan pada sembilan atribut
              </caption>
              <thead>
                <tr>
                  <th scope="col">Atribut</th>
                  {katalog.map((material) => (
                    <th key={material.slug} scope="col">
                      <strong>{material.nama}</strong>
                      <br />
                      <small className="dexter-fieldset-note">
                        {material.kategori}
                      </small>
                      <br />
                      <small className="material-desc">{material.deskripsi}</small>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {atribut.map((contoh) => (
                  <tr key={contoh.kunci}>
                    <th scope="row">{contoh.label}</th>
                    {katalog.map((material) => {
                      const item = material.atribut.find(
                        (a) => a.kunci === contoh.kunci,
                      );
                      return (
                        <td key={`${material.slug}-${contoh.kunci}`}>
                          {item ? (
                            <>
                              <strong>{item.nilai}</strong>
                              <p className="material-desc">{item.keterangan}</p>
                              <small className="material-source">
                                Sumber:{" "}
                                {item.sumber_url ? (
                                  <a
                                    href={item.sumber_url}
                                    target="_blank"
                                    rel="noreferrer noopener"
                                  >
                                    {item.sumber}
                                  </a>
                                ) : (
                                  item.sumber
                                )}
                              </small>
                            </>
                          ) : (
                            "Data belum tersedia"
                          )}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      ) : (
        !error && <p className="empty-state">Belum ada data material.</p>
      )}
    </div>
  );
}
