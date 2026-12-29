import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import AnalysisProcess from "./AnalysisProcess";
import AssistantPanel from "./AssistantPanel";
import BudgetTimeline from "./BudgetTimeline";
import LahanPreview from "./LahanPreview";
import PetaIndonesia from "./PetaIndonesia";
import WorkspaceShell from "./WorkspaceShell";
import { LayerList, StageChecklist } from "./WorkspacePanels";
import { buildTimeline, type Suggestion } from "../workspace";

const usulan: Suggestion = {
  id: "A-B",
  judul: "Ganti ke Struktur baja ringan",
  sebelum: {
    kode: "A",
    judul: "Struktur rangka beton",
    biaya: 300_000_000,
    struktur: "Rangka beton bertulang",
    material: "Beton bertulang",
    gaya: "Tropis modern",
  },
  sesudah: {
    kode: "B",
    judul: "Struktur baja ringan",
    biaya: 280_000_000,
    struktur: "Rangka baja ringan",
    material: "Baja ringan",
    gaya: "Modern minimalis",
  },
  selisihBiaya: -20_000_000,
  arah: "turun",
  alasan: ["Lebih ringan dan cepat dipasang"],
  sumber: ["Opsi B: Rangka baja ringan", "Material: Baja ringan"],
  keyakinan: "rendah",
  alasanKeyakinan: "Harga baja belum disurvei",
  dataHilang: ["Harga baja terkini"],
  risiko: ["Perlu perawatan"],
  kelebihan: ["Cepat dipasang"],
};

describe("WorkspaceShell", () => {
  it("merender panel kiri, kanvas, asisten, bawah, dan tab ponsel", () => {
    const html = renderToStaticMarkup(
      <MemoryRouter>
        <WorkspaceShell
          title="Analisis rangka"
          kicker="Ruang kerja"
          meta="Elastis linier"
          left={<div>Panel tahap</div>}
          canvas={<div>Isi kanvas</div>}
          assistant={<div>Panel asisten</div>}
          bottom={<div>Panel anggaran</div>}
        />
      </MemoryRouter>,
    );
    expect(html).toContain('class="workspace-shell"');
    expect(html).toContain("Analisis rangka");
    expect(html).toContain("Ruang kerja");
    expect(html).toContain("Elastis linier");
    expect(html).toContain("Panel tahap");
    expect(html).toContain("Isi kanvas");
    expect(html).toContain("Panel asisten");
    expect(html).toContain("Panel anggaran");
    expect(html).toContain('class="ws-mobile-tabs"');
    expect(html).toContain("Tahap");
    expect(html).toContain("Asisten");
    expect(html).toContain("Biaya");
    expect(html).toContain('aria-expanded="false"');
    expect(html).not.toContain('role="dialog"');
  });
});

describe("AssistantPanel", () => {
  it("merender kartu usulan sebelum-sesudah, selisih biaya, dan tombol keputusan", () => {
    const html = renderToStaticMarkup(
      <AssistantPanel suggestions={[usulan]} insights={[]} />,
    );
    expect(html).toContain("Usulan sebelum &amp; sesudah");
    expect(html).toContain("Struktur rangka beton");
    expect(html).toContain("Struktur baja ringan");
    expect(html).toContain("Sebelum");
    expect(html).toContain("Sesudah");
    expect(html).toContain("Rp20.000.000");
    expect(html).toContain("(turun)");
    expect(html).toContain("Lebih ringan dan cepat dipasang");
    expect(html).toContain("rendah");
    expect(html).toContain("Harga baja belum disurvei");
    expect(html).toContain("Harga baja terkini");
    expect(html).toContain("Opsi B: Rangka baja ringan");
    expect(html).toContain("Terapkan");
    expect(html).toContain("Tolak");
    expect(html).toContain("Sorot di kanvas");
    expect(html).toContain("belum disimpan ke server");
  });

  it("merender temuan dan keadaan kosong yang jujur", () => {
    const insightsHtml = renderToStaticMarkup(
      <AssistantPanel
        insights={[
          {
            id: "analisis-perpindahan",
            judul: "Perpindahan maksimum",
            isi: "1,25 mm pada node 7.",
            sumber: "AnalysisOut.summary",
            tone: "info",
            highlightNode: 7,
          },
        ]}
      />,
    );
    expect(insightsHtml).toContain("Temuan data");
    expect(insightsHtml).toContain("Perpindahan maksimum");
    expect(insightsHtml).toContain("1,25 mm pada node 7.");
    expect(insightsHtml).toContain("AnalysisOut.summary");

    const emptyHtml = renderToStaticMarkup(
      <AssistantPanel emptyMessage="Jalankan analisis untuk melihat temuan." />,
    );
    expect(emptyHtml).toContain("Jalankan analisis untuk melihat temuan.");
  });

  it("menyembunyikan bagian kelebihan/risiko yang kosong dan menampilkan keputusan terkendali", () => {
    const tanpaDetail = renderToStaticMarkup(
      <AssistantPanel
        suggestions={[{ ...usulan, kelebihan: [], risiko: [] }]}
        insights={[]}
        decisions={{ "A-B": "ditolak" }}
      />,
    );
    expect(tanpaDetail).not.toContain("Kelebihan &amp; risiko");
    expect(tanpaDetail).toContain("Ditolak");
    expect(tanpaDetail).toContain('aria-pressed="true"');
  });

  it("merender tombol sorot untuk temuan lahan, peta, dan baris RAB", () => {
    const lahan = renderToStaticMarkup(
      <AssistantPanel
        insights={[
          {
            id: "studi-lahan",
            judul: "Dimensi lahan",
            isi: "12 m × 10 m.",
            sumber: "StudiKasusOut",
            tone: "info",
            highlight: { kind: "lahan" },
          },
        ]}
        highlightedInsightId="studi-lahan"
        onHighlightInsight={() => undefined}
      />,
    );
    expect(lahan).toContain("Sorot lahan di denah");
    expect(lahan).toContain('aria-pressed="true"');
    expect(lahan).toContain("ws-insight is-highlighted");

    const peta = renderToStaticMarkup(
      <AssistantPanel
        insights={[
          {
            id: "studi-koordinat",
            judul: "Koordinat lokasi",
            isi: "-6,2, 106,8.",
            sumber: "StudiKasusOut",
            tone: "info",
            highlight: { kind: "peta" },
          },
        ]}
        onHighlightInsight={() => undefined}
      />,
    );
    expect(peta).toContain("Sorot lokasi di peta");

    const rab = renderToStaticMarkup(
      <AssistantPanel
        insights={[
          {
            id: "rab-harga-contoh",
            judul: "Harga contoh belum diganti",
            isi: "2 baris memakai wilayah Contoh.",
            sumber: 'RabOut.lines · wilayah "Contoh"',
            tone: "warn",
            highlight: { kind: "rab", materials: ["semen", "besi"] },
          },
        ]}
        onHighlightInsight={() => undefined}
      />,
    );
    expect(rab).toContain("Sorot 2 baris di tabel RAB");
  });
});

