import { describe, expect, it } from "vitest";

import { buildCommands, filterCommands } from "./commands";
import {
  bytesToBase64,
  formatDariNamaBerkas,
  MAX_IMPORT_BYTES,
  readImportFile,
} from "./fileImport";
import { cariGlosarium, GLOSSARY, glossaryById } from "./glossary";
import {
  applyPreferences,
  DEFAULT_PREFERENCES,
  parsePreferences,
  PREFERENCES_STORAGE_KEY,
} from "./preferences";
import { mapImportedPricesToRows, parseNumberList } from "./rabExtras";
import { emptyPriceRows } from "./rabForm";
import { batasGrafikTanah } from "./soilChart";
import type { SeriTanahOut } from "./types";

describe("preferensi tampilan", () => {
  it("mengembalikan bawaan untuk nilai kosong/rusak/asing", () => {
    expect(parsePreferences(null)).toEqual(DEFAULT_PREFERENCES);
    expect(parsePreferences("{bukan json")).toEqual(DEFAULT_PREFERENCES);
    expect(parsePreferences("null")).toEqual(DEFAULT_PREFERENCES);
    expect(
      parsePreferences(JSON.stringify({ textScale: "raksasa", highContrast: "ya" })),
    ).toEqual({
      textScale: "normal",
      highContrast: false,
      reduceMotion: false,
      learningMode: false,
    });
  });

  it("membaca preferensi valid", () => {
    expect(
      parsePreferences(
        JSON.stringify({
          textScale: "besar",
          highContrast: true,
          reduceMotion: true,
          learningMode: true,
        }),
      ),
    ).toEqual({
      textScale: "besar",
      highContrast: true,
      reduceMotion: true,
      learningMode: true,
    });
  });

  it("menerapkan atribut data-* dan kelas mode belajar pada elemen akar", () => {
    const attrs: Record<string, string> = {};
    const classes = new Set<string>();
    const root = {
      setAttribute: (name: string, value: string) => {
        attrs[name] = value;
      },
      classList: {
        toggle: (name: string, force?: boolean) => {
          if (force) {
            classes.add(name);
          } else {
            classes.delete(name);
          }
        },
      },
    } as unknown as HTMLElement;

    applyPreferences(
      {
        textScale: "sangat-besar",
        highContrast: true,
        reduceMotion: true,
        learningMode: true,
      },
      root,
    );
    expect(attrs["data-text-scale"]).toBe("sangat-besar");
    expect(attrs["data-contrast"]).toBe("tinggi");
    expect(attrs["data-reduce-motion"]).toBe("true");
    expect(classes.has("learning-mode")).toBe(true);

    applyPreferences(DEFAULT_PREFERENCES, root);
    expect(attrs["data-contrast"]).toBe("normal");
    expect(attrs["data-reduce-motion"]).toBe("false");
    expect(classes.has("learning-mode")).toBe(false);
  });

  it("memakai kunci penyimpanan yang stabil", () => {
    expect(PREFERENCES_STORAGE_KEY).toBe("dexter-preferences");
  });
});

describe("command palette", () => {
  it("memuat navigasi dan halaman baru tanpa id ganda", () => {
    const commands = buildCommands();
    const ids = commands.map((command) => command.id);
    expect(new Set(ids).size).toBe(ids.length);
    for (const path of ["/alur", "/glosarium", "/preferensi", "/analisis"]) {
      expect(commands.some((command) => command.to === path)).toBe(true);
    }
  });

  it("memfilter tanpa membedakan huruf besar/kecil dan semua kata harus cocok", () => {
    expect(filterCommands("")).toEqual(buildCommands());
    const glosarium = filterCommands("GLOSARIUM");
    expect(glosarium.some((command) => command.to === "/glosarium")).toBe(true);
    expect(glosarium.every((command) =>
      `${command.label} ${command.group} ${command.keywords.join(" ")} ${command.to}`
        .toLowerCase()
        .includes("glosarium"),
    )).toBe(true);
    const modeBelajar = filterCommands("mode belajar");
    expect(modeBelajar.some((command) => command.to === "/preferensi")).toBe(true);
    expect(filterCommands("tidak-ada-perintah-ini")).toEqual([]);
  });
});

describe("glosarium", () => {
  it("berisi istilah unik dan tautan terkait yang valid", () => {
    expect(GLOSSARY.length).toBeGreaterThanOrEqual(17);
    const ids = GLOSSARY.map((entry) => entry.id);
    expect(new Set(ids).size).toBe(ids.length);
    for (const entry of GLOSSARY) {
      expect(entry.istilah.trim().length).toBeGreaterThan(0);
      expect(entry.definisi.trim().length).toBeGreaterThan(0);
      for (const related of entry.terkait ?? []) {
        expect(glossaryById(related)).toBeDefined();
      }
    }
  });

  it("mencari berdasarkan istilah/definisi dengan semua kata cocok", () => {
    const hasil = cariGlosarium("eskalasi");
    expect(hasil.some((entry) => entry.id === "eskalasi")).toBe(true);
    expect(cariGlosarium("muka air tanah").some((entry) => entry.id === "muka-air-tanah")).toBe(
      true,
    );
    expect(cariGlosarium("   ")).toHaveLength(GLOSSARY.length);
    expect(cariGlosarium("katayangtidakada")).toEqual([]);
    expect(glossaryById("tidak-ada")).toBeUndefined();
  });
});

