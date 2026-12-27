/** Pemformatan angka dan rupiah untuk tampilan berbahasa Indonesia. */

/** Bulatkan angka dan beri pemisah ribuan titik, mis. `1.234.567`. */
export function formatAngka(nilai: number, maxFractionDigits = 3): string {
  return nilai.toLocaleString("id-ID", { maximumFractionDigits: maxFractionDigits });
}

/** Format rupiah tanpa desimal, mis. `Rp1.500.000` atau `-Rp2.500`. */
export function formatRupiah(nilai: number): string {
  const bulat = Math.round(nilai);
  const tanda = bulat < 0 ? "-" : "";
  const angka = Math.abs(bulat)
    .toString()
    .replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  return `${tanda}Rp${angka}`;
}
