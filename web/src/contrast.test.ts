import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import { describe, expect, it } from "vitest";

const tokensCss = readFileSync(
  resolve(import.meta.dirname, "styles/tokens.css"),
  "utf-8",
);

function token(name: string): string {
  const match = tokensCss.match(new RegExp(`--${name}:\\s*(#[0-9a-fA-F]{6})\\s*;`));
  if (!match) {
    throw new Error(`Token warna --${name} tidak ditemukan di tokens.css`);
  }
  return match[1];
}

function luminance(hex: string): number {
  const channels = hex
    .replace("#", "")
    .match(/.{2}/g)!
    .map((part) => parseInt(part, 16) / 255)
    .map((value) =>
      value <= 0.03928 ? value / 12.92 : Math.pow((value + 0.055) / 1.055, 2.4),
    );
  return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2];
}

function contrast(foreground: string, background: string): number {
  const a = luminance(foreground);
  const b = luminance(background);
  const lighter = Math.max(a, b);
  const darker = Math.min(a, b);
  return (lighter + 0.05) / (darker + 0.05);
}

const pasanganTeks: [string, string][] = [
  ["ink", "paper"],
  ["ink", "surface-1"],
  ["ink", "surface-2"],
  ["text-muted", "paper"],
  ["text-muted", "surface-1"],
  ["text-muted", "surface-2"],
  ["text-soft", "paper"],
  ["text-soft", "surface-1"],
  ["text-soft", "surface-2"],
  ["surface-1", "blueprint"],
  ["surface-1", "blueprint-dark"],
  ["surface-1", "green"],
  ["surface-1", "red"],
  ["ink", "yellow"],
  ["yellow-ink", "amber-soft"],
  ["green-ink", "success-soft"],
  ["red-ink", "danger-soft"],
  ["blueprint-dark", "accent-soft"],
  ["blueprint", "surface-1"],
];

describe("kontras token WCAG 2.1 AA", () => {
  it.each(pasanganTeks)(
    "teks %s pada latar %s minimal 4,5:1",
    (foregroundToken, backgroundToken) => {
      const ratio = contrast(token(foregroundToken), token(backgroundToken));
      expect(ratio).toBeGreaterThanOrEqual(4.5);
    },
  );

  it("teks putih tidak dipakai di atas kuning alat berat", () => {
    expect(contrast(token("surface-1"), token("yellow"))).toBeLessThan(4.5);
  });
});
