import { describe, expect, it } from "vitest";

import {
  buildAnalysisInsights,
  buildAnalysisProcess,
  buildRabInsights,
  buildRecommendationSuggestions,
  buildStudiKasusInsights,
  buildTimeline,
} from "./workspace";
import type {
  AnalysisOut,
  RabOut,
  RecommendationOptionOut,
  RecommendationOut,
  StudiKasusOut,
} from "./types";

function opsi(
  kode: string,
  judul: string,
  biaya: number,
  tambahan: Partial<RecommendationOptionOut> = {},
): RecommendationOptionOut {
  return {
    kode,
    judul,
    struktur: "Rangka beton bertulang",
    material: "Beton bertulang",
    gaya: "tropis-modern",
    gaya_nama: "Tropis modern",
    pondasi_indikasi: "Pondasi dalam (indikasi awal)",
    estimasi_biaya: biaya,
    faktor_biaya: 1,
    kelebihan: ["Kelebihan nyata"],
    risiko: ["Risiko nyata"],
    alasan: ["Alasan nyata dari opsi"],
    data_hilang: ["Data uji tanah"],
    tingkat_keyakinan: "sedang",
    alasan_keyakinan: "Data tanah belum lengkap",
    ...tambahan,
  };
}

describe("buildRecommendationSuggestions", () => {
  it("menyusun usulan dari opsi kedua dan seterusnya terhadap opsi pertama", () => {
    const hasil: RecommendationOut = {
      lokasi: "Contoh",
      opsi: [
        opsi("A", "Struktur rangka beton", 300_000_000),
        opsi("B", "Struktur baja ringan", 280_000_000, {
          material: "Baja ringan",
          gaya: "modern-minimalis",
          gaya_nama: "Modern minimalis",
          alasan: ["Lebih ringan"],
          kelebihan: ["Cepat dipasang"],
          risiko: ["Perlu perawatan"],
          data_hilang: ["Harga baja terkini"],
          tingkat_keyakinan: "rendah",
          alasan_keyakinan: "Harga belum disurvei",
        }),
        opsi("C", "Struktur beton pracetak", 350_000_000),
      ],
      skrining_pondasi: {
        status: "indikasi_awal",
        jenis_indikasi: null,
        dimensi_indikasi: null,
        alasan: [],
        asumsi: [],
        rujukan: [],
        data_hilang: [],
        keyakinan: "rendah",
      },
      rab_dasar: [],
      total_rab_dasar: 0,
      data_hilang_umum: [],
      disclaimer: "Perkiraan awal.",
      perkiraan_awal: true,
      label: "Rekomendasi awal",
    };

    const usulan = buildRecommendationSuggestions(hasil);
    expect(usulan).toHaveLength(2);

    expect(usulan[0].id).toBe("A-B");
    expect(usulan[0].sebelum.judul).toBe("Struktur rangka beton");
    expect(usulan[0].sebelum.kode).toBe("A");
    expect(usulan[0].sesudah.judul).toBe("Struktur baja ringan");
    expect(usulan[0].sesudah.kode).toBe("B");
    expect(usulan[0].selisihBiaya).toBe(-20_000_000);
    expect(usulan[0].arah).toBe("turun");
    expect(usulan[0].alasan).toEqual(["Lebih ringan"]);
    expect(usulan[0].keyakinan).toBe("rendah");
    expect(usulan[0].alasanKeyakinan).toBe("Harga belum disurvei");
    expect(usulan[0].dataHilang).toEqual(["Harga baja terkini"]);
    expect(usulan[0].sumber).toContain("Opsi B: Rangka beton bertulang");
    expect(usulan[0].sumber).toContain("Material: Baja ringan");
    expect(usulan[0].sumber).toContain("Gaya: Modern minimalis");

    expect(usulan[1].id).toBe("A-C");
    expect(usulan[1].selisihBiaya).toBe(50_000_000);
    expect(usulan[1].arah).toBe("naik");
  });

  it("mengembalikan daftar kosong bila hanya ada satu opsi atau tidak ada opsi", () => {
    const dasar = {
      lokasi: "Contoh",
      opsi: [opsi("A", "Tunggal", 100_000_000)],
      skrining_pondasi: {
        status: "indikasi_awal",
        jenis_indikasi: null,
        dimensi_indikasi: null,
        alasan: [],
        asumsi: [],
        rujukan: [],
        data_hilang: [],
        keyakinan: "rendah",
      },
      rab_dasar: [],
      total_rab_dasar: 0,
      data_hilang_umum: [],
      disclaimer: "Perkiraan awal.",
      perkiraan_awal: true,
      label: "Rekomendasi awal",
    } satisfies RecommendationOut;
    expect(buildRecommendationSuggestions(dasar)).toEqual([]);
    expect(buildRecommendationSuggestions({ ...dasar, opsi: [] })).toEqual([]);
  });
});

