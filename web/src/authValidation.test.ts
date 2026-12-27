import { describe, expect, it } from "vitest";

import {
  validateEmail,
  validateLoginForm,
  validateName,
  validatePassword,
  validateRegisterForm,
} from "./authValidation";

describe("validasi akun", () => {
  it("menerima email valid dan menolak yang tidak valid", () => {
    expect(validateEmail("  Ani@Example.com ")).toBeNull();
    expect(validateEmail("bukan-email")).not.toBeNull();
    expect(validateEmail("")).not.toBeNull();
  });

  it("kata sandi minimal 8 karakter dan maksimal 72 byte", () => {
    expect(validatePassword("rahasia123")).toBeNull();
    expect(validatePassword("pendek")).toContain("minimal 8");
    expect(validatePassword("a".repeat(73))).toContain("72");
  });

  it("nama wajib diisi", () => {
    expect(validateName("Ani")).toBeNull();
    expect(validateName("   ")).not.toBeNull();
  });

  it("form daftar mengumpulkan semua error", () => {
    const hasil = validateRegisterForm({ nama: "", email: "x", password: "123" });
    expect(hasil.valid).toBe(false);
    expect(Object.keys(hasil.errors).sort()).toEqual(["email", "nama", "password"]);
  });

  it("form daftar valid", () => {
    const hasil = validateRegisterForm({
      nama: "Ani",
      email: "ani@example.com",
      password: "rahasia123",
    });
    expect(hasil.valid).toBe(true);
    expect(hasil.errors).toEqual({});
  });

  it("form masuk hanya butuh email dan kata sandi", () => {
    expect(validateLoginForm({ email: "ani@example.com", password: "rahasia123" }).valid).toBe(
      true,
    );
    expect(validateLoginForm({ email: "", password: "" }).valid).toBe(false);
  });
});
