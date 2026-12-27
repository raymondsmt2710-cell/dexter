const LANGKAH = [
  { kode: "A", label: "Lokasi & Lahan", tersedia: true },
  { kode: "B", label: "Denah", tersedia: false },
  { kode: "C", label: "Analisis", tersedia: false },
  { kode: "D", label: "RAB", tersedia: false },
  { kode: "E", label: "3D", tersedia: false },
];

export default function StepIndicator() {
  return (
    <ol className="step-indicator" aria-label="Tahap studi kasus">
      {LANGKAH.map((langkah) => (
        <li
          key={langkah.kode}
          className={
            langkah.tersedia ? "step-indicator-item is-active" : "step-indicator-item"
          }
        >
          <span className="step-indicator-kode" aria-hidden="true">
            {langkah.kode}
          </span>
          <span className="step-indicator-label">{langkah.label}</span>
          {!langkah.tersedia && (
            <span className="step-indicator-status">belum tersedia</span>
          )}
        </li>
      ))}
    </ol>
  );
}
