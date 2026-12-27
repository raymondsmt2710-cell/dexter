import { describe, expect, it } from "vitest";

import { emptyPriceRows, validatePriceRows } from "./rabForm";

function rowsTerisi() {
  return emptyPriceRows().map((row, index) => ({
    ...row,
    wilayah: "Kota Semarang",
    sumber: "Survei toko A",
    tanggal: "2026-12-20",
    harga: String((index + 1) * 1000),
  }));
}

describe("validasi baris harga RAB", () => {
  it("baris kosong semua ditolak dengan pesan per field", () => {
    const hasil = validatePriceRows(emptyPriceRows());
    expect(hasil.valid).toBe(false);
    expect(hasil.errors["0.wilayah"]).toContain("Wilayah");
    expect(hasil.errors["0.sumber"]).toContain("Sumber");
    expect(hasil.errors["0.tanggal"]).toContain("Tanggal");
    expect(hasil.errors["0.harga"]).toContain("Harga");
    expect(hasil.prices).toEqual([]);
  });

  it("baris lengkap valid menghasilkan prices numerik", () => {
    const hasil = validatePriceRows(rowsTerisi());
    expect(hasil.valid).toBe(true);
    expect(hasil.errors).toEqual({});
    expect(hasil.prices).toHaveLength(5);
    expect(hasil.prices[0]).toEqual({
      material: "beton",
      satuan: "m³",
      wilayah: "Kota Semarang",
      sumber: "Survei toko A",
      tanggal: "2026-12-20",
      harga: 1000,
    });
  });

  it("menolak harga nol, negatif, atau bukan angka", () => {
    const rows = rowsTerisi();
    rows[0].harga = "0";
    rows[1].harga = "-5";
    rows[2].harga = "abc";
    const hasil = validatePriceRows(rows);
    expect(hasil.valid).toBe(false);
    expect(hasil.errors["0.harga"]).toBeTruthy();
    expect(hasil.errors["1.harga"]).toBeTruthy();
    expect(hasil.errors["2.harga"]).toBeTruthy();
    expect(hasil.prices).toHaveLength(2);
  });

  it("menolak tanggal yang tidak berformat YYYY-MM-DD", () => {
    const rows = rowsTerisi();
    rows[3].tanggal = "20/12/2026";
    const hasil = validatePriceRows(rows);
    expect(hasil.valid).toBe(false);
    expect(hasil.errors["3.tanggal"]).toContain("YYYY-MM-DD");
  });

  it("hanya mengirim baris yang valid", () => {
    const rows = rowsTerisi();
    rows[4].wilayah = "  ";
    const hasil = validatePriceRows(rows);
    expect(hasil.valid).toBe(false);
    expect(hasil.prices).toHaveLength(4);
  });
});
