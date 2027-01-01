/** Peta skematis 2D kawasan: merender SVG dari API atau cadangan yang dapat diakses. */

interface PetaKawasanProps {
  svg: string | null;
  nama?: string;
  loading?: boolean;
  error?: string | null;
}

const CATATAN_PETA =
  "Peta skematis, bukan denah to-scale atau peta GIS. Posisi zona hanya " +
  "gambaran kasar koordinat 0–100 untuk membantu membaca tata ruang.";

export default function PetaKawasan({
  svg,
  nama,
  loading = false,
  error = null,
}: PetaKawasanProps) {
  return (
    <figure className="kawasan-peta-figure">
      {error && <p className="field-error">{error}</p>}
      {loading && !svg ? (
        <p className="empty-state">Memuat peta skematis…</p>
      ) : svg ? (
        <div
          className="kawasan-peta"
          dangerouslySetInnerHTML={{ __html: svg }}
        />
      ) : (
        <svg
          className="kawasan-peta-fallback"
          viewBox="0 0 320 100"
          role="img"
          aria-label={`Peta skematis kawasan ${nama ?? ""}`.trim()}
        >
          <rect
            x="2"
            y="2"
            width="316"
            height="96"
            rx="10"
            fill="#eef3f8"
            stroke="#b9c6d6"
          />
          <text
            x="160"
            y="55"
            textAnchor="middle"
            fontSize="12"
            fill="#17457f"
          >
            Peta skematis belum tersedia
          </text>
        </svg>
      )}
      <figcaption className="dexter-fieldset-note">{CATATAN_PETA}</figcaption>
    </figure>
  );
}
