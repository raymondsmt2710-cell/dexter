import { describe, expect, it } from "vitest";

import { koordinatDariKlik, titikDariKoordinat } from "./map";

describe("koordinat peta skematis Indonesia", () => {
  it("sudut kiri atas menghasilkan lintang utara dan bujur barat", () => {
    expect(koordinatDariKlik(0, 0)).toEqual({ lat: 6.5, lon: 94.5 });
  });

  it("sudut kanan bawah menghasilkan lintang selatan dan bujur timur", () => {
    expect(koordinatDariKlik(1, 1)).toEqual({ lat: -11.5, lon: 141.5 });
  });

  it("titik tengah berada di kisaran tengah Indonesia", () => {
    const koordinat = koordinatDariKlik(0.5, 0.5);
    expect(koordinat.lat).toBeCloseTo(-2.5, 6);
    expect(koordinat.lon).toBeCloseTo(118, 6);
  });

  it("menjepit fraksi di luar 0..1 dan menangani NaN", () => {
    expect(koordinatDariKlik(-0.5, 2)).toEqual({ lat: -11.5, lon: 94.5 });
    expect(koordinatDariKlik(Number.NaN, Number.POSITIVE_INFINITY)).toEqual({
      lat: 6.5,
      lon: 94.5,
    });
  });

  it("konversi balik konsisten dengan konversi klik", () => {
    const titik = titikDariKoordinat(-2.5, 118);
    expect(titik.fx).toBeCloseTo(0.5, 6);
    expect(titik.fy).toBeCloseTo(0.5, 6);

    const koordinat = koordinatDariKlik(0.3, 0.4);
    const balik = titikDariKoordinat(koordinat.lat, koordinat.lon);
    expect(balik.fx).toBeCloseTo(0.3, 3);
    expect(balik.fy).toBeCloseTo(0.4, 3);
  });

  it("menangani koordinat di luar Indonesia atau tidak valid", () => {
    expect(titikDariKoordinat(-2.5, 118)).toEqual(
      expect.objectContaining({
        fx: expect.any(Number),
        fy: expect.any(Number),
      }),
    );
    expect(titikDariKoordinat(80, 10)).toEqual({ fx: 0, fy: 0 });
    expect(titikDariKoordinat(Number.NaN, 100)).toEqual({ fx: 0.5, fy: 0.5 });
  });
});
