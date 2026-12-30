import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";

import AssistantPanel from "./AssistantPanel";
import CommandPalette from "./CommandPalette";
import ErrorBoundary from "./ErrorBoundary";
import FrameViewer from "./FrameViewer";
import GlossaryTerm from "./GlossaryTerm";
import LearningNote from "./LearningNote";
import MissingDataPanel from "./MissingDataPanel";
import PrecheckPanel from "./PrecheckPanel";
import SoilDepthChart from "./SoilDepthChart";
import { PREFERENCES_STORAGE_KEY, PreferencesProvider } from "../preferences";
import type { ModelOut, SeriTanahOut } from "../types";

afterEach(() => {
  vi.unstubAllGlobals();
});

const model: ModelOut = {
  nodes: [
    { tag: 1, x: 0, y: 0, z: 0 },
    { tag: 2, x: 4, y: 0, z: 0 },
    { tag: 3, x: 0, y: 3, z: 0 },
    { tag: 4, x: 4, y: 3, z: 0 },
  ],
  elements: [
    { tag: 1, node_i: 1, node_j: 3, element_type: "column" },
    { tag: 2, node_i: 2, node_j: 4, element_type: "column" },
    { tag: 3, node_i: 3, node_j: 4, element_type: "beam" },
  ],
};

const displacements = [1, 2, 3, 4].map((tag) => ({
  tag,
  ux: 0.001 * tag,
  uy: -0.0005,
  uz: 0,
  rx: 0,
  ry: 0,
  rz: 0,
}));

const seriTanah: SeriTanahOut[] = [
  {
    titik: "BH-1",
    jenis: "boring",
    satuan: "pukulan",
    bacaan: [
      { kedalaman_m: 1, nilai: 5 },
      { kedalaman_m: 3, nilai: 12 },
    ],
  },
];

describe("panel data hilang", () => {
  it("menampilkan daftar data hilang dan catatan batas", () => {
    const html = renderToStaticMarkup(
      <MissingDataPanel
        items={["Data uji tanah.", "Gaya dalam elemen."]}
        title="Belum tersedia"
        note="Catatan jujur."
      />,
    );
    expect(html).toContain('aria-label="Belum tersedia"');
    expect(html).toContain("Data uji tanah.");
    expect(html).toContain("Gaya dalam elemen.");
    expect(html).toContain("Catatan jujur.");
  });

  it("menyatakan data minimum terisi tanpa mengklaim aman", () => {
    const html = renderToStaticMarkup(<MissingDataPanel items={[]} />);
    expect(html).toContain("Data minimum yang dicatat sudah terisi.");
    expect(html).toContain("pengesahan insinyur tetap diperlukan");
  });
});

describe("GlossaryTerm", () => {
  it("menautkan istilah yang dikenal ke halaman glosarium", () => {
    const html = renderToStaticMarkup(
      <MemoryRouter>
        <GlossaryTerm id="eskalasi" />
      </MemoryRouter>,
    );
    expect(html).toContain("/glosarium?istilah=eskalasi");
    expect(html).toContain("Eskalasi harga");
    expect(html).toContain("title=");
  });

  it("menampilkan teks cadangan untuk istilah yang tidak dikenal", () => {
    const html = renderToStaticMarkup(
      <MemoryRouter>
        <GlossaryTerm id="tidak-ada">istilah asing</GlossaryTerm>
      </MemoryRouter>,
    );
    expect(html).toBe("istilah asing");
  });
});

describe("CommandPalette", () => {
  it("tidak merender apa pun saat tertutup", () => {
    const html = renderToStaticMarkup(
      <MemoryRouter>
        <CommandPalette open={false} onClose={() => undefined} />
      </MemoryRouter>,
    );
    expect(html).toBe("");
  });

  it("merender dialog, pencarian, dan perintah halaman", () => {
    const html = renderToStaticMarkup(
      <MemoryRouter>
        <CommandPalette open onClose={() => undefined} />
      </MemoryRouter>,
    );
    expect(html).toContain('role="dialog"');
    expect(html).toContain('aria-modal="true"');
    expect(html).toContain('aria-label="Palet perintah Dexter"');
    expect(html).toContain('role="listbox"');
    expect(html).toContain("Alur proyek terpadu");
    expect(html).toContain("Glosarium istilah");
    expect(html).toContain("Preferensi tampilan");
    expect(html).toContain("Tutup");
  });
});