describe("buildAnalysisInsights", () => {
  it("menyusun temuan dari ringkasan analisis nyata", () => {
    const hasil: AnalysisOut = {
      model: { nodes: [], elements: [] },
      displacements: [],
      reactions: [],
      summary: {
        max_displacement: 0.00125,
        max_displacement_node: 7,
        top_node_tag: 7,
        top_ux: 0.00125,
        top_uy: -0.0005,
        top_uz: 0.0002,
        total_fx: 1000,
        total_fy: 12000,
        total_fz: 500,
        total_mx: 0,
        total_my: 0,
        total_mz: 0,
        node_count: 8,
        element_count: 12,
        story_count: 2,
        height: 7.2,
      },
      notes: ["Model elastis linier 3D."],
      elapsed_ms: 1.5,
      solver: "scipy",
      disclaimer: "Perkiraan awal.",
    };

    const temuan = buildAnalysisInsights(hasil);
    expect(temuan.length).toBeGreaterThanOrEqual(3);
    expect(temuan[0].id).toBe("analisis-perpindahan");
    expect(temuan[0].judul).toBe("Perpindahan maksimum");
    expect(temuan[0].isi).toContain("mm pada node 7");
    expect(temuan[0].highlightNode).toBe(7);
    expect(temuan[0].sumber).toContain("scipy");
    expect(temuan[1].judul).toBe("Reaksi dasar");
    expect(temuan[1].isi).toContain("12 kN");
    expect(temuan[2].judul).toBe("Model & waktu");
    expect(temuan[2].isi).toContain("8 node, 12 elemen, 2 lantai");
    expect(temuan[2].isi).toContain("tinggi 7,2 m");
  });
});

describe("buildRabInsights", () => {
  const hasil: RabOut = {
    lines: [
      {
        material: "semen",
        volume: 100,
        satuan: "sak",
        harga: 65_000,
        subtotal: 6_500_000,
        sumber: "Survei toko",
        wilayah: "Kota Contoh",
        tanggal: "2026-12-01",
        rumus: "volume x harga",
        asumsi: "harga toko",
      },
      {
        material: "besi",
        volume: 500,
        satuan: "kg",
        harga: 18_000,
        subtotal: 9_000_000,
        sumber: "Contoh",
        wilayah: "Contoh",
        tanggal: "2026-12-03",
        rumus: "volume x harga",
        asumsi: "harga contoh",
      },
    ],
    total: 15_500_000,
    disclaimer: "Perkiraan awal.",
    perkiraan_awal: true,
    label: "RAB perkiraan awal",
  };

  it("menyoroti total, material terbesar, dan harga contoh", () => {
    const temuan = buildRabInsights(hasil);
    expect(temuan.map((item) => item.id)).toEqual([
      "rab-total",
      "rab-terbesar",
      "rab-harga-contoh",
    ]);
    expect(temuan[0].isi).toBe("Rp15.500.000 dari 2 baris material.");
    expect(temuan[0].sumber).toBe("RAB perkiraan awal");
    expect(temuan[1].judul).toBe("besi mendominasi");
    expect(temuan[1].isi).toContain("Rp9.000.000");
    expect(temuan[1].isi).toContain("58,1% dari total");
    expect(temuan[1].sumber).toContain("Contoh");
    expect(temuan[1].highlight).toEqual({ kind: "rab", materials: ["besi"] });
    expect(temuan[2].tone).toBe("warn");
    expect(temuan[2].isi).toContain('1 dari 2 baris memakai wilayah "Contoh"');
    expect(temuan[2].highlight).toEqual({ kind: "rab", materials: ["besi"] });
  });

  it("mengembalikan daftar kosong bila belum ada baris RAB", () => {
    expect(buildRabInsights({ ...hasil, lines: [], total: 0 })).toEqual([]);
  });
});

describe("buildStudiKasusInsights", () => {
  const studi: StudiKasusOut = {
    id: 1,
    nama: "Rumah contoh",
    alamat: "Jl. Contoh",
    latitude: null,
    longitude: null,
    sumber_koordinat: null,
    panjang_m: 12,
    lebar_m: 10,
    arah_hadap: "selatan",
    kemiringan: "datar",
    riwayat_banjir: "",
    catatan: "",
    dibuat_pada: "2026-12-27",
    diperbarui_pada: "2026-12-27",
    ketentuan_lokal: {
      status: "perlu_verifikasi",
      catatan: "Periksa kembali ketentuan daerah.",
    },
  };

  it("menampilkan dimensi lahan, peringatan koordinat kosong, ketentuan lokal, dan tahap lanjutan", () => {
    const temuan = buildStudiKasusInsights(studi);
    expect(temuan[0].isi).toBe("12 m × 10 m = 120 m².");
    expect(temuan[0].highlight).toEqual({ kind: "lahan" });
    expect(temuan[1].tone).toBe("warn");
    expect(temuan[1].isi).toContain("Koordinat belum diisi");
    expect(temuan[1].highlight).toBeUndefined();
    expect(temuan[2].judul).toBe("Ketentuan lokal");
    expect(temuan[2].isi).toBe("Periksa kembali ketentuan daerah.");
    expect(temuan.at(-1)?.isi).toContain("belum tersambung");
  });

  it("menampilkan koordinat dan sumber bila terisi", () => {
    const temuan = buildStudiKasusInsights({
      ...studi,
      latitude: -6.2,
      longitude: 106.816666,
      sumber_koordinat: "GPS lapangan",
    });
    expect(temuan[1].tone).toBe("info");
    expect(temuan[1].isi).toContain("-6,2");
    expect(temuan[1].isi).toContain("106,816666");
    expect(temuan[1].isi).toContain("GPS lapangan");
    expect(temuan[1].highlight).toEqual({ kind: "peta" });
  });
});

