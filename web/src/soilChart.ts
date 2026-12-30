/** Hitungan batas grafik kedalaman tanah (tanpa kesimpulan geoteknik). */

import type { SeriTanahOut } from "./types";

export interface BatasGrafikTanah {
  kedalamanMaks: number;
  nilaiMin: number;
  nilaiMaks: number;
}

export function batasGrafikTanah(seri: SeriTanahOut[]): BatasGrafikTanah {
  const bacaan = seri.flatMap((item) => item.bacaan);
  if (bacaan.length === 0) {
    return { kedalamanMaks: 1, nilaiMin: 0, nilaiMaks: 1 };
  }
  const kedalamanTerbesar = Math.max(...bacaan.map((item) => item.kedalaman_m));
  const nilaiMin = Math.min(0, ...bacaan.map((item) => item.nilai));
  const nilaiTerbesar = Math.max(...bacaan.map((item) => item.nilai));
  return {
    kedalamanMaks: kedalamanTerbesar > 0 ? kedalamanTerbesar : 1,
    nilaiMin,
    nilaiMaks: nilaiTerbesar > nilaiMin ? nilaiTerbesar : nilaiMin + 1,
  };
}
