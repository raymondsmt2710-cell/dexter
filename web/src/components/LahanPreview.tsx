import { ARAH_HADAP_OPTIONS } from "../studiKasusForm";

interface LahanPreviewProps {
  panjang: number;
  lebar: number;
  arahHadap: string;
  highlighted?: boolean;
}

const LABEL_ARAH: Record<string, string> = Object.fromEntries(
  ARAH_HADAP_OPTIONS.map((o) => [o.value, o.label]),
);

export default function LahanPreview({
  panjang,
  lebar,
  arahHadap,
  highlighted = false,
}: LahanPreviewProps) {
  if (!Number.isFinite(panjang) || !Number.isFinite(lebar) || panjang <= 0 || lebar <= 0) {
    return null;
  }
  const lebarKanvas = 320;
  const tinggiKanvas = 220;
  const skala = Math.min((lebarKanvas - 60) / panjang, (tinggiKanvas - 60) / lebar);
  const w = panjang * skala;
  const h = lebar * skala;
  const x = (lebarKanvas - w) / 2;
  const y = (tinggiKanvas - h) / 2;
  const labelArah = LABEL_ARAH[arahHadap] ?? arahHadap;

  return (
    <figure className={`lahan-preview${highlighted ? " is-highlighted" : ""}`}>
      <svg
        viewBox={`0 0 ${lebarKanvas} ${tinggiKanvas}`}
        role="img"
        aria-label={`Pratinjau lahan ${panjang} x ${lebar} meter, arah hadap ${labelArah}`}
      >
        <rect
          x={x}
          y={y}
          width={w}
          height={h}
          fill="rgba(31, 90, 166, 0.08)"
          stroke="#1f5aa6"
          strokeWidth="2"
        />
        <text
          x={lebarKanvas / 2}
          y={tinggiKanvas / 2 + 4}
          textAnchor="middle"
          fill="#17212b"
          fontSize="13"
          fontWeight="700"
        >
          {panjang} x {lebar} m
        </text>
        <text
          x={lebarKanvas / 2}
          y={y - 8}
          textAnchor="middle"
          fill="#46535f"
          fontSize="11"
          fontWeight="700"
        >
          {labelArah}
        </text>
      </svg>
      <figcaption className="dexter-fieldset-note">
        Pratinjau lahan skematis (bukan denah rumah). Panjang {panjang} m, lebar{" "}
        {lebar} m, arah hadap {labelArah.toLowerCase()}.
      </figcaption>
    </figure>
  );
}
