interface MissingDataPanelProps {
  items: string[];
  title?: string;
  note?: string;
}

/** Panel jujur tentang data yang belum tersedia sebelum keputusan desain. */
export default function MissingDataPanel({
  items,
  title = "Data yang masih hilang",
  note = "Dexter tidak mengisi data yang belum Anda berikan. Lengkapi data ini dan konsultasikan dengan insinyur sipil atau ahli geoteknik sebelum keputusan desain.",
}: MissingDataPanelProps) {
  return (
    <section className="panel missing-data-panel" aria-label={title}>
      <h2>{title}</h2>
      {items.length === 0 ? (
        <p className="dexter-fieldset-note">
          Data minimum yang dicatat sudah terisi. Verifikasi lapangan dan
          pengesahan insinyur tetap diperlukan.
        </p>
      ) : (
        <ul className="dexter-list missing-data-list">
          {items.map((item) => (
            <li key={item} className="dexter-list-item">
              {item}
            </li>
          ))}
        </ul>
      )}
      <p className="dexter-fieldset-note">{note}</p>
    </section>
  );
}
