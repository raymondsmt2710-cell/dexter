import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import Home from "./Home";

describe("Beranda", () => {
  it("menampilkan lima langkah alur dan tautan utama", () => {
    const html = renderToStaticMarkup(
      <MemoryRouter>
        <Home />
      </MemoryRouter>,
    );
    for (const href of [
      "/proyek",
      "/tanah",
      "/material",
      "/gaya",
      "/rekomendasi",
      "/rab",
      "/laporan",
      "/kalkulator",
      "/estimasi",
      "/panduan",
      "/standar",
      "/konsultasi",
      "/tentang",
    ]) {
      expect(html).toContain(`href="${href}"`);
    }
    expect((html.match(/class="home-step"/g) ?? []).length).toBe(5);
    expect(html).toContain("Perkiraan awal");
    expect(html).toContain("<h1>Belajar dan rencanakan struktur bangunan dengan benar</h1>");
  });
});