describe("ErrorBoundary", () => {
  it("merender anak saat tidak ada kesalahan", () => {
    const html = renderToStaticMarkup(
      <ErrorBoundary>
        <p>Konten aman</p>
      </ErrorBoundary>,
    );
    expect(html).toContain("Konten aman");
  });

  it("menghasilkan state kesalahan yang ramah", () => {
    expect(ErrorBoundary.getDerivedStateFromError(new Error("rusak"))).toEqual({
      hasError: true,
      message: "rusak",
    });
    expect(ErrorBoundary.getDerivedStateFromError("aneh")).toEqual({
      hasError: true,
      message: "Terjadi kesalahan tampilan.",
    });
  });
});

describe("PrecheckPanel", () => {
  it("menonaktifkan tombol tanpa parameter dan menyatakan batas kepatuhan", () => {
    const html = renderToStaticMarkup(<PrecheckPanel request={null} />);
    expect(html).toContain("Kelengkapan SNI");
    expect(html).toContain("bukan pernyataan kepatuhan");
    expect(html).toContain("disabled");
    expect(html).toContain("Cek awal SNI");
  });
});

describe("SoilDepthChart", () => {
  it("merender kurva SVG berlabel dan tabel bacaan tanpa kesimpulan pondasi", () => {
    const html = renderToStaticMarkup(<SoilDepthChart seri={seriTanah} />);
    expect(html).toContain("BH-1");
    expect(html).toContain('role="img"');
    expect(html).toContain("Kurva kedalaman boring titik BH-1: 2 bacaan");
    expect(html).toContain("Bukan kesimpulan pondasi.");
    expect(html).toContain("Lihat tabel bacaan (2)");
    expect(html).toContain("Kedalaman (m)");
  });

  it("tidak merender apa pun bila seri kosong", () => {
    expect(renderToStaticMarkup(<SoilDepthChart seri={[]} />)).toBe("");
  });
});

describe("FrameViewer tanpa WebGL (render awal)", () => {
  it("menyediakan kontrol label, beban, reaksi, ekspor, dan gaya dalam yang jujur", () => {
    const html = renderToStaticMarkup(
      <FrameViewer
        model={model}
        displacements={displacements}
        reactions={[]}
        loads={{
          gravity_per_floor_node: 1000,
          lateral_top: 500,
          lateral_direction: "X",
        }}
        showDeformed
        scaleFactor={100}
      />,
    );
    expect(html).toContain('aria-label="Kontrol tampilan rangka"');
    expect(html).toContain("Tampilan 2D");
    expect(html).toContain("Label node");
    expect(html).toContain("Unduh PNG");
    expect(html).toContain("Unduh SVG (2D)");
    expect(html).toContain("Gaya dalam (belum tersedia)");
    expect(html).toContain("Putar deformasi");
    expect(html).toContain("Posisi deformasi 100%");
    expect(html).not.toContain("Gaya dalam (tersedia)");
  });
});

describe("LearningNote", () => {
  it("tersembunyi saat mode belajar bawaan nonaktif", () => {
    const html = renderToStaticMarkup(
      <PreferencesProvider>
        <LearningNote title="Catatan">Isi pelajaran</LearningNote>
      </PreferencesProvider>,
    );
    expect(html).toBe("");
  });

  it("tampil saat preferensi tersimpan mengaktifkan mode belajar", () => {
    vi.stubGlobal("window", {
      localStorage: {
        getItem: (key: string) =>
          key === PREFERENCES_STORAGE_KEY
            ? JSON.stringify({ learningMode: true })
            : null,
        setItem: () => undefined,
      },
    });
    const html = renderToStaticMarkup(
      <PreferencesProvider>
        <LearningNote title="Cara membaca deformasi">Isi pelajaran</LearningNote>
      </PreferencesProvider>,
    );
    expect(html).toContain('aria-label="Cara membaca deformasi"');
    expect(html).toContain("Isi pelajaran");
  });
});

describe("AssistantPanel tanya asisten", () => {
  it("menampilkan bagian tanya berbasis aturan dan tautan glosarium", () => {
    const html = renderToStaticMarkup(<AssistantPanel />);
    expect(html).toContain("Tanya asisten (berbasis aturan, bersitasi)");
    expect(html).toContain("Pertanyaan singkat");
    expect(html).toContain("/glosarium?istilah=eskalasi");
    expect(html).toContain("/glosarium?istilah=rentang-rab");
  });
});
