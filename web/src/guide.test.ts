import { describe, expect, it } from "vitest";

import { formatFormula } from "./guide";

describe("formatFormula", () => {
  it("menampilkan ekspresi dan satuan", () => {
    expect(
      formatFormula({
        name: "Volume",
        ekspresi: "V = p x l x t",
        satuan: "m³",
        keterangan: "",
      }),
    ).toBe("Volume: V = p x l x t (m³)");
  });
});
