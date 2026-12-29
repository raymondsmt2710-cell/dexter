import type { MouseEvent } from "react";

import { koordinatDariKlik, titikDariKoordinat } from "../map";

export interface TitikPeta {
  nama: string;
  lat: number;
  lon: number;
}

const PETA_LEBAR = 640;
const PETA_TINGGI = 360;

export const PRESET_DEFAULT: TitikPeta[] = [
  { nama: "Aceh", lat: 5.55, lon: 95.32 },
  { nama: "Padang", lat: -0.95, lon: 100.35 },
  { nama: "Jakarta", lat: -6.2, lon: 106.82 },
  { nama: "Semarang", lat: -6.97, lon: 110.42 },
  { nama: "Makassar", lat: -5.15, lon: 119.43 },
  { nama: "Jayapura", lat: -2.53, lon: 140.72 },
];

const CAPTION_DEFAULT =
  "Peta skematis untuk penyaringan awal, bukan batas wilayah resmi dan bukan " +
  "peta bahaya. Klik peta dengan penunjuk, atau gunakan tombol titik contoh " +
  "dan isi koordinat manual dengan papan ketik. Status bahaya diisi pengguna " +
  "dari sumber resmi.";

const ARIA_DEFAULT =
  "Peta skematis Indonesia. Klik pada peta untuk memilih perkiraan koordinat, " +
  "atau isi latitude dan longitude secara manual.";

interface PetaIndonesiaProps {
  penanda: { lat: number; lon: number } | null;
  onPilih: (lat: number, lon: number) => void;
  caption?: string;
  presets?: TitikPeta[];
  ariaLabel?: string;
  className?: string;
  highlighted?: boolean;
}

export default function PetaIndonesia({
  penanda,
  onPilih,
  caption = CAPTION_DEFAULT,
  presets = PRESET_DEFAULT,
  ariaLabel = ARIA_DEFAULT,
  className,
  highlighted = false,
}: PetaIndonesiaProps) {
  const titik = penanda ? titikDariKoordinat(penanda.lat, penanda.lon) : null;
  const kelasFigure = ["peta-figure", className, highlighted ? "is-highlighted" : ""]
    .filter(Boolean)
    .join(" ");

  const handleKlik = (event: MouseEvent<SVGSVGElement>) => {
    const kotak = event.currentTarget.getBoundingClientRect();
    if (kotak.width <= 0 || kotak.height <= 0) {
      return;
    }
    const fx = (event.clientX - kotak.left) / kotak.width;
    const fy = (event.clientY - kotak.top) / kotak.height;
    const koordinat = koordinatDariKlik(fx, fy);
    onPilih(koordinat.lat, koordinat.lon);
  };

  return (
    <figure className={kelasFigure}>
      <svg
        className="peta-map"
        viewBox={`0 0 ${PETA_LEBAR} ${PETA_TINGGI}`}
        role="img"
        aria-label={ariaLabel}
        onClick={handleKlik}
      >
        <rect x="0" y="0" width={PETA_LEBAR} height={PETA_TINGGI} rx="8" fill="#eef3f8" />
        <g stroke="#b9c6d6" strokeWidth="1" strokeDasharray="4 6">
          <line x1="93" y1="0" x2="93" y2={PETA_TINGGI} />
          <line x1="318" y1="0" x2="318" y2={PETA_TINGGI} />
          <line x1="543" y1="0" x2="543" y2={PETA_TINGGI} />
          <line x1="0" y1="130" x2={PETA_LEBAR} y2="130" />
          <line x1="0" y1="230" x2={PETA_LEBAR} y2="230" />
        </g>
        <g fill="#dbe6f1" stroke="#1f5aa6" strokeWidth="1.5" strokeLinejoin="round">
          <polygon points="18,40 62,26 108,72 160,150 168,214 146,246 106,196 70,136 34,88" />
          <polygon points="150,246 200,240 248,254 284,268 276,286 222,286 170,274 148,262" />
          <polygon points="210,72 258,44 312,52 336,92 332,150 300,196 252,206 218,176 200,124" />
          <polygon points="352,108 382,92 394,120 376,150 388,176 368,206 348,232 336,204 358,172 342,150" />
          <polygon points="398,238 420,228 440,246 460,238 468,260 440,268 412,260" />
          <polygon points="286,296 314,290 336,302 316,314 290,310" />
          <polygon points="350,298 382,292 406,306 380,320 352,314" />
          <polygon points="420,300 450,294 474,310 444,322 422,316" />
          <polygon points="438,118 460,104 482,124 470,156 448,162" />
          <ellipse cx="478" cy="196" rx="16" ry="24" />
          <polygon points="510,150 558,132 606,146 632,184 624,238 592,282 546,304 512,280 500,232 520,192" />
        </g>
        <g fill="#17457f" fontFamily="IBM Plex Sans, sans-serif" fontSize="12" fontWeight="700" opacity="0.85">
          <text x="34" y="140">Sumatra</text>
          <text x="158" y="322">Jawa</text>
          <text x="222" y="118">Kalimantan</text>
          <text x="334" y="96">Sulawesi</text>
          <text x="296" y="340">Nusa Tenggara</text>
          <text x="530" y="118">Papua</text>
        </g>
        {titik && (
          <g>
            <circle
              cx={titik.fx * PETA_LEBAR}
              cy={titik.fy * PETA_TINGGI}
              r="14"
              fill="rgba(242, 183, 5, 0.35)"
            />
            <circle
              cx={titik.fx * PETA_LEBAR}
              cy={titik.fy * PETA_TINGGI}
              r="6"
              fill="#c23b32"
              stroke="#f7f8f6"
              strokeWidth="2"
            />
          </g>
        )}
      </svg>
      <figcaption className="dexter-fieldset-note">{caption}</figcaption>
      <div className="peta-presets" aria-label="Titik koordinat contoh">
        {presets.map((titikContoh) => (
          <button
            key={titikContoh.nama}
            type="button"
            className="peta-preset-button"
            onClick={() => onPilih(titikContoh.lat, titikContoh.lon)}
          >
            {titikContoh.nama}
          </button>
        ))}
      </div>
    </figure>
  );
}
