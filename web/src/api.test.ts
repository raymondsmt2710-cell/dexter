import { describe, expect, it } from "vitest";

import { describeApiError } from "./api";

describe("describeApiError", () => {
  it("meneruskan pesan Error", () => {
    expect(describeApiError(new Error("Server mati"))).toBe("Server mati");
  });

  it("menjelaskan error tak dikenal", () => {
    expect(describeApiError("aneh")).toBeTruthy();
  });
});
