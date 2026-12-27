import { describe, expect, it } from "vitest";

import {
  NAV_GROUPS,
  groupAktif,
  isNavLinkActive,
  semuaTautanNavigasi,
} from "./navigation";

describe("navigasi Dexter", () => {
  it("memiliki tiga grup menu dengan tautan yang benar", () => {
    expect(NAV_GROUPS.map((g) => g.label)).toEqual(["Rencana", "Hitung", "Belajar"]);
    const byGroup = Object.fromEntries(
      NAV_GROUPS.map((g) => [g.label, g.items.map((i) => i.to)]),
    );
    expect(byGroup.Rencana).toEqual([
      "/studi-kasus",
      "/proyek",
      "/tanah",
      "/material",
      "/gaya",
      "/rekomendasi",
    ]);
    expect(byGroup.Hitung).toEqual(["/kalkulator", "/estimasi", "/rab", "/laporan"]);
    expect(byGroup.Belajar).toEqual(["/panduan", "/standar", "/konsultasi", "/tentang"]);
  });

  it("semua tautan unik dan Beranda terpisah", () => {
    const semua = semuaTautanNavigasi().map((i) => i.to);
    expect(new Set(semua).size).toBe(semua.length);
    expect(semua).toContain("/");
    expect(semua).not.toContain("/analisis");
  });

  it("isNavLinkActive menandai halaman dan sub-rute", () => {
    expect(isNavLinkActive("/", "/")).toBe(true);
    expect(isNavLinkActive("/tanah", "/tanah")).toBe(true);
    expect(isNavLinkActive("/gaya/joglo", "/gaya")).toBe(true);
    expect(isNavLinkActive("/gaya", "/material")).toBe(false);
    expect(isNavLinkActive("/", "/proyek")).toBe(false);
    expect(isNavLinkActive("/gaya-lain", "/gaya")).toBe(false);
  });

  it("groupAktif menentukan grup dari pathname", () => {
    expect(groupAktif("/studi-kasus")).toBe("rencana");
    expect(groupAktif("/studi-kasus/3")).toBe("rencana");
    expect(groupAktif("/gaya/joglo")).toBe("rencana");
    expect(groupAktif("/laporan")).toBe("hitung");
    expect(groupAktif("/panduan/pondasi")).toBe("belajar");
    expect(groupAktif("/")).toBeNull();
    expect(groupAktif("/masuk")).toBeNull();
  });
});
