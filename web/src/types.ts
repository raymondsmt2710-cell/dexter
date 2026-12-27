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

/** Akun pengguna yang dikirim API (tanpa hash kata sandi). */
export interface UserOut {
  id: number;
  email: string;
  nama: string;
  peran: string;
}

export interface MeOut {
  user: UserOut | null;
}

/** Ringkasan proyek untuk daftar "Proyek saya". */
export interface ProjectSummaryOut {
  id: number;
  nama: string;
  fungsi: string;
  provinsi: string;
  kabupaten: string;
  luas_m2: number;
  jumlah_lantai: number;
}

export interface KolomIn {
  b_m: number;
  h_m: number;
  tinggi_m: number;
  jumlah?: number;
}

export interface BalokIn {
  b_m: number;
  h_m: number;
  panjang_m: number;
  jumlah?: number;
}

export interface PelatIn {
  luas_m2: number;
  tebal_m: number;
}

export interface PondasiIn {
  p_m: number;
  l_m: number;
  t_m: number;
  jumlah?: number;
}

export interface BesiIn {
  diameter_mm: number;
  panjang_m: number;
  jumlah?: number;
}

export interface BataIn {
  luas_dinding_m2: number;
  panjang_bata_mm?: number;
  tinggi_bata_mm?: number;
  tebal_mortar_mm?: number;
}

export interface MortarIn {
  volume_mortar_m3: number;
  rasio_semen?: number;
  rasio_pasir?: number;
  faktor_kembang?: number;
  berat_semen_kg_per_m3?: number;
  berat_sak_kg?: number;
}

export interface KalkulatorIn {
  kolom?: KolomIn;
  balok?: BalokIn;
  pelat?: PelatIn;
  pondasi?: PondasiIn;
  sloof?: BalokIn;
  besi?: BesiIn;
  bata?: BataIn;
  mortar?: MortarIn;
}

export interface PriceIn {
  material: string;
  satuan: string;
  wilayah: string;
  harga: number;
  sumber: string;
  tanggal: string;
}

export interface RabLineOut {
  material: string;
  volume: number;
  satuan: string;
  harga: number;
  subtotal: number;
  sumber: string;
  wilayah: string;
  tanggal: string;
  rumus: string;
  asumsi: string;
}

export interface RabOut {
  lines: RabLineOut[];
  total: number;
  disclaimer: string;
  perkiraan_awal: boolean;
  label: string;
}

/** Sumber resmi geologi/bahaya (tautan saja, izin belum terverifikasi). */
export interface SourceOut {
  id: string;
  nama: string;
  institusi: string;
  url: string;
  jenis: string[];
  kegunaan: string;
  izin_penggunaan: string;
  catatan: string;
}

export interface SondirIn {
  qc_kg_cm2: number;
  kedalaman_m: number;
}

export interface BoringIn {
  spt_n: number;
  kedalaman_m: number;
}

export type HazardKind = "geologi" | "gempa" | "banjir" | "longsor" | "likuefaksi";
export type StatusBahaya = "belum_dicek" | "rendah" | "sedang" | "tinggi";

/** Payload skrining geologi/tanah; field opsional diabaikan bila kosong. */
export interface GeotechScreeningIn {
  provinsi: string;
  kabupaten: string;
  latitude?: number;
  longitude?: number;
  jumlah_lantai?: number;
  sondir?: SondirIn;
  boring?: BoringIn;
  muka_air_tanah_m?: number;
  status_bahaya?: Partial<Record<HazardKind, StatusBahaya>>;
  catatan_bahaya?: Partial<Record<HazardKind, string>>;
}

export interface HazardCardOut {
  jenis: string;
  judul: string;
  status_pengguna: string;
  catatan_pengguna: string;
  sumber_resmi: SourceOut[];
  peringatan: string;
}

