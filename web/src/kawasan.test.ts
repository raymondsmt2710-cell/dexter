import { describe, expect, it } from "vitest";

import {
  JENIS_KAWASAN,
  JENIS_KONEKSI,
  JENIS_ZONA,
  labelJenisKawasan,
  labelJenisKoneksi,
  labelJenisZona,
  validateKawasanForm,
  validateZonaForm,
} from "./kawasan";
import type { KawasanIn, ZonaIn } from "./types";

describe("daftar jenis kawasan dan zona", () => {
  it("menyediakan empat jenis kawasan, enam jenis zona, empat jenis koneksi", () => {
    expect(JENIS_KAWASAN.map((item) => item.nilai)).toEqual([
      "sekolah",
      "perumahan",
      "campuran",
      "lainnya",
    ]);
    expect(JENIS_ZONA.map((item) => item.nilai)).toEqual([
      "pendidikan",
      "permukiman",
      "komersial",
      "pelayanan",
      "rekreasi",
      "infrastruktur",
    ]);
    expect(JENIS_KONEKSI.map((item) => item.nilai)).toEqual([
      "jalan_utama",
      "jalan_lingkungan",
      "pedestrian",
      "jalur_hijau",
    ]);
  });

  it("memberi label bahasa Indonesia dan fallback ke nilai asli", () => {
    expect(labelJenisKawasan("sekolah")).toBe("Sekolah / pendidikan");
    expect(labelJenisKawasan("lainnya")).toBe("Lainnya");
    expect(labelJenisKawasan("tidak-dikenal")).toBe("tidak-dikenal");
    expect(labelJenisZona("pendidikan")).toBe("Pendidikan");
    expect(labelJenisZona("permukiman")).toBe("Permukiman");
    expect(labelJenisZona("komersial")).toBe("Komersial");
    expect(labelJenisZona("pelayanan")).toBe("Pelayanan");
    expect(labelJenisZona("rekreasi")).toBe("Rekreasi");
    expect(labelJenisZona("infrastruktur")).toBe("Infrastruktur");
    expect(labelJenisZona("entah")).toBe("entah");
    expect(labelJenisKoneksi("jalan_utama")).toBe("Jalan utama");
    expect(labelJenisKoneksi("jalan_lingkungan")).toBe("Jalan lingkungan");
    expect(labelJenisKoneksi("pedestrian")).toBe("Pedestrian");
    expect(labelJenisKoneksi("jalur_hijau")).toBe("Jalur hijau");
    expect(labelJenisKoneksi("entah")).toBe("entah");
  });
});

describe("validateKawasanForm", () => {
  const dasar: KawasanIn = {
    nama: "Sekolah Harapan",
    jenis: "sekolah",
    alamat: "Jl. Pendidikan 1",
    provinsi: "Jawa Tengah",
    kabupaten: "Semarang",
    luas_tanah_m2: 2500,
    catatan: "",
  };

  it("menerima data lengkap dan luas tanah kosong", () => {
    expect(validateKawasanForm(dasar).valid).toBe(true);
    expect(validateKawasanForm({ ...dasar, luas_tanah_m2: null }).valid).toBe(true);
  });

  it("menolak field wajib kosong dan jenis tidak dikenal", () => {
    const hasil = validateKawasanForm({
      ...dasar,
      nama: "   ",
      jenis: "kota" as KawasanIn["jenis"],
      provinsi: "",
      kabupaten: " ",
    });
    expect(hasil.valid).toBe(false);
    expect(hasil.errors.nama).toBeTruthy();
    expect(hasil.errors.jenis).toBeTruthy();
    expect(hasil.errors.provinsi).toBeTruthy();
    expect(hasil.errors.kabupaten).toBeTruthy();
  });

  it("menolak luas tanah nol, negatif, dan tak hingga", () => {
    expect(validateKawasanForm({ ...dasar, luas_tanah_m2: 0 }).errors.luas_tanah_m2).toBeTruthy();
    expect(validateKawasanForm({ ...dasar, luas_tanah_m2: -5 }).errors.luas_tanah_m2).toBeTruthy();
    expect(
      validateKawasanForm({ ...dasar, luas_tanah_m2: Number.POSITIVE_INFINITY }).errors
        .luas_tanah_m2,
    ).toBeTruthy();
  });
});

describe("validateZonaForm", () => {
  const dasar: ZonaIn = {
    nama: "Zona Kelas",
    jenis: "pendidikan",
    luas_m2: 500,
    posisi_x: 20,
    posisi_y: 30,
    catatan: "",
  };

  it("menerima data valid dan field opsional kosong", () => {
    expect(validateZonaForm(dasar).valid).toBe(true);
    expect(
      validateZonaForm({ ...dasar, luas_m2: null, posisi_x: null, posisi_y: null }).valid,
    ).toBe(true);
  });

  it("menolak nama kosong dan jenis zona tidak dikenal", () => {
    const hasil = validateZonaForm({
      ...dasar,
      nama: "",
      jenis: "industri" as ZonaIn["jenis"],
    });
    expect(hasil.valid).toBe(false);
    expect(hasil.errors.nama).toBeTruthy();
    expect(hasil.errors.jenis).toBeTruthy();
  });

  it("menolak luas tidak positif dan posisi di luar 0-100", () => {
    const luas = validateZonaForm({ ...dasar, luas_m2: -1 });
    expect(luas.errors.luas_m2).toBeTruthy();
    const posisi = validateZonaForm({ ...dasar, posisi_x: 101, posisi_y: -0.5 });
    expect(posisi.errors.posisi_x).toBeTruthy();
    expect(posisi.errors.posisi_y).toBeTruthy();
    const nan = validateZonaForm({ ...dasar, posisi_x: Number.NaN, luas_m2: Number.NaN });
    expect(nan.errors.posisi_x).toBeTruthy();
    expect(nan.errors.luas_m2).toBeTruthy();
  });
});
