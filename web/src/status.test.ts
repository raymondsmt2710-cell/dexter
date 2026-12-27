import { describe, expect, it } from "vitest";

import { toneKeyakinan, toneStatusBahaya } from "./status";

describe("tone status bahaya", () => {
  it("memetakan status ke nada badge", () => {
    expect(toneStatusBahaya("rendah")).toBe("ok");
    expect(toneStatusBahaya("indikasi_awal")).toBe("ok");
    expect(toneStatusBahaya("sedang")).toBe("warn");
    expect(toneStatusBahaya("tinggi")).toBe("danger");
    expect(toneStatusBahaya("belum_dicek")).toBe("neutral");
    expect(toneStatusBahaya("data_tanah_kurang")).toBe("neutral");
    expect(toneStatusBahaya("nilai_aneh")).toBe("neutral");
  });
});

describe("tone keyakinan", () => {
  it("keyakinan rendah diberi nada peringatan", () => {
    expect(toneKeyakinan("rendah")).toBe("warn");
    expect(toneKeyakinan("sedang")).toBe("info");
    expect(toneKeyakinan("tinggi")).toBe("ok");
    expect(toneKeyakinan("lainnya")).toBe("neutral");
  });
});
