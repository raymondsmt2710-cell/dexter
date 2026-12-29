/** Penyusun data ruang kerja dari respons API yang ada. Murni, tanpa data karangan. */
import { formatAngka, formatRupiah } from "./format";
import type {
  AnalysisOut,
  RabOut,
  RecommendationOptionOut,
  RecommendationOut,
  StudiKasusOut,
} from "./types";

export interface RingkasanOpsi {
  kode: string;
  judul: string;
  biaya: number;
  struktur: string;
  material: string;
  gaya: string;
}

export interface Suggestion {
  id: string;
  judul: string;
  sebelum: RingkasanOpsi;
  sesudah: RingkasanOpsi;
  selisihBiaya: number;
  arah: "naik" | "turun" | "sama";
  alasan: string[];
  sumber: string[];
  keyakinan: string;
  alasanKeyakinan: string;
  dataHilang: string[];
  risiko: string[];
  kelebihan: string[];
}

export type InsightTone = "info" | "ok" | "warn" | "danger";

export interface Insight {
  id: string;
  judul: string;
  isi: string;
  sumber: string;
  tone: InsightTone;
  highlightNode?: number | null;
}

export type TimelineStatus = "selesai" | "aktif" | "menunggu" | "belum_tersedia";

export interface TimelineStep {
  kode: string;
  label: string;
  status: TimelineStatus;
  keterangan: string;
}

export interface TimelineOptions {
  selesai?: string[];
  belumTersedia?: string[];
}

export const TAHAP_PROYEK: { kode: string; label: string }[] = [
  { kode: "A", label: "Lokasi & Lahan" },
  { kode: "B", label: "Denah" },
  { kode: "C", label: "Analisis" },
  { kode: "R", label: "Rekomendasi" },
  { kode: "D", label: "RAB" },
  { kode: "E", label: "3D" },
];

function ringkasOpsi(opsi: RecommendationOptionOut): RingkasanOpsi {
  return {
    kode: opsi.kode,
    judul: opsi.judul,
    biaya: opsi.estimasi_biaya,
    struktur: opsi.struktur,
    material: opsi.material,
    gaya: opsi.gaya_nama || opsi.gaya,
  };
}

/** Opsi pertama menjadi "sebelum"; setiap opsi lain menjadi kartu usulan "sesudah". */
export function buildRecommendationSuggestions(result: RecommendationOut): Suggestion[] {
  const [dasar, ...lain] = result.opsi;
  if (!dasar) {
    return [];
  }
  return lain.map((opsi) => {
    const selisihBiaya = opsi.estimasi_biaya - dasar.estimasi_biaya;
    return {
      id: `${dasar.kode}-${opsi.kode}`,
      judul: `Ganti ke ${opsi.judul}`,
      sebelum: ringkasOpsi(dasar),
      sesudah: ringkasOpsi(opsi),
      selisihBiaya,
      arah: selisihBiaya > 0 ? "naik" : selisihBiaya < 0 ? "turun" : "sama",
      alasan: [...opsi.alasan],
      sumber: [
        `Opsi ${opsi.kode}: ${opsi.struktur}`,
        `Material: ${opsi.material}`,
        `Gaya: ${opsi.gaya_nama || opsi.gaya}`,
        `Estimasi biaya opsi ${opsi.kode} dibanding opsi ${dasar.kode}`,
      ],
      keyakinan: opsi.tingkat_keyakinan,
      alasanKeyakinan: opsi.alasan_keyakinan,
      dataHilang: [...opsi.data_hilang],
      risiko: [...opsi.risiko],
      kelebihan: [...opsi.kelebihan],
    };
  });
}

/** Temuan nyata dari ringkasan analisis rangka 3D. */
export function buildAnalysisInsights(result: AnalysisOut): Insight[] {
  const s = result.summary;
  return [
    {
      id: "analisis-perpindahan",
      judul: "Perpindahan maksimum",
      isi: `${formatAngka(s.max_displacement * 1000, 3)} mm pada node ${s.max_displacement_node} (${formatAngka(s.max_displacement, 4)} m).`,
      sumber: `AnalysisOut.summary · solver ${result.solver}`,
      tone: "info",
      highlightNode: s.max_displacement_node,
    },
    {
      id: "analisis-reaksi",
      judul: "Reaksi dasar",
      isi: `ΣFX ${formatAngka(s.total_fx / 1000, 2)} kN · ΣFY ${formatAngka(s.total_fy / 1000, 2)} kN · ΣFZ ${formatAngka(s.total_fz / 1000, 2)} kN.`,
      sumber: "AnalysisOut.summary.total_fx / total_fy / total_fz",
      tone: "info",
    },
    {
      id: "analisis-model",
      judul: "Model & waktu",
      isi: `${s.node_count} node, ${s.element_count} elemen, ${s.story_count} lantai; tinggi ${formatAngka(s.height, 2)} m. Selesai ${formatAngka(result.elapsed_ms, 1)} ms.`,
      sumber: `AnalysisOut.summary · ${result.solver}`,
      tone: "ok",
    },
  ];
}

