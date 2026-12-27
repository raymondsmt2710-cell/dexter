/** Bentuk form harga satuan RAB dan validasinya. */

import { parseNumericInput } from "./numeric";
import type { PriceIn } from "./types";

export interface PriceFormRow {
  material: string;
  satuan: string;
  wilayah: string;
  harga: string;
  sumber: string;
  tanggal: string;
}

export interface PriceValidationResult {
  valid: boolean;
  /** Pesan error per field dengan kunci `${indeksBaris}.${namaField}`. */
  errors: Record<string, string>;
  prices: PriceIn[];
}

const MATERIALS: { material: string; satuan: string }[] = [
  { material: "beton", satuan: "m³" },
  { material: "besi", satuan: "kg" },
  { material: "bata", satuan: "m²" },
  { material: "semen", satuan: "kg" },
  { material: "pasir", satuan: "m³" },
];

const TANGGAL_RE = /^\d{4}-\d{2}-\d{2}$/;

/** Buat baris harga kosong untuk semua material estimasi. */
export function emptyPriceRows(): PriceFormRow[] {
  return MATERIALS.map((m) => ({
    material: m.material,
    satuan: m.satuan,
    wilayah: "",
    harga: "",
    sumber: "",
    tanggal: "",
  }));
}

/**
 * Validasi baris harga: setiap harga wajib punya wilayah, sumber, tanggal
 * (YYYY-MM-DD), dan angka > 0. Baris valid dikonversi ke payload `PriceIn`.
 */
export function validatePriceRows(rows: PriceFormRow[]): PriceValidationResult {
  const errors: Record<string, string> = {};
  const prices: PriceIn[] = [];

  rows.forEach((row, index) => {
    const prefix = `${index}.`;
    const wilayah = row.wilayah.trim();
    const sumber = row.sumber.trim();
    const tanggal = row.tanggal.trim();
    const parsed = parseNumericInput(row.harga, 0);

    if (!wilayah) {
      errors[`${prefix}wilayah`] = "Wilayah wajib diisi.";
    }
    if (!sumber) {
      errors[`${prefix}sumber`] = "Sumber harga wajib diisi.";
    }
    if (!TANGGAL_RE.test(tanggal)) {
      errors[`${prefix}tanggal`] = "Tanggal wajib format YYYY-MM-DD.";
    }
    if (!parsed.valid || parsed.value === null || parsed.value <= 0) {
      errors[`${prefix}harga`] = "Harga harus lebih dari 0.";
    }

    const barisValid =
      wilayah &&
      sumber &&
      TANGGAL_RE.test(tanggal) &&
      parsed.valid &&
      parsed.value !== null &&
      parsed.value > 0;
    if (barisValid && parsed.value !== null) {
      prices.push({
        material: row.material,
        satuan: row.satuan,
        wilayah,
        sumber,
        tanggal,
        harga: parsed.value,
      });
    }
  });

  return { valid: Object.keys(errors).length === 0, errors, prices };
}
