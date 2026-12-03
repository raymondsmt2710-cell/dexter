import { describe, expect, it } from "vitest";

import { parseNumericInput } from "./numeric";

describe("parseNumericInput", () => {
  it("menerima angka dalam rentang", () => {
    expect(parseNumericInput("3.5", 1, 10)).toEqual({ valid: true, value: 3.5 });
  });

  it("menolak input kosong", () => {
    expect(parseNumericInput("", 0, 10)).toEqual({ valid: false, value: null });
  });

  it("menolak teks yang bukan angka", () => {
    expect(parseNumericInput("abc", 0, 10)).toEqual({
      valid: false,
      value: null,
    });
  });

  it("menolak angka di bawah batas minimum", () => {
    expect(parseNumericInput("0.5", 1, 10)).toEqual({
      valid: false,
      value: 0.5,
    });
  });

  it("menolak angka di atas batas maksimum", () => {
    expect(parseNumericInput("11", 1, 10)).toEqual({
      valid: false,
      value: 11,
    });
  });
});
