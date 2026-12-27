/** Konversi koordinat peta skematis Indonesia untuk penyaringan awal. */

export interface Koordinat {
  lat: number;
  lon: number;
}

export interface TitikPeta {
  fx: number;
  fy: number;
}

/** Batas kotak peta skematis Indonesia (bukan batas wilayah resmi). */
export const BATAS_INDONESIA = {
  lonMin: 94.5,
  lonMax: 141.5,
  latMin: -11.5,
  latMax: 6.5,
} as const;

function jepit01(nilai: number): number {
  if (!Number.isFinite(nilai)) {
    return 0;
  }
  return Math.min(1, Math.max(0, nilai));
}

function bulat4(nilai: number): number {
  return Math.round(nilai * 10000) / 10000;
}

/**
 * Ubah posisi klik pada bidang peta (fraksi 0..1 dari kiri-atas) menjadi
 * koordinat lintang/bujur di dalam kotak batas Indonesia.
 */
export function koordinatDariKlik(fx: number, fy: number): Koordinat {
  const x = jepit01(fx);
  const y = jepit01(fy);
  const lon =
    BATAS_INDONESIA.lonMin +
    x * (BATAS_INDONESIA.lonMax - BATAS_INDONESIA.lonMin);
  const lat =
    BATAS_INDONESIA.latMax -
    y * (BATAS_INDONESIA.latMax - BATAS_INDONESIA.latMin);
  return { lat: bulat4(lat), lon: bulat4(lon) };
}

/** Ubah koordinat menjadi fraksi posisi penanda pada peta skematis. */
export function titikDariKoordinat(lat: number, lon: number): TitikPeta {
  if (
    !Number.isFinite(lat) ||
    !Number.isFinite(lon) ||
    lat < -90 ||
    lat > 90 ||
    lon < -180 ||
    lon > 180
  ) {
    return { fx: 0.5, fy: 0.5 };
  }
  const fx =
    (lon - BATAS_INDONESIA.lonMin) /
    (BATAS_INDONESIA.lonMax - BATAS_INDONESIA.lonMin);
  const fy =
    (BATAS_INDONESIA.latMax - lat) /
    (BATAS_INDONESIA.latMax - BATAS_INDONESIA.latMin);
  return { fx: jepit01(fx), fy: jepit01(fy) };
}
