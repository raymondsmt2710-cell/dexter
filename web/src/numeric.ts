export interface NumericParseResult {
  valid: boolean;
  value: number | null;
}

/**
 * Parse input teks dari field angka tanpa mengubah input tak valid menjadi 0.
 *
 * Nilai kosong, bukan angka, atau di luar rentang ditandai tidak valid agar
 * pengguna mendapat umpan balik sebelum request dikirim ke API.
 */
export function parseNumericInput(
  raw: string,
  min?: number,
  max?: number,
): NumericParseResult {
  const trimmed = raw.trim();
  if (trimmed === "") {
    return { valid: false, value: null };
  }

  const parsed = Number(trimmed);
  if (!Number.isFinite(parsed)) {
    return { valid: false, value: null };
  }
  if (min !== undefined && parsed < min) {
    return { valid: false, value: parsed };
  }
  if (max !== undefined && parsed > max) {
    return { valid: false, value: parsed };
  }
  return { valid: true, value: parsed };
}
