/** Validasi form data proyek (lapis pertama; API tetap memvalidasi ulang). */

import type { ProjectIn } from "./types";

export interface ProjectFormResult {
  valid: boolean;
  errors: Record<string, string>;
}

const FUNGSI_VALID = ["rumah_tinggal", "komersial", "industri", "publik"];

/**
 * Validasi form proyek. Aturan mencerminkan `validate_project` di backend
 * (src/structcollapse/assessment/project.py) agar pengguna mendapat umpan
 * balik cepat sebelum request dikirim.
 */
export function validateProjectForm(data: ProjectIn): ProjectFormResult {
  const errors: Record<string, string> = {};

  if (!data.nama || !data.nama.trim()) {
    errors.nama = "Nama wajib diisi.";
  }
  if (!FUNGSI_VALID.includes(data.fungsi)) {
    errors.fungsi = "Fungsi bangunan tidak dikenal.";
  }
  if (!data.provinsi || !data.provinsi.trim()) {
    errors.provinsi = "Provinsi wajib diisi.";
  }
  if (!data.kabupaten || !data.kabupaten.trim()) {
    errors.kabupaten = "Kabupaten wajib diisi.";
  }
  if (!Number.isFinite(data.luas_m2) || data.luas_m2 <= 0) {
    errors.luas_m2 = "Luas harus lebih dari 0 m².";
  }
  if (!Number.isInteger(data.jumlah_lantai) || data.jumlah_lantai < 1) {
    errors.jumlah_lantai = "Jumlah lantai harus minimal 1.";
  }
  if (!Number.isFinite(data.tinggi_lantai_m) || data.tinggi_lantai_m <= 0) {
    errors.tinggi_lantai_m = "Tinggi lantai harus lebih dari 0 m.";
  }
  if (!data.sistem_struktur || !data.sistem_struktur.trim()) {
    errors.sistem_struktur = "Sistem struktur wajib diisi.";
  }

  return { valid: Object.keys(errors).length === 0, errors };
}
