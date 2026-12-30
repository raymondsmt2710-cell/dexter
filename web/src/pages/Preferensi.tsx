import PageHeader from "../components/PageHeader";
import { usePreferences, type TextScale } from "../preferences";

const OPSI_UKURAN: { value: TextScale; label: string; contoh: string }[] = [
  { value: "normal", label: "Normal", contoh: "Teks standar" },
  { value: "besar", label: "Besar", contoh: "Teks lebih besar" },
  { value: "sangat-besar", label: "Sangat besar", contoh: "Teks paling besar" },
];

export default function Preferensi() {
  const { preferences, updatePreferences, resetPreferences } = usePreferences();

  return (
    <div className="dexter-page">
      <PageHeader
        eyebrow="Pengaturan"
        title="Preferensi tampilan dan mode belajar"
        lede="Atur ukuran teks, kontras tinggi, pengurangan gerak, dan mode belajar. Preferensi disimpan di peramban ini saja dan tidak dikirim ke server."
        notes={
          <p className="dexter-disclaimer">
            <strong>Catatan.</strong> Mode lapangan tetap diatur lewat tombol
            &quot;Mode lapangan&quot; di header dan memperbesar target sentuh serta
            kontras. Preferensi ini tidak mengubah hasil perhitungan.
          </p>
        }
      />

      <section className="panel preference-panel" aria-label="Pengaturan preferensi">
        <fieldset className="dexter-fieldset">
          <legend>Ukuran teks</legend>
          <div className="pref-check-grid">
            {OPSI_UKURAN.map((opsi) => (
              <label key={opsi.value} className="pref-check">
                <input
                  type="radio"
                  name="ukuran-teks"
                  value={opsi.value}
                  checked={preferences.textScale === opsi.value}
                  onChange={() => updatePreferences({ textScale: opsi.value })}
                />
                <span>
                  {opsi.label} — <small>{opsi.contoh}</small>
                </span>
              </label>
            ))}
          </div>
        </fieldset>

        <div className="preference-toggles">
          <label className="pref-check">
            <input
              type="checkbox"
              checked={preferences.highContrast}
              onChange={(event) =>
                updatePreferences({ highContrast: event.target.checked })
              }
            />
            <span>
              Kontras tinggi — pertebal batas, teks, dan fokus untuk layar lapangan
            </span>
          </label>
          <label className="pref-check">
            <input
              type="checkbox"
              checked={preferences.reduceMotion}
              onChange={(event) =>
                updatePreferences({ reduceMotion: event.target.checked })
              }
            />
            <span>
              Kurangi gerak — matikan transisi dan animasi kanvas/denyut
            </span>
          </label>
          <label className="pref-check">
            <input
              type="checkbox"
              checked={preferences.learningMode}
              onChange={(event) =>
                updatePreferences({ learningMode: event.target.checked })
              }
            />
            <span>
              Mode belajar — tampilkan catatan rumus, asumsi, dan istilah di
              halaman utama
            </span>
          </label>
        </div>

        <div className="preference-preview" aria-live="polite">
          <p className="eyebrow">Pratinjau</p>
          <h2>Contoh teks hasil perhitungan</h2>
          <p>
            Total RAB adalah <strong>perkiraan awal</strong>. Setiap harga membawa
            wilayah, sumber, dan tanggal. Tanpa data uji tanah, pondasi tidak
            ditentukan.
          </p>
          <p className="dexter-fieldset-note">
            Rumus eskalasi: faktor = (1 + r)^(hari / 365,25).
          </p>
        </div>

        <div className="report-actions">
          <button
            type="button"
            className="button-secondary"
            onClick={() => resetPreferences()}
          >
            Kembalikan ke bawaan
          </button>
        </div>
      </section>
    </div>
  );
}
