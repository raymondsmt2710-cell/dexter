/** Helper form dan label kawasan multi-unit (lapis pertama; API memvalidasi ulang). */

import type { JenisKawasan, JenisKoneksi, JenisZona, KawasanIn, ZonaIn } from "./types";

export interface HasilValidasi {
  valid: boolean;
  errors: Record<string, string>;
}

export interface PilihanJenis<T extends string> {
  nilai: T;
  label: string;
}

export const JENIS_KAWASAN: ReadonlyArray<PilihanJenis<JenisKawasan>> = [
  { nilai: "sekolah", label: "Sekolah / pendidikan" },
  { nilai: "perumahan", label: "Perumahan" },
  { nilai: "campuran", label: "Campuran" },
  { nilai: "lainnya", label: "Lainnya" },
];

export const JENIS_ZONA: ReadonlyArray<PilihanJenis<JenisZona>> = [
  { nilai: "pendidikan", label: "Pendidikan" },
  { nilai: "permukiman", label: "Permukiman" },
  { nilai: "komersial", label: "Komersial" },
  { nilai: "pelayanan", label: "Pelayanan" },
  { nilai: "rekreasi", label: "Rekreasi" },
  { nilai: "infrastruktur", label: "Infrastruktur" },
];

export const JENIS_KONEKSI: ReadonlyArray<PilihanJenis<JenisKoneksi>> = [
  { nilai: "jalan_utama", label: "Jalan utama" },
  { nilai: "jalan_lingkungan", label: "Jalan lingkungan" },
  { nilai: "pedestrian", label: "Pedestrian" },
  { nilai: "jalur_hijau", label: "Jalur hijau" },
];

function labelDari<T extends string>(
  daftar: ReadonlyArray<PilihanJenis<T>>,
  nilai: string,
): string {
  return daftar.find((item) => item.nilai === nilai)?.label ?? nilai;
}

export function labelJenisKawasan(nilai: string): string {
  return labelDari(JENIS_KAWASAN, nilai);
}

export function labelJenisZona(nilai: string): string {
  return labelDari(JENIS_ZONA, nilai);
}

export function labelJenisKoneksi(nilai: string): string {
  return labelDari(JENIS_KONEKSI, nilai);
}

function luasOpsionalValid(nilai: number | null): boolean {
  return nilai === null || (Number.isFinite(nilai) && nilai > 0);
}

function posisiOpsionalValid(nilai: number | null): boolean {
  return nilai === null || (Number.isFinite(nilai) && nilai >= 0 && nilai <= 100);
}

/**
 * Validasi form kawasan. Aturan mencerminkan `validate_kawasan` di backend
 * agar pengguna mendapat umpan balik cepat sebelum request dikirim.
 */
export function validateKawasanForm(data: KawasanIn): HasilValidasi {
  const errors: Record<string, string> = {};

  if (!data.nama || !data.nama.trim()) {
    errors.nama = "Nama kawasan wajib diisi.";
  }
  if (!JENIS_KAWASAN.some((item) => item.nilai === data.jenis)) {
    errors.jenis = "Jenis kawasan tidak dikenal.";
  }
  if (!data.provinsi || !data.provinsi.trim()) {
    errors.provinsi = "Provinsi wajib diisi.";
  }
  if (!data.kabupaten || !data.kabupaten.trim()) {
    errors.kabupaten = "Kabupaten/kota wajib diisi.";
  }
  if (!luasOpsionalValid(data.luas_tanah_m2)) {
    errors.luas_tanah_m2 = "Luas tanah harus lebih dari 0 m² atau dikosongkan.";
  }

  return { valid: Object.keys(errors).length === 0, errors };
}

/**
 * Validasi form zona. Aturan mencerminkan `validate_zona` di backend:
 * posisi skematis 0-100 dan luas opsional harus lebih dari 0.
 */
export function validateZonaForm(data: ZonaIn): HasilValidasi {
  const errors: Record<string, string> = {};

  if (!data.nama || !data.nama.trim()) {
    errors.nama = "Nama zona wajib diisi.";
  }
  if (!JENIS_ZONA.some((item) => item.nilai === data.jenis)) {
    errors.jenis = "Jenis zona tidak dikenal.";
  }
  if (!luasOpsionalValid(data.luas_m2)) {
    errors.luas_m2 = "Luas zona harus lebih dari 0 m² atau dikosongkan.";
  }
  if (!posisiOpsionalValid(data.posisi_x)) {
    errors.posisi_x = "Posisi X harus di antara 0 dan 100 atau dikosongkan.";
  }
  if (!posisiOpsionalValid(data.posisi_y)) {
    errors.posisi_y = "Posisi Y harus di antara 0 dan 100 atau dikosongkan.";
  }

  return { valid: Object.keys(errors).length === 0, errors };
}
