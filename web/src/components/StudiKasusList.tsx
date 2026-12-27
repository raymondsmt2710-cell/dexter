import { Link } from "react-router-dom";

import type { StudiKasusSummaryOut } from "../types";

interface StudiKasusListProps {
  items: StudiKasusSummaryOut[];
  onDelete: (id: number) => void;
}

function formatDiperbarui(iso: string): string {
  const tanggal = new Date(iso);
  if (Number.isNaN(tanggal.getTime())) {
    return iso;
  }
  return tanggal.toLocaleDateString("id-ID", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

export default function StudiKasusList({ items, onDelete }: StudiKasusListProps) {
  if (items.length === 0) {
    return (
      <p className="empty-state">
        Belum ada studi kasus. Klik &quot;Buat studi kasus baru&quot; untuk mulai
        mencatat lokasi dan lahan rumah Anda.
      </p>
    );
  }
  return (
    <ul className="dexter-list studi-kasus-list">
      {items.map((item) => (
        <li key={item.id} className="dexter-list-item studi-kasus-item">
          <div className="studi-kasus-item-main">
            <h2>
              <Link to={`/studi-kasus/${item.id}`}>{item.nama}</Link>
            </h2>
            <p>
              {item.alamat || "Alamat belum diisi"} · {item.panjang_m} x{" "}
              {item.lebar_m} m
            </p>
            <p className="studi-kasus-meta">
              Diperbarui {formatDiperbarui(item.diperbarui_pada)}
            </p>
          </div>
          <div className="studi-kasus-item-actions">
            <Link to={`/studi-kasus/${item.id}`} className="dexter-button dexter-button-secondary">
              Buka
            </Link>
            <button
              type="button"
              className="button-quiet"
              onClick={() => onDelete(item.id)}
            >
              Hapus
            </button>
          </div>
        </li>
      ))}
    </ul>
  );
}
