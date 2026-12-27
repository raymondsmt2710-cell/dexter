import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import LahanPreview from "../components/LahanPreview";
import StepIndicator from "../components/StepIndicator";
import StudiKasusList from "../components/StudiKasusList";
import type { StudiKasusSummaryOut } from "../types";

const ITEMS: StudiKasusSummaryOut[] = [
  {
    id: 1,
    nama: "Rumah Budi",
    alamat: "Jl. Melati No. 10, Medan",
    panjang_m: 15,
    lebar_m: 10,
    diperbarui_pada: "2026-12-27T10:00:00+00:00",
  },
];

describe("StudiKasusList", () => {
  it("menampilkan kartu studi kasus dengan ukuran lahan dan aksi", () => {
    const html = renderToStaticMarkup(
      <MemoryRouter>
        <StudiKasusList items={ITEMS} onDelete={vi.fn()} />
      </MemoryRouter>,
    );
    expect(html).toContain("Rumah Budi");
    expect(html).toContain("Jl. Melati No. 10, Medan");
    expect(html).toContain("15 x 10 m");
    expect(html).toContain("Hapus");
    expect(html).toContain('href="/studi-kasus/1"');
  });

  it("menampilkan keadaan kosong", () => {
    const html = renderToStaticMarkup(
      <MemoryRouter>
        <StudiKasusList items={[]} onDelete={vi.fn()} />
      </MemoryRouter>,
    );
    expect(html).toContain("Belum ada studi kasus");
  });
});

describe("StepIndicator", () => {
  it("menandai langkah A aktif dan B-E belum tersedia", () => {
    const html = renderToStaticMarkup(<StepIndicator />);
    expect(html).toContain("Lokasi &amp; Lahan");
    expect((html.match(/belum tersedia/g) ?? []).length).toBe(4);
    expect(html).toContain("Denah");
    expect(html).toContain("Analisis");
    expect(html).toContain("RAB");
    expect(html).toContain("3D");
  });
});

describe("LahanPreview", () => {
  it("merender persegi panjang proporsional dengan label ukuran", () => {
    const html = renderToStaticMarkup(
      <LahanPreview panjang={15} lebar={10} arahHadap="utara" />,
    );
    expect(html).toContain("15 x 10 m");
    expect(html).toContain("<svg");
    expect(html).toContain("Utara");
  });

  it("tidak merender bila ukuran tidak valid", () => {
    const html = renderToStaticMarkup(
      <LahanPreview panjang={0} lebar={NaN} arahHadap="utara" />,
    );
    expect(html).not.toContain("<svg");
  });
});
