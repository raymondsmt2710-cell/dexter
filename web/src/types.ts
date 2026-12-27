/** Tipe JSON yang dipertukarkan dengan backend FastAPI. */

export type SupportType = "fixed" | "pinned";
export type LateralDirection = "X" | "Z";

export interface MaterialIn {
  name: string;
  elastic_modulus: number;
  poisson_ratio: number;
  density: number;
}

export interface SectionIn {
  width: number;
  depth: number;
}

export interface FrameConfigIn {
  n_bays_x: number;
  n_bays_z: number;
  n_stories: number;
  bay_width_x: number;
  bay_width_z: number;
  story_height: number;
  support_type: SupportType;
}

export interface LoadsIn {
  gravity_per_floor_node: number;
  lateral_top: number;
  lateral_direction: LateralDirection;
}

export interface AnalyzeRequest {
  config: FrameConfigIn;
  material: MaterialIn;
  section: SectionIn;
  loads: LoadsIn;
}

export interface NodeOut {
  tag: number;
  x: number;
  y: number;
  z: number;
}

export interface ElementOut {
  tag: number;
  node_i: number;
  node_j: number;
  element_type: string;
}

export interface ModelOut {
  nodes: NodeOut[];
  elements: ElementOut[];
}

export interface DisplacementOut {
  tag: number;
  ux: number;
  uy: number;
  uz: number;
  rx: number;
  ry: number;
  rz: number;
}

export interface ReactionOut {
  tag: number;
  fx: number;
  fy: number;
  fz: number;
  mx: number;
  my: number;
  mz: number;
}

export interface SummaryOut {
  max_displacement: number;
  max_displacement_node: number;
  top_node_tag: number;
  top_ux: number;
  top_uy: number;
  top_uz: number;
  total_fx: number;
  total_fy: number;
  total_fz: number;
  total_mx: number;
  total_my: number;
  total_mz: number;
  node_count: number;
  element_count: number;
  story_count: number;
  height: number;
}

export interface AnalysisOut {
  model: ModelOut;
  displacements: DisplacementOut[];
  reactions: ReactionOut[];
  summary: SummaryOut;
  notes: string[];
  elapsed_ms: number;
  solver: string;
  disclaimer: string;
}

export interface HealthOut {
  status: string;
  solver_available: boolean;
  version: string;
}

export interface StandardOut {
  kode: string;
  judul: string;
  edisi: string;
  status_verifikasi: string;
  sumber_url: string | null;
  catatan: string;
}

export interface FormulaOut {
  name: string;
  ekspresi: string;
  satuan: string;
  keterangan: string;
}

export interface GuideSummaryOut {
  slug: string;
  judul: string;
  ringkasan: string;
}

export interface GuideOut {
  slug: string;
  judul: string;
  ringkasan: string;
  gambar_url: string;
  fungsi: string[];
  rumus: FormulaOut[];
  asumsi: string[];
  kesalahan_umum: string[];
  satuan: string[];
}

export interface KomponenOut {
  kode: string;
  judul: string;
  alasan: string;
  prioritas: "tinggi" | "sedang";
}

export interface ProjectOut {
  id: number;
  nama: string;
  fungsi: string;
  provinsi: string;
  kabupaten: string;
  luas_m2: number;
  jumlah_lantai: number;
  tinggi_lantai_m: number;
  sistem_struktur: string;
  catatan: string;
  komponen_perhatian: KomponenOut[];
}

export interface ProjectIn {
  nama: string;
  fungsi: string;
  provinsi: string;
  kabupaten: string;
  luas_m2: number;
  jumlah_lantai: number;
  tinggi_lantai_m: number;
  sistem_struktur: string;
  catatan: string;
}

export interface EstimateLineOut {
  komponen: string;
  material: string;
  volume: number;
  satuan: string;
  rumus: string;
  asumsi: string;
}

export interface EstimateOut {
  lines: EstimateLineOut[];
  disclaimer: string;
  perkiraan_awal: boolean;
  label: string;
}
