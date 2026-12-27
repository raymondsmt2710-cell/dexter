import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import Alert from "./Alert";
import PageHeader from "./PageHeader";
import StatusBadge from "./StatusBadge";

describe("PageHeader", () => {
  it("merender eyebrow, h1, lede, notes, dan actions", () => {
    const html = renderToStaticMarkup(
      <MemoryRouter>
        <PageHeader
          eyebrow="Geologi dan Tanah"
          title="Skrining awal lokasi"
          lede="Deskripsi singkat."
          notes={<p className="dexter-disclaimer">Perkiraan awal.</p>}
          actions={<a href="/material">Lihat material</a>}
        />
      </MemoryRouter>,
    );
    expect(html).toContain('class="page-header"');
    expect(html).toContain('<p class="eyebrow">Geologi dan Tanah</p>');
    expect(html).toContain("<h1>Skrining awal lokasi</h1>");
    expect(html).toContain("Deskripsi singkat.");
    expect(html).toContain("page-header-notes");
    expect(html).toContain("Perkiraan awal.");
    expect(html).toContain("page-header-actions");
  });

  it("menghilangkan notes/actions bila tidak diberikan", () => {
    const html = renderToStaticMarkup(
      <MemoryRouter>
        <PageHeader eyebrow="Tentang" title="Tentang Dexter" />
      </MemoryRouter>,
    );
    expect(html).not.toContain("page-header-notes");
    expect(html).not.toContain("page-header-actions");
    expect(html).not.toContain("lede");
  });
});

describe("Alert", () => {
  it("merender role alert dengan judul bawaan", () => {
    const html = renderToStaticMarkup(<Alert>Server mati</Alert>);
    expect(html).toContain('class="alert"');
    expect(html).toContain('role="alert"');
    expect(html).toContain("<strong>Perhatian.</strong>");
    expect(html).toContain("Server mati");
  });

  it("memakai judul khusus", () => {
    const html = renderToStaticMarkup(<Alert title="Gagal memuat">Detail</Alert>);
    expect(html).toContain("<strong>Gagal memuat.</strong>");
  });
});

describe("StatusBadge", () => {
  it("merender kelas nada dan teks", () => {
    const html = renderToStaticMarkup(
      <StatusBadge tone="warn">Keyakinan rendah</StatusBadge>,
    );
    expect(html).toContain('class="status-badge status-badge-warn"');
    expect(html).toContain("Keyakinan rendah");
  });
});
