/** Helper murni untuk fitur lanjutan RAB: impor harga dan daftar angka. */

import type { BarisHargaOut } from "./types";
import type { PriceFormRow } from "./rabForm";

export interface HasilPetakanHarga {
  rows: PriceFormRow[];
  cocok: string[];
  tidakCocok: string[];
}

function normalisasi(nilai: string): string {
  return nilai.trim().toLocaleLowerCase("id-ID");
}

/**
 * Petakan harga hasil impor ke baris material RAB berdasarkan nama material
 * (tanpa membedakan huruf besar/kecil). Baris tanpa pasangan dibiarkan kosong
 * agar pengguna tahu harga itu belum tercakup.
 */
export function mapImportedPricesToRows(
  currentRows: PriceFormRow[],
  imported: BarisHargaOut[],
): HasilPetakanHarga {
  const cocok: string[] = [];
  const tidakCocok: string[] = [];
  const rows = currentRows.map((row) => {
    const found = imported.find(
      (item) => normalisasi(item.material) === normalisasi(row.material),
    );
    if (!found) {
      return { ...row };
    }
    cocok.push(row.material);
    return {
      ...row,
      satuan: found.satuan || row.satuan,
      wilayah: found.wilayah,
      harga: String(found.harga),
      sumber: found.sumber,
      tanggal: found.tanggal,
    };
  });
  for (const item of imported) {
    if (!currentRows.some((row) => normalisasi(row.material) === normalisasi(item.material))) {
      tidakCocok.push(item.material);
    }
  }
  return { rows, cocok, tidakCocok };
}

export interface ParsedNumberList {
  values: number[];
  error: string | null;
}

/** Urai daftar angka dipisah koma; kosong/tidak valid dilaporkan jelas. */
export function parseNumberList(
  teks: string,
  min = 0,
  max = 100,
): ParsedNumberList {
  const bagian = teks
    .split(",")
    .map((item) => item.trim())
    .filter(Boolean);
  if (bagian.length === 0) {
    return { values: [], error: "Isi minimal satu angka." };
  }
  if (bagian.length > 10) {
    return { values: [], error: "Maksimal 10 angka." };
  }
  const values: number[] = [];
  for (const item of bagian) {
    const angka = Number(item.replace(",", "."));
    if (!Number.isFinite(angka) || angka < min || angka > max) {
      return {
        values: [],
        error: `Angka "${item}" harus di antara ${min} dan ${max}.`,
      };
    }
    values.push(angka);
  }
  return { values, error: null };
}