describe("pembaca berkas impor", () => {
  it("mengenali ekstensi csv/xlsx tanpa membedakan huruf besar", () => {
    expect(formatDariNamaBerkas("Harga.CSV")).toBe("csv");
    expect(formatDariNamaBerkas("tanah.xlsx")).toBe("xlsx");
    expect(formatDariNamaBerkas("harga.pdf")).toBeNull();
    expect(formatDariNamaBerkas("harga.csv.exe")).toBeNull();
  });

  it("mengodekan byte ke base64", () => {
    expect(bytesToBase64(new Uint8Array([72, 105]))).toBe("SGk=");
    expect(bytesToBase64(new Uint8Array([]))).toBe("");
  });

  it("membaca CSV sebagai teks dan XLSX sebagai base64", async () => {
    const csv = new File(["material,satuan\nbeton,m3"], "harga.csv");
    await expect(readImportFile(csv)).resolves.toEqual({
      format: "csv",
      teks: "material,satuan\nbeton,m3",
      nama_berkas: "harga.csv",
    });

    const xlsx = new File([new Uint8Array([80, 75, 3, 4])], "tanah.xlsx");
    const hasil = await readImportFile(xlsx);
    expect(hasil.format).toBe("xlsx");
    expect(hasil.xlsx_base64).toBe(bytesToBase64(new Uint8Array([80, 75, 3, 4])));
    expect(hasil.teks).toBeUndefined();
  });

  it("menolak ekstensi asing dan berkas lebih dari 2 MB", async () => {
    const pdf = new File(["x"], "harga.pdf");
    await expect(readImportFile(pdf)).rejects.toThrow(".csv atau .xlsx");
    const besar = { name: "harga.csv", size: MAX_IMPORT_BYTES + 1 } as File;
    await expect(readImportFile(besar)).rejects.toThrow("2 MB");
  });
});

describe("helper RAB", () => {
  it("memetakan harga impor ke baris material tanpa membedakan huruf besar", () => {
    const rows = emptyPriceRows();
    const hasil = mapImportedPricesToRows(rows, [
      {
        material: "BETON",
        satuan: "m3",
        wilayah: "Kota Semarang",
        harga: 1250000,
        sumber: "Survei toko A",
        tanggal: "2026-12-01",
      },
      {
        material: "kaca",
        satuan: "m2",
        wilayah: "Kota Semarang",
        harga: 200000,
        sumber: "Survei toko B",
        tanggal: "2026-12-02",
      },
    ]);
    expect(hasil.cocok).toEqual(["beton"]);
    expect(hasil.tidakCocok).toEqual(["kaca"]);
    const beton = hasil.rows.find((row) => row.material === "beton");
    expect(beton).toMatchObject({
      wilayah: "Kota Semarang",
      harga: "1250000",
      sumber: "Survei toko A",
      tanggal: "2026-12-01",
    });
    const besi = hasil.rows.find((row) => row.material === "besi");
    expect(besi?.harga).toBe("");
    expect(besi?.wilayah).toBe("");
  });

  it("mengurai daftar angka dan menolak masukan tidak valid", () => {
    expect(parseNumberList("0, 5, 10.5")).toEqual({ values: [0, 5, 10.5], error: null });
    expect(parseNumberList(" 0 , 10 ")).toEqual({ values: [0, 10], error: null });
    expect(parseNumberList("").error).toBeTruthy();
    expect(parseNumberList("10,-1").error).toContain("-1");
    expect(parseNumberList("abc").error).toBeTruthy();
    expect(parseNumberList("1,2,3,4,5,6,7,8,9,10,11").error).toBeTruthy();
  });
});

describe("batas grafik tanah", () => {
  const seri: SeriTanahOut[] = [
    {
      titik: "T1",
      jenis: "sondir",
      satuan: "kg/cm2",
      bacaan: [
        { kedalaman_m: 2, nilai: 30 },
        { kedalaman_m: 0.5, nilai: 12 },
      ],
    },
  ];

  it("menghitung batas dari data yang ada", () => {
    expect(batasGrafikTanah(seri)).toEqual({
      kedalamanMaks: 2,
      nilaiMin: 0,
      nilaiMaks: 30,
    });
  });

  it("memberi batas aman untuk data kosong atau nol", () => {
    expect(batasGrafikTanah([])).toEqual({
      kedalamanMaks: 1,
      nilaiMin: 0,
      nilaiMaks: 1,
    });
    expect(
      batasGrafikTanah([
        { titik: "T1", jenis: "spt", satuan: "pukulan", bacaan: [{ kedalaman_m: 0, nilai: 0 }] },
      ]),
    ).toEqual({ kedalamanMaks: 1, nilaiMin: 0, nilaiMaks: 1 });
  });
});
