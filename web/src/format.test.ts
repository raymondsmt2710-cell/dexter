import { describe, expect, it } from "vitest";

import { formatAngka, formatRupiah } from "./format";

describe("format angka & rupiah", () => {
  it("memformat rupiah dengan pemisah ribuan titik", () => {
    expect(formatRupiah(0)).toBe("Rp0");
    expect(formatRupiah(1500000)).toBe("Rp1.500.000");
    expect(formatRupiah(1234567.4)).toBe("Rp1.234.567");
    expect(formatRupiah(-2500)).toBe("-Rp2.500");
  });

  it("memformat angka dengan koma desimal Indonesia", () => {
    expect(formatAngka(1234.5678)).toBe("1.234,568");
    expect(formatAngka(12)).toBe("12");
  });
});
