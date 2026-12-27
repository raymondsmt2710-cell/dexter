import { describe, expect, it } from "vitest";

import { validateProjectForm } from "./project";

describe("validateProjectForm", () => {
  it("menolak luas 0", () => {
    const r = validateProjectForm({
      nama: "A",
      fungsi: "rumah_tinggal",
      provinsi: "x",
      kabupaten: "y",
      luas_m2: 0,
      jumlah_lantai: 1,
      tinggi_lantai_m: 3,
      sistem_struktur: "rangka_beton",
      catatan: "",
    });
    expect(r.valid).toBe(false);
    expect(r.errors.luas_m2).toBeTruthy();
  });

  it("menerima data valid", () => {
    const r = validateProjectForm({
      nama: "A",
      fungsi: "rumah_tinggal",
      provinsi: "x",
      kabupaten: "y",
      luas_m2: 100,
      jumlah_lantai: 2,
      tinggi_lantai_m: 3.2,
      sistem_struktur: "rangka_beton",
      catatan: "",
    });
    expect(r.valid).toBe(true);
  });
});