export interface FoundationScreeningOut {
  status: string;
  jenis_indikasi: string | null;
  dimensi_indikasi: string | null;
  alasan: string[];
  asumsi: string[];
  rujukan: string[];
  data_hilang: string[];
  keyakinan: string;
}

export interface GeotechScreeningOut {
  lokasi: string;
  koordinat: { latitude: number; longitude: number } | null;
  kartu_bahaya: HazardCardOut[];
  skrining_pondasi: FoundationScreeningOut;
  data_hilang: string[];
  disclaimer: string;
  perkiraan_awal: boolean;
  label: string;
}

export interface MaterialAttributeOut {
  kunci: string;
  label: string;
  nilai: string;
  keterangan: string;
  sumber: string;
  sumber_url: string | null;
}

export interface MaterialOut {
  slug: string;
  nama: string;
  kategori: string;
  deskripsi: string;
  atribut: MaterialAttributeOut[];
}

export interface ArchitectureStyleOut {
  slug: string;
  nama: string;
  kategori: string;
  ringkasan: string;
  sejarah: string;
  ciri_khas: string[];
  material_umum: string[];
  respons_iklim: string;
  elemen_dekoratif: string[];
  elemen_struktural: string[];
  lisensi_gambar: string;
  gambar_url: string;
  sumber_catatan: string;
}

/** Payload komposer rekomendasi 2-3 opsi. */
export interface RecommendationIn {
  luas_m2: number;
  jumlah_lantai: number;
  tinggi_lantai_m?: number;
  provinsi: string;
  kabupaten: string;
  fungsi?: string;
  sondir?: SondirIn;
  boring?: BoringIn;
  muka_air_tanah_m?: number;
  status_bahaya?: Partial<Record<HazardKind, StatusBahaya>>;
  preferensi_gaya?: string[];
  preferensi_material?: string[];
  prices?: PriceIn[];
}

export interface RecommendationOptionOut {
  kode: string;
  judul: string;
  struktur: string;
  material: string;
  gaya: string;
  gaya_nama: string;
  pondasi_indikasi: string;
  estimasi_biaya: number;
  faktor_biaya: number;
  kelebihan: string[];
  risiko: string[];
  alasan: string[];
  data_hilang: string[];
  tingkat_keyakinan: string;
  alasan_keyakinan: string;
}

export interface RecommendationOut {
  lokasi: string;
  opsi: RecommendationOptionOut[];
  skrining_pondasi: FoundationScreeningOut;
  rab_dasar: RabLineOut[];
  total_rab_dasar: number;
  data_hilang_umum: string[];
  disclaimer: string;
  perkiraan_awal: boolean;
  label: string;
}

export interface KetentuanLokalOut {
  status: string;
  catatan: string;
}

export interface StudiKasusOut {
  id: number;
  nama: string;
  alamat: string;
  latitude: number | null;
  longitude: number | null;
  sumber_koordinat: string | null;
  panjang_m: number;
  lebar_m: number;
  arah_hadap: string;
  kemiringan: string;
  riwayat_banjir: string;
  catatan: string;
  dibuat_pada: string;
  diperbarui_pada: string;
  ketentuan_lokal: KetentuanLokalOut;
}

export interface StudiKasusSummaryOut {
  id: number;
  nama: string;
  alamat: string;
  panjang_m: number;
  lebar_m: number;
  diperbarui_pada: string;
}

export interface StudiKasusIn {
  nama: string;
  alamat: string;
  latitude?: number | null;
  longitude?: number | null;
  sumber_koordinat?: string | null;
  panjang_m: number;
  lebar_m: number;
  arah_hadap: string;
  kemiringan: string;
  riwayat_banjir?: string;
  catatan?: string;
}

export interface StudiKasusPatchIn {
  nama?: string;
  alamat?: string;
  latitude?: number | null;
  longitude?: number | null;
  panjang_m?: number;
  lebar_m?: number;
  arah_hadap?: string;
  kemiringan?: string;
  riwayat_banjir?: string;
  catatan?: string;
}