describe("buildTimeline", () => {
  it("menandai tahap aktif, selesai, menunggu, dan belum tersedia", () => {
    const linimasa = buildTimeline("C", { selesai: ["A", "B"], belumTersedia: ["E"] });
    expect(linimasa.map((item) => item.kode)).toEqual(["A", "B", "C", "R", "D", "E"]);
    expect(linimasa.map((item) => item.status)).toEqual([
      "selesai",
      "selesai",
      "aktif",
      "menunggu",
      "menunggu",
      "belum_tersedia",
    ]);
    expect(linimasa[2].keterangan).toBe("sedang dikerjakan");
    expect(linimasa[5].keterangan).toBe("belum tersedia");
  });

  it("menandai tahap rekomendasi sebagai tahap tersendiri", () => {
    const linimasa = buildTimeline("R");
    const aktif = linimasa.filter((item) => item.status === "aktif");
    expect(aktif).toHaveLength(1);
    expect(aktif[0]).toMatchObject({ kode: "R", label: "Rekomendasi" });
  });

  it("untuk studi kasus hanya tahap A yang aktif dan tahap lanjutan belum tersedia", () => {
    const linimasa = buildTimeline("A", { belumTersedia: ["B", "C", "R", "D", "E"] });
    expect(linimasa[0].status).toBe("aktif");
    for (const item of linimasa.slice(1)) {
      expect(item.status).toBe("belum_tersedia");
    }
  });
});

describe("buildAnalysisProcess", () => {
  const hasil: AnalysisOut = {
    model: { nodes: [], elements: [] },
    displacements: [],
    reactions: [],
    summary: {
      max_displacement: 0.00125,
      max_displacement_node: 7,
      top_node_tag: 7,
      top_ux: 0.00125,
      top_uy: -0.0005,
      top_uz: 0.0002,
      total_fx: 1000,
      total_fy: 12000,
      total_fz: 500,
      total_mx: 0,
      total_my: 0,
      total_mz: 0,
      node_count: 8,
      element_count: 12,
      story_count: 2,
      height: 7.2,
    },
    notes: ["Model elastis linier 3D."],
    elapsed_ms: 1.5,
    solver: "scipy",
    disclaimer: "Perkiraan awal.",
  };

  it("mengikuti fase nyata: memuat model lalu menunggu respons solver", () => {
    const boot = buildAnalysisProcess({ phase: "boot", requestReady: false, result: null });
    expect(boot.map((step) => step.status)).toEqual(["aktif", "menunggu", "menunggu"]);
    expect(boot[0].detail).toContain("Memuat model contoh");

    const berjalan = buildAnalysisProcess({ phase: "running", requestReady: true, result: null });
    expect(berjalan.map((step) => step.status)).toEqual(["selesai", "aktif", "menunggu"]);
    expect(berjalan[1].detail).toContain("Menunggu respons solver");
  });

  it("menampilkan waktu dan ringkasan nyata setelah respons diterima", () => {
    const selesai = buildAnalysisProcess({ phase: "done", requestReady: true, result: hasil });
    expect(selesai.map((step) => step.status)).toEqual(["selesai", "selesai", "selesai"]);
    expect(selesai[1].detail).toContain("scipy");
    expect(selesai[1].detail).toContain("1,5 ms");
    expect(selesai[2].detail).toContain("8 node");
    expect(selesai[2].detail).toContain("node 7");
  });

  it("menandai kegagalan hanya pada langkah yang benar-benar gagal", () => {
    const gagal = buildAnalysisProcess({ phase: "error", requestReady: true, result: null });
    expect(gagal.map((step) => step.status)).toEqual(["selesai", "gagal", "menunggu"]);

    const gagalMuat = buildAnalysisProcess({ phase: "error", requestReady: false, result: null });
    expect(gagalMuat.map((step) => step.status)).toEqual(["gagal", "menunggu", "menunggu"]);

    const menganggur = buildAnalysisProcess({ phase: "idle", requestReady: true, result: null });
    expect(menganggur.map((step) => step.status)).toEqual(["selesai", "menunggu", "menunggu"]);
  });
});
