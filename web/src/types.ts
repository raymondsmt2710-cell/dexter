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
  kawasan_id?: number | null;
  kawasan_nama?: string | null;
  zona_id?: number | null;
  zona_nama?: string | null;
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
  kawasan_id?: number | null;
  kawasan_nama?: string | null;
  zona_id?: number | null;
  zona_nama?: string | null;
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
  harga_dasar?: number | null;
  faktor_eskalasi?: number;
  durasi_eskalasi_hari?: number;
}

export interface RentangBarisOut {
  material: string;
  subtotal_min: number;
  subtotal: number;
  subtotal_maks: number;
}

export interface RentangRabOut {
  total_min: number;
  total: number;
  total_maks: number;
  variasi_persen: number;
  baris: RentangBarisOut[];
  asumsi: string;
}

export interface EskalasiRabOut {
  tanggal_rencana: string | null;
  eskalasi_tahunan_persen: number;
  diterapkan: boolean;
  faktor_min: number;
  faktor_maks: number;
  durasi_hari_maks: number;
  asumsi: string;
}

export interface RabOut {
  lines: RabLineOut[];
  total: number;
  disclaimer: string;
  perkiraan_awal: boolean;
  label: string;
  rentang?: RentangRabOut | null;
  eskalasi?: EskalasiRabOut | null;
  peringatan?: string[];
}

/** Permintaan RAB dengan asumsi rentang dan eskalasi opsional. */
export interface RabRequest {
  luas_m2: number;
  jumlah_lantai: number;
  prices?: PriceIn[];
  variasi_persen?: number;
  tanggal_rencana?: string | null;
  eskalasi_tahunan_persen?: number;
}

export interface SkenarioRabIn {
  nama: string;
  variasi_persen?: number | null;
  tanggal_rencana?: string | null;
  eskalasi_tahunan_persen?: number | null;
}

export interface RabSkenarioIn extends RabRequest {
  skenario: SkenarioRabIn[];
}

export interface SkenarioRabHasilOut {
  nama: string;
  total: number;
  rentang: RentangRabOut;
  eskalasi: EskalasiRabOut;
  peringatan: string[];
  jumlah_baris: number;
}

export interface RabSkenarioOut {
  skenario: SkenarioRabHasilOut[];
  dasar: SkenarioRabHasilOut;
  catatan: string;
  disclaimer: string;
  perkiraan_awal: boolean;
  label: string;
}

export interface RabSensitivitasIn extends RabRequest {
  variasi_persen_list?: number[];
  eskalasi_tahunan_persen_list?: number[];
}

export interface SelSensitivitasOut {
  total: number;
  total_min: number;
  total_maks: number;
}

