/** Pembaca berkas impor CSV/XLSX untuk dikirim ke API sebagai teks/base64. */

export interface FileImportPayload {
  format: "csv" | "xlsx";
  teks?: string;
  xlsx_base64?: string;
  nama_berkas: string;
}

export const MAX_IMPORT_BYTES = 2_000_000;

export function bytesToBase64(bytes: Uint8Array): string {
  let binary = "";
  const chunk = 0x8000;
  for (let i = 0; i < bytes.length; i += chunk) {
    binary += String.fromCharCode(...bytes.subarray(i, i + chunk));
  }
  return btoa(binary);
}

export function formatDariNamaBerkas(nama: string): "csv" | "xlsx" | null {
  const lower = nama.trim().toLowerCase();
  if (lower.endsWith(".csv")) {
    return "csv";
  }
  if (lower.endsWith(".xlsx")) {
    return "xlsx";
  }
  return null;
}

/**
 * Baca berkas pilihan pengguna menjadi payload API. Menolak ekstensi lain
 * dan berkas terlalu besar dengan pesan berbahasa Indonesia.
 */
export async function readImportFile(file: File): Promise<FileImportPayload> {
  const format = formatDariNamaBerkas(file.name);
  if (!format) {
    throw new Error("Format berkas harus .csv atau .xlsx.");
  }
  if (file.size > MAX_IMPORT_BYTES) {
    throw new Error("Berkas terlalu besar (maksimal 2 MB).");
  }
  if (format === "csv") {
    return { format, teks: await file.text(), nama_berkas: file.name };
  }
  const buffer = await file.arrayBuffer();
  return {
    format,
    xlsx_base64: bytesToBase64(new Uint8Array(buffer)),
    nama_berkas: file.name,
  };
}
