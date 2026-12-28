import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import FieldModeToggle, { FIELD_MODE_STORAGE_KEY } from "./FieldModeToggle";

describe("FieldModeToggle", () => {
  it("menampilkan tombol mode lapangan tidak aktif", () => {
    const html = renderToStaticMarkup(
      <FieldModeToggle active={false} onToggle={() => undefined} />,
    );
    expect(html).toContain('type="button"');
    expect(html).toContain('aria-pressed="false"');
    expect(html).toContain("Mode lapangan");
    expect(html).not.toContain("aktif");
  });

  it("menandai aria-pressed saat aktif dan menyebut status aktif", () => {
    const html = renderToStaticMarkup(
      <FieldModeToggle active={true} onToggle={() => undefined} />,
    );
    expect(html).toContain('aria-pressed="true"');
    expect(html).toContain("Mode lapangan aktif");
  });

  it("memakai kunci localStorage yang stabil", () => {
    expect(FIELD_MODE_STORAGE_KEY).toBe("dexter-field-mode");
  });
});
