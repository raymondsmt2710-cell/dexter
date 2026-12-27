import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import { describe, expect, it } from "vitest";

const src = resolve(import.meta.dirname);
const read = (path: string) => readFileSync(resolve(src, path), "utf-8");

describe("struktur CSS Dexter", () => {
  it("styles.css mengimpor lima bagian styles/", () => {
    const entry = read("styles.css");
    for (const part of ["tokens", "base", "layout", "components", "pages"]) {
      expect(entry).toContain(`@import "./styles/${part}.css"`);
    }
    expect(entry.replace(/@import[^;]+;/g, "").trim()).toBe("");
  });

  it("setiap berkas bagian tidak kosong", () => {
    for (const part of ["tokens", "base", "layout", "components", "pages"]) {
      expect(read(`styles/${part}.css`).trim().length).toBeGreaterThan(100);
    }
  });

  it("tokens.css memuat token inti", () => {
    const tokens = read("styles/tokens.css");
    for (const token of [
      "--surface-1",
      "--surface-2",
      "--surface-3",
      "--border-strong",
      "--text-soft",
      "--success",
      "--content-max",
      "--content-wide",
      "--radius-lg",
      "--shadow-1",
      "--text-3xl",
      "--space-3",
    ]) {
      expect(tokens).toContain(token);
    }
    expect(tokens).toContain("--bg:");
  });

  it("base.css menghormati reduced motion dan punya fokus terlihat", () => {
    const base = read("styles/base.css");
    expect(base).toContain("prefers-reduced-motion");
    expect(base).toContain(":focus-visible");
    expect(base).toContain("skip-link");
  });

  it("layout.css memuat shell, navigasi grup, menu ponsel, footer", () => {
    const layout = read("styles/layout.css");
    for (const cls of [
      ".app-shell",
      ".site-header",
      ".nav-group",
      ".nav-panel",
      ".nav-toggle",
      ".mobile-nav",
      ".app-footer",
      ".dexter-page-wide",
    ]) {
      expect(layout).toContain(cls);
    }
  });

  it("components.css memuat komponen bersama dan alias tanah-status", () => {
    const components = read("styles/components.css");
    for (const cls of [
      ".page-header",
      ".panel",
      ".dexter-card",
      ".status-badge",
      ".tanah-status",
      ".dexter-table",
      ".alert",
      ".dexter-form",
    ]) {
      expect(components).toContain(cls);
    }
    expect(read("styles/base.css")).toContain(".field-error");
  });
});