export interface RabSensitivitasOut {
  tanggal_rencana: string | null;
  variasi_persen: number[];
  eskalasi_tahunan_persen: number[];
  sel: SelSensitivitasOut[][];
  eskalasi_berlaku: boolean;
  asumsi: string;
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

/* -------------------------------------------------------------------------
   Ruang kerja proyek, revisi, berbagi, ekspor/impor
   ------------------------------------------------------------------------- */

export type StatusKeputusan = "diterapkan" | "ditolak" | "catatan";

export interface KeputusanIn {
  id: string;
  judul: string;
  keputusan: string;
  alasan: string;
  status: StatusKeputusan;
}

export interface TahapIn {
  kode: string;
  label: string;
  selesai: boolean;
  catatan: string;
}

export interface RuangKerjaData {
  decisions: KeputusanIn[];
  timeline: TahapIn[];
  parameters: Record<string, unknown>;
}

export interface RuangKerjaIn extends RuangKerjaData {
  catatan: string;
}

export interface RuangKerjaOut {
  project_id: number;
  decisions: KeputusanIn[];
  timeline: TahapIn[];
  parameters: Record<string, unknown>;
  updated_at: string | null;
  nomor_revisi: number;
  tersimpan: boolean;
  label: string;
}

export interface RevisiRuangKerjaOut {
  nomor: number;
  catatan: string;
  dibuat_pada: string;
  decisions: KeputusanIn[];
  timeline: TahapIn[];
  parameters: Record<string, unknown>;
}

export interface TautanBagikanOut {
  id: number;
  token: string;
  tautan: string;
  aktif: boolean;
  dibuat_pada: string;
  dicabut_pada: string | null;
}

export interface ProyekPublikOut {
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
}

export interface BagikanPublikOut {
  proyek: ProyekPublikOut;
  ruang_kerja: RuangKerjaOut;
  ringkasan_markdown: string;
  diskusi_markdown: string;
  dibuat_pada: string;
  label: string;
  disclaimer: string;
}

export interface ProyekEksporOut {
  format: "dexter-proyek";
  versi: 1;
  diekspor_pada: string;
  proyek: ProjectIn;
  ruang_kerja: RuangKerjaData;
}

export interface ProyekImporIn {
  format: "dexter-proyek";
  versi: 1;
  diekspor_pada?: string | null;
  proyek: ProjectIn;
  ruang_kerja?: RuangKerjaData | null;
}

export interface RingkasanOut {
  project_id: number;
  nama: string;
  decisions: KeputusanIn[];
  timeline: TahapIn[];
  parameters: Record<string, unknown>;
  jumlah_revisi: number;
  updated_at: string | null;
  peringatan: string[];
  data_hilang: string[];
  label: string;
  disclaimer: string;
}

/* -------------------------------------------------------------------------
   Impor harga satuan daerah
   ------------------------------------------------------------------------- */

export interface ImporHargaIn {
  format: "csv" | "xlsx";
  teks?: string | null;
  xlsx_base64?: string | null;
  nama_berkas?: string;
}

export interface BarisHargaOut {
  material: string;
  satuan: string;
  wilayah: string;
  harga: number;
  sumber: string;
  tanggal: string;
}

export interface BarisHargaDitolakOut {
  baris: number;
  alasan: string;
}

export interface ImporHargaOut {
  harga: BarisHargaOut[];
  ditolak: BarisHargaDitolakOut[];
  jumlah_baris: number;
  jumlah_valid: number;
  semua_valid: boolean;
  tersimpan: boolean;
  batch_id: number | null;
  catatan: string;
  peringatan: string[];
}

export interface BatchHargaOut {
  id: number;
  nama_berkas: string;
  format: string;
  jumlah_baris: number;
  jumlah_ditolak: number;
  dibuat_pada: string;
}

export interface BatchHargaDetailOut extends BatchHargaOut {
  harga: BarisHargaOut[];
}

/* -------------------------------------------------------------------------
   Cek awal SNI dan impor data tanah
   ------------------------------------------------------------------------- */

export interface PrecheckIn {
  n_bays_x: number;
  n_bays_z: number;
  n_stories: number;
  bay_width_x: number;
  bay_width_z: number;
  story_height: number;
  gravity_per_floor_node: number;
  lateral_top: number;
  lateral_direction: LateralDirection;
  support_type: SupportType;
}

export type StatusPrecheck = "lulus" | "perlu_diperiksa" | "belum_cukup_data";

export interface PrecheckItemOut {
  kode: string;
  judul: string;
  status: StatusPrecheck;
  pesan: string;
  rujukan: string;
  status_rujukan: string;
}

export interface PrecheckOut {
  items: PrecheckItemOut[];
  ringkasan: string;
  catatan: string;
  perkiraan_awal: boolean;
  label: string;
}

export interface ImporTanahIn {
  format: "csv" | "xlsx";
  teks?: string | null;
  xlsx_base64?: string | null;
  nama_berkas?: string;
}

export interface BacaanTanahOut {
  kedalaman_m: number;
  nilai: number;
}

export interface SeriTanahOut {
  titik: string;
  jenis: string;
  satuan: string;
  bacaan: BacaanTanahOut[];
}

export interface BarisTanahDitolakOut {
  baris: number;
  alasan: string;
}

export interface ImporTanahOut {
  seri: SeriTanahOut[];
  ditolak: BarisTanahDitolakOut[];
  jumlah_bacaan: number;
  semua_valid: boolean;
  catatan: string;
  perkiraan_awal: boolean;
  label: string;
}

/* -------------------------------------------------------------------------
   Asisten aturan dan antrean pekerjaan
   ------------------------------------------------------------------------- */

export interface TanyaIn {
  pertanyaan: string;
}

export interface SitasiOut {
  id: string;
  jenis: string;
  judul: string;
  catatan: string;
}

export interface TanyaOut {
  topik: string;
  jawaban: string;
  sitasi: SitasiOut[];
  batasan: string;
  perkiraan_awal: boolean;
  label: string;
}

export interface GuardrailIn {
  teks: string;
  konteks?: Record<string, unknown> | null;
}

export interface TemuanGuardrailOut {
  kode: string;
  pesan: string;
}

export interface GuardrailOut {
  aman: boolean;
  temuan: TemuanGuardrailOut[];
  catatan: string;
}

export type StatusPekerjaan = "queued" | "running" | "done" | "error";

export interface JobOut {
  id: string;
  status: StatusPekerjaan;
  fase: string;
  hasil: AnalysisOut | null;
  error: string | null;
  dibuat_pada: string;
  selesai_pada: string | null;
  catatan: string;
}
/* -------------------------------------------------------------------------
   Kawasan multi-unit, zona, koneksi antarzona, peta skematis
   ------------------------------------------------------------------------- */

export type JenisKawasan = "sekolah" | "perumahan" | "campuran" | "lainnya";

export type JenisZona =
  | "pendidikan"
  | "permukiman"
  | "komersial"
  | "pelayanan"
  | "rekreasi"
  | "infrastruktur";

export type JenisKoneksi =
  | "jalan_utama"
  | "jalan_lingkungan"
  | "pedestrian"
  | "jalur_hijau";

export interface KawasanIn {
  nama: string;
  jenis: JenisKawasan;
  alamat: string;
  provinsi: string;
  kabupaten: string;
  luas_tanah_m2: number | null;
  catatan: string;
}

export interface ZonaIn {
  nama: string;
  jenis: JenisZona;
  luas_m2: number | null;
  posisi_x: number | null;
  posisi_y: number | null;
  catatan: string;
}

export interface KoneksiIn {
  zona_a: number;
  zona_b: number;
  jenis: JenisKoneksi;
  catatan: string;
}

export interface ZonaOut {
  id: number;
  kawasan_id: number;
  nama: string;
  jenis: string;
  luas_m2: number | null;
  posisi_x: number | null;
  posisi_y: number | null;
  catatan: string;
  jumlah_unit: number;
  luas_lantai_m2: number;
  perkiraan_rab: number;
}

export interface KoneksiOut {
  id: number;
  zona_a: number;
  zona_b: number;
  jenis: string;
  catatan: string;
}

export interface UnitRingkasOut {
  id: number;
  nama: string;
  fungsi: string;
  provinsi: string;
  kabupaten: string;
  luas_m2: number;
  jumlah_lantai: number;
  luas_lantai_m2: number;
  perkiraan_rab: number;
  zona_id: number | null;
  zona_nama: string | null;
}

export interface KawasanSummaryOut {
  id: number;
  nama: string;
  jenis: string;
  alamat: string;
  provinsi: string;
  kabupaten: string;
  luas_tanah_m2: number | null;
  catatan: string;
  dibuat_pada: string;
  diperbarui_pada: string;
  jumlah_unit: number;
  jumlah_zona: number;
  luas_lantai_total_m2: number;
  perkiraan_rab_total: number;
  zona: ZonaOut[];
  label: string;
  disclaimer: string;
  peringatan: string[];
  data_hilang: string[];
}

export interface KawasanOut extends KawasanSummaryOut {
  koneksi: KoneksiOut[];
  unit: UnitRingkasOut[];
}

export interface ZonaEkspor {
  id: number;
  nama: string;
  jenis: string;
  luas_m2: number | null;
  posisi_x: number | null;
  posisi_y: number | null;
  catatan: string;
}

export interface UnitEkspor {
  proyek: ProjectIn;
  ruang_kerja: RuangKerjaData | null;
  zona: number | null;
}

export interface KawasanEksporOut {
  format: "dexter-kawasan";
  versi: number;
  diekspor_pada: string;
  kawasan: KawasanIn;
  zona: ZonaEkspor[];
  koneksi: KoneksiIn[];
  unit: UnitEkspor[];
}

export interface KawasanImporIn {
  format?: string;
  versi?: number;
  diekspor_pada?: string | null;
  kawasan: KawasanIn;
  zona?: ZonaEkspor[];
  koneksi?: KoneksiIn[];
  unit?: UnitEkspor[];
}
