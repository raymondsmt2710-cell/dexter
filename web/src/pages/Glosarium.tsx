import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import PageHeader from "../components/PageHeader";
import { GLOSSARY, cariGlosarium, glossaryById } from "../glossary";

export default function Glosarium() {
  const [params, setParams] = useSearchParams();
  const initialQ = params.get("q") ?? "";
  const targetId = params.get("istilah");
  const [query, setQuery] = useState(initialQ);
  const [kategori, setKategori] = useState("Semua");

  const kategoriList = useMemo(
    () => ["Semua", ...Array.from(new Set(GLOSSARY.map((entry) => entry.kategori)))],
    [],
  );

  const hasil = useMemo(() => {
    const dasar = cariGlosarium(query);
    return kategori === "Semua"
      ? dasar
      : dasar.filter((entry) => entry.kategori === kategori);
  }, [query, kategori]);

  const target = targetId ? glossaryById(targetId) : undefined;

  useEffect(() => {
    if (!targetId) {
      return;
    }
    const element = document.getElementById(`istilah-${targetId}`);
    if (element && typeof element.scrollIntoView === "function") {
      const reduceMotion = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
      element.scrollIntoView({
        block: "center",
        behavior: reduceMotion ? "auto" : "smooth",
      });
    }
  }, [targetId, hasil]);

  const ubahQuery = (nilai: string) => {
    setQuery(nilai);
    const next = new URLSearchParams(params);
    if (nilai.trim()) {
      next.set("q", nilai);
    } else {
      next.delete("q");
    }
    setParams(next, { replace: true });
  };

  return (
    <div className="dexter-page">
      <PageHeader
        eyebrow="Belajar"
        title="Glosarium istilah struktur dan tanah"
        lede="Definisi singkat, rumus, satuan, dan tautan ke halaman terkait. Istilah ditulis dalam bahasa sederhana; istilah yang belum dihitung Dexter dinyatakan terus terang."
        notes={
          <p className="dexter-disclaimer">
            <strong>Perkiraan awal.</strong> Glosarium adalah bahan belajar, bukan
            pengganti standar resmi, perhitungan insinyur, atau penyelidikan tanah.
          </p>
        }
      />

      <section className="panel glossary-controls">
        <label>
          <span>Cari istilah</span>
          <input
            type="search"
            value={query}
            placeholder="mis. eskalasi, sondir, gaya dalam"
            onChange={(event) => ubahQuery(event.target.value)}
          />
        </label>
        <label>
          <span>Kategori</span>
          <select value={kategori} onChange={(event) => setKategori(event.target.value)}>
            {kategoriList.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
        </label>
        <p className="dexter-fieldset-note" role="status">
          Menampilkan {hasil.length} dari {GLOSSARY.length} istilah.
          {target ? ` Istilah yang dirujuk: ${target.istilah}.` : ""}
        </p>
      </section>

      {hasil.length === 0 ? (
        <section className="panel">
          <p className="empty-state">
            Tidak ada istilah yang cocok dengan &quot;{query}&quot;. Coba kata lain
            atau pilih kategori Semua.
          </p>
        </section>
      ) : (
        <section className="glossary-grid" aria-label="Daftar istilah">
          {hasil.map((entry) => {
            const aktif = targetId === entry.id;
            return (
              <article
                key={entry.id}
                id={`istilah-${entry.id}`}
                className={aktif ? "dexter-card glossary-card is-target" : "dexter-card glossary-card"}
              >
                <p className="eyebrow">{entry.kategori}</p>
                <h2>{entry.istilah}</h2>
                <p>{entry.definisi}</p>
                {entry.rumus && (
                  <p className="glossary-formula">
                    <strong>Rumus:</strong> <code>{entry.rumus}</code>
                  </p>
                )}
                {entry.satuan && (
                  <p className="dexter-fieldset-note">
                    <strong>Satuan:</strong> {entry.satuan}
                  </p>
                )}
                {entry.terkait && entry.terkait.length > 0 && (
                  <p className="glossary-related">
                    Lihat juga:{" "}
                    {entry.terkait
                      .map((id) => glossaryById(id))
                      .filter((item): item is NonNullable<typeof item> => Boolean(item))
                      .map((item, index) => (
                        <span key={item.id}>
                          {index > 0 ? ", " : ""}
                          <Link to={`/glosarium?istilah=${encodeURIComponent(item.id)}`}>
                            {item.istilah}
                          </Link>
                        </span>
                      ))}
                  </p>
                )}
              </article>
            );
          })}
        </section>
      )}
    </div>
  );
}