describe("AnalysisProcess", () => {
  it("menampilkan langkah nyata beserta status teks, bukan animasi", () => {
    const html = renderToStaticMarkup(
      <AnalysisProcess phase="running" requestReady result={null} />,
    );
    expect(html).toContain("Parameter model siap");
    expect(html).toContain("Menunggu respons solver");
    expect(html).toContain("Permintaan analisis elastis linier");
    expect(html).toContain('data-status="aktif"');
    expect(html).toContain('data-status="menunggu"');
    expect(html).toContain('role="status"');
  });
});

describe("Sorotan kanvas studi kasus", () => {
  it("menandai pratinjau lahan dan peta saat disorot asisten", () => {
    const lahan = renderToStaticMarkup(
      <LahanPreview panjang={12} lebar={8} arahHadap="timur" highlighted />,
    );
    expect(lahan).toContain("lahan-preview is-highlighted");

    const peta = renderToStaticMarkup(
      <PetaIndonesia penanda={{ lat: -6.2, lon: 106.8 }} onPilih={() => undefined} highlighted />,
    );
    expect(peta).toContain("peta-figure is-highlighted");
  });
});

describe("WorkspacePanels", () => {
  it("merender checklist tahap dengan teks status dan lapisan informasi", () => {
    const html = renderToStaticMarkup(
      <div>
        <StageChecklist steps={buildTimeline("A", { belumTersedia: ["B", "C"] })} />
        <LayerList
          items={[
            { id: "lahan", label: "Dimensi lahan", swatch: "lahan", active: true },
            { id: "catatan", label: "Ketentuan lokal", swatch: "catatan" },
          ]}
        />
      </div>,
    );
    expect(html).toContain("Lokasi &amp; Lahan");
    expect(html).toContain("sedang dikerjakan");
    expect(html).toContain("belum tersedia");
    expect(html).toContain("Dimensi lahan");
    expect(html).toContain("swatch-lahan");
    expect(html).toContain("Ketentuan lokal");
    expect(html).toContain("ws-layer-item is-active");
  });
});

describe("BudgetTimeline", () => {
  it("merender anggaran dari data dan linimasa dengan status teks", () => {
    const html = renderToStaticMarkup(
      <MemoryRouter>
        <BudgetTimeline
          budget={{
            value: 15_500_000,
            label: "Total RAB perkiraan awal",
            note: "Belum termasuk biaya tak terduga.",
            source: "RAB 2 baris material",
          }}
          timeline={buildTimeline("C", { selesai: ["A", "B"] })}
          links={[{ to: "/rab", label: "Buka RAB" }]}
        />
      </MemoryRouter>,
    );
    expect(html).toContain("Rp15.500.000");
    expect(html).toContain("Total RAB perkiraan awal");
    expect(html).toContain("Belum termasuk biaya tak terduga.");
    expect(html).toContain("RAB 2 baris material");
    expect(html).toContain("Linimasa tahap");
    expect(html).toContain("Lokasi &amp; Lahan");
    expect(html).toContain("selesai");
    expect(html).toContain("sedang dikerjakan");
    expect(html).toContain("menunggu");
    expect(html).toContain("ws-timeline-step is-done");
    expect(html).toContain("ws-timeline-step is-active");
    expect(html).toContain("ws-timeline-step is-later");
    expect(html).toContain('href="/rab"');
  });

  it("menampilkan keadaan belum dihitung bila anggaran tidak tersedia", () => {
    const html = renderToStaticMarkup(
      <MemoryRouter>
        <BudgetTimeline
          timeline={buildTimeline("A", { belumTersedia: ["B", "C", "D", "E"] })}
          links={[{ to: "/rab", label: "Hitung RAB" }]}
        />
      </MemoryRouter>,
    );
    expect(html).toContain("Anggaran belum dihitung.");
    expect(html).toContain("belum tersedia");
    expect(html).toContain("Hitung RAB");
  });
});
