import { batasGrafikTanah } from "../soilChart";
import type { SeriTanahOut } from "../types";

interface SoilDepthChartProps {
  seri: SeriTanahOut[];
}

const WIDTH = 360;
const HEIGHT = 280;
const PAD = { kiri: 54, kanan: 18, atas: 22, bawah: 38 };

/**
 * Kurva kedalaman sederhana: kedalaman ke bawah pada sumbu vertikal dan
 * nilai bacaan pada sumbu horizontal. Hanya menampilkan data pengguna; tidak
 * menyimpulkan jenis/dimensi pondasi.
 */
export default function SoilDepthChart({ seri }: SoilDepthChartProps) {
  if (seri.length === 0) {
    return null;
  }
  return (
    <div className="soil-chart-grid">
      {seri.map((item) => {
        const batas = batasGrafikTanah([item]);
        const plotW = WIDTH - PAD.kiri - PAD.kanan;
        const plotH = HEIGHT - PAD.atas - PAD.bawah;
        const xDari = (nilai: number) =>
          PAD.kiri + ((nilai - batas.nilaiMin) / (batas.nilaiMaks - batas.nilaiMin)) * plotW;
        const yDari = (kedalaman: number) =>
          PAD.atas + (kedalaman / batas.kedalamanMaks) * plotH;
        const titik = item.bacaan
          .slice()
          .sort((a, b) => a.kedalaman_m - b.kedalaman_m);
        const polyline = titik
          .map((bacaan) => `${xDari(bacaan.nilai).toFixed(1)},${yDari(bacaan.kedalaman_m).toFixed(1)}`)
          .join(" ");
        const label = `Kurva kedalaman ${item.jenis} titik ${item.titik}: ${titik.length} bacaan, satuan ${item.satuan}. Kedalaman ke bawah, nilai ke kanan. Bukan kesimpulan pondasi.`;

        return (
          <figure key={`${item.titik}-${item.jenis}`} className="dexter-card soil-chart-card">
            <figcaption>
              <strong>{item.titik}</strong> — {item.jenis} ({item.satuan})
            </figcaption>
            <svg
              className="soil-chart-svg"
              viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
              role="img"
              aria-label={label}
            >
              <rect x="0" y="0" width={WIDTH} height={HEIGHT} fill="transparent" />
              <line
                x1={PAD.kiri}
                y1={PAD.atas}
                x2={PAD.kiri}
                y2={PAD.atas + plotH}
                stroke="#46535f"
                strokeWidth="1.2"
              />
              <line
                x1={PAD.kiri}
                y1={PAD.atas}
                x2={PAD.kiri + plotW}
                y2={PAD.atas}
                stroke="#46535f"
                strokeWidth="1.2"
              />
              {[0, 0.25, 0.5, 0.75, 1].map((fraksi) => {
                const depth = batas.kedalamanMaks * fraksi;
                const y = yDari(depth);
                return (
                  <g key={`d-${fraksi}`}>
                    <line
                      x1={PAD.kiri - 4}
                      y1={y}
                      x2={PAD.kiri}
                      y2={y}
                      stroke="#46535f"
                    />
                    <text x={PAD.kiri - 8} y={y + 4} textAnchor="end" fontSize="10" fill="#46535f">
                      {depth.toFixed(1)}
                    </text>
                  </g>
                );
              })}
              {[0, 0.5, 1].map((fraksi) => {
                const nilai = batas.nilaiMin + (batas.nilaiMaks - batas.nilaiMin) * fraksi;
                const x = xDari(nilai);
                return (
                  <g key={`n-${fraksi}`}>
                    <line
                      x1={x}
                      y1={PAD.atas + plotH}
                      x2={x}
                      y2={PAD.atas + plotH + 4}
                      stroke="#46535f"
                    />
                    <text
                      x={x}
                      y={PAD.atas + plotH + 16}
                      textAnchor="middle"
                      fontSize="10"
                      fill="#46535f"
                    >
                      {nilai.toFixed(1)}
                    </text>
                  </g>
                );
              })}
              <text x={WIDTH / 2} y={HEIGHT - 6} textAnchor="middle" fontSize="11" fill="#17212b">
                {item.jenis} ({item.satuan})
              </text>
              <text
                x={12}
                y={HEIGHT / 2}
                textAnchor="middle"
                fontSize="11"
                fill="#17212b"
                transform={`rotate(-90 12 ${HEIGHT / 2})`}
              >
                Kedalaman (m)
              </text>
              {titik.length > 1 && (
                <polyline
                  points={polyline}
                  fill="none"
                  stroke="#1f5aa6"
                  strokeWidth="2"
                />
              )}
              {titik.map((bacaan, index) => (
                <circle
                  key={`${bacaan.kedalaman_m}-${index}`}
                  cx={xDari(bacaan.nilai)}
                  cy={yDari(bacaan.kedalaman_m)}
                  r="3.2"
                  fill="#1f5aa6"
                />
              ))}
            </svg>
            <details>
              <summary>Lihat tabel bacaan ({titik.length})</summary>
              <div className="dexter-table-wrap">
                <table className="dexter-table">
                  <thead>
                    <tr>
                      <th>Kedalaman (m)</th>
                      <th>{item.jenis} ({item.satuan})</th>
                    </tr>
                  </thead>
                  <tbody>
                    {titik.map((bacaan) => (
                      <tr key={`${bacaan.kedalaman_m}-${bacaan.nilai}`}>
                        <td>{bacaan.kedalaman_m}</td>
                        <td>{bacaan.nilai}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </details>
          </figure>
        );
      })}
    </div>
  );
}