/** Temuan nyata dari hasil RAB: total, baris terbesar, dan peringatan harga contoh. */
export function buildRabInsights(result: RabOut): Insight[] {
  if (result.lines.length === 0) {
    return [];
  }
  const insights: Insight[] = [
    {
      id: "rab-total",
      judul: "Total RAB",
      isi: `${formatRupiah(result.total)} dari ${result.lines.length} baris material.`,
      sumber:
        result.perkiraan_awal && !/perkiraan awal/i.test(result.label)
          ? `${result.label} · perkiraan awal`
          : result.label,
      tone: "info",
    },
  ];

  const top = [...result.lines].sort((a, b) => b.subtotal - a.subtotal)[0];
  const persen = result.total > 0 ? (top.subtotal / result.total) * 100 : 0;
  insights.push({
    id: "rab-terbesar",
    judul: `${top.material} mendominasi`,
    isi: `${formatRupiah(top.subtotal)} (${formatAngka(persen, 1)}% dari total), volume ${formatAngka(top.volume, 3)} ${top.satuan}.`,
    sumber: `Harga ${top.wilayah} · ${top.sumber} · ${top.tanggal}`,
    tone: "info",
  });

  const contoh = result.lines.filter((line) => line.wilayah === "Contoh");
  if (contoh.length > 0) {
    insights.push({
      id: "rab-harga-contoh",
      judul: "Harga contoh belum diganti",
      isi: `${contoh.length} dari ${result.lines.length} baris memakai wilayah "Contoh". Ganti dengan harga survei sebelum dipakai.`,
      sumber: 'RabOut.lines · wilayah "Contoh"',
      tone: "warn",
    });
  }
  return insights;
}

/** Temuan nyata dari studi kasus rumah: lahan, koordinat, ketentuan lokal, tahap lanjutan. */
export function buildStudiKasusInsights(item: StudiKasusOut): Insight[] {
  const luas = item.panjang_m * item.lebar_m;
  const insights: Insight[] = [
    {
      id: "studi-lahan",
      judul: "Dimensi lahan",
      isi: `${formatAngka(item.panjang_m, 2)} m × ${formatAngka(item.lebar_m, 2)} m = ${formatAngka(luas, 2)} m².`,
      sumber: "StudiKasusOut.panjang_m, lebar_m",
      tone: "info",
    },
    {
      id: "studi-koordinat",
      judul: "Koordinat lokasi",
      isi:
        item.latitude !== null && item.longitude !== null
          ? `${formatAngka(item.latitude, 6)}, ${formatAngka(item.longitude, 6)}${item.sumber_koordinat ? ` · sumber: ${item.sumber_koordinat}` : ""}.`
          : "Koordinat belum diisi. Peta dan pemeriksaan lokasi belum dapat diverifikasi.",
      sumber: "StudiKasusOut.latitude, longitude, sumber_koordinat",
      tone: item.latitude !== null && item.longitude !== null ? "info" : "warn",
    },
  ];

  if (item.ketentuan_lokal.catatan.trim()) {
    insights.push({
      id: "studi-ketentuan",
      judul: "Ketentuan lokal",
      isi: item.ketentuan_lokal.catatan,
      sumber: `Ketentuan lokal · status ${item.ketentuan_lokal.status}`,
      tone: "info",
    });
  }

  insights.push({
    id: "studi-kondisi",
    judul: "Kondisi lahan tercatat",
    isi: `Kemiringan: ${item.kemiringan || "belum diisi"}. Riwayat banjir: ${item.riwayat_banjir || "belum diisi"}. Arah hadap: ${item.arah_hadap || "belum diisi"}.`,
    sumber: "StudiKasusOut.kemiringan, riwayat_banjir, arah_hadap",
    tone: "info",
  });

  insights.push({
    id: "studi-tahap-lanjutan",
    judul: "Tahap lanjutan belum tersambung",
    isi: "Denah, analisis struktur, RAB, dan 3D belum tersambung dari studi kasus ini. Isi data proyek, tanah, dan rekomendasi pada halaman masing-masing.",
    sumber: "Tahap B–E belum tersedia",
    tone: "warn",
  });

  return insights;
}

/** Daftar tahap proyek sebagai checklist nyata, bukan jadwal tanggal. */
export function buildTimeline(
  activeStep: string,
  opts: TimelineOptions = {},
): TimelineStep[] {
  const selesai = new Set(opts.selesai ?? []);
  const belum = new Set(opts.belumTersedia ?? []);
  return TAHAP_PROYEK.map(({ kode, label }) => {
    if (selesai.has(kode)) {
      return { kode, label, status: "selesai", keterangan: "selesai" };
    }
    if (kode === activeStep) {
      return { kode, label, status: "aktif", keterangan: "sedang dikerjakan" };
    }
    if (belum.has(kode)) {
      return { kode, label, status: "belum_tersedia", keterangan: "belum tersedia" };
    }
    return { kode, label, status: "menunggu", keterangan: "menunggu" };
  });
}
