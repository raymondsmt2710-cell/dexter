/** Utilitas tampilan untuk halaman panduan struktur. */

export interface Formula {
  name: string;
  ekspresi: string;
  satuan: string;
  keterangan: string;
}

/**
 * Format satu rumus menjadi satu baris yang menampilkan nama, ekspresi, dan
 * satuan. Satuan wajib tampil agar pengguna tidak salah membaca hasil.
 */
export function formatFormula(f: Formula): string {
  return `${f.name}: ${f.ekspresi} (${f.satuan})`;
}
