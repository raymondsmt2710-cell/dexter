import { afterEach, describe, expect, it, vi } from "vitest";

import {
  attachKawasanUnit,
  attachZonaUnit,
  deleteKawasan,
  deleteKoneksi,
  deleteZona,
  detachKawasanUnit,
  detachZonaUnit,
  exportKawasan,
  getKawasan,
  getKawasanList,
  getKawasanPetaSvg,
  getKoneksiList,
  getZonaList,
  importKawasan,
  postKawasan,
  postKawasanUnit,
  postKoneksi,
  postZona,
  putKawasan,
  putZona,
} from "./api";

afterEach(() => {
  vi.unstubAllGlobals();
});

function jsonOk(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

function stubFetch(body: unknown = {}, status = 200) {
  const fetchMock = vi.fn().mockImplementation(async () => jsonOk(body, status));
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

const KAWASAN = {
  nama: "Sekolah Harapan",
  jenis: "sekolah" as const,
  alamat: "Jl. Pendidikan 1",
  provinsi: "Jawa Tengah",
  kabupaten: "Semarang",
  luas_tanah_m2: 2500,
  catatan: "",
};

const PROYEK = {
  nama: "Ruang Kelas A",
  fungsi: "publik",
  provinsi: "Jawa Tengah",
  kabupaten: "Semarang",
  luas_m2: 120,
  jumlah_lantai: 2,
  tinggi_lantai_m: 3.4,
  sistem_struktur: "rangka_beton",
  catatan: "",
};

describe("klien API kawasan", () => {
  it("membuat, membaca, mengubah, dan menghapus kawasan", async () => {
    const fetchMock = stubFetch({ id: 3 });
    await getKawasanList();
    expect(fetchMock).toHaveBeenNthCalledWith(
      1,
      "/api/kawasan",
      expect.objectContaining({ credentials: "include" }),
    );

    await postKawasan(KAWASAN);
    expect(fetchMock).toHaveBeenNthCalledWith(
      2,
      "/api/kawasan",
      expect.objectContaining({
        method: "POST",
        credentials: "include",
        body: JSON.stringify(KAWASAN),
      }),
    );

    await getKawasan(3);
    expect(fetchMock).toHaveBeenNthCalledWith(
      3,
      "/api/kawasan/3",
      expect.objectContaining({ credentials: "include" }),
    );

    await putKawasan(3, { ...KAWASAN, nama: "Sekolah Baru" });
    expect(fetchMock).toHaveBeenNthCalledWith(
      4,
      "/api/kawasan/3",
      expect.objectContaining({
        method: "PUT",
        body: JSON.stringify({ ...KAWASAN, nama: "Sekolah Baru" }),
      }),
    );

    const deleteMock = vi.fn().mockResolvedValue(new Response(null, { status: 204 }));
    vi.stubGlobal("fetch", deleteMock);
    await expect(deleteKawasan(3)).resolves.toBeUndefined();
    expect(deleteMock).toHaveBeenCalledWith(
      "/api/kawasan/3",
      expect.objectContaining({ method: "DELETE", credentials: "include" }),
    );
  });

  it("membuat unit kawasan, menempel, dan melepas proyek", async () => {
    const fetchMock = stubFetch({ id: 9 });
    await postKawasanUnit(3, PROYEK);
    expect(fetchMock).toHaveBeenNthCalledWith(
      1,
      "/api/kawasan/3/unit",
      expect.objectContaining({ method: "POST", body: JSON.stringify(PROYEK) }),
    );
    await attachKawasanUnit(3, 9);
    expect(fetchMock).toHaveBeenNthCalledWith(
      2,
      "/api/kawasan/3/unit/9",
      expect.objectContaining({ method: "POST" }),
    );
    const deleteMock = vi.fn().mockResolvedValue(new Response(null, { status: 204 }));
    vi.stubGlobal("fetch", deleteMock);
    await expect(detachKawasanUnit(3, 9)).resolves.toBeUndefined();
    expect(deleteMock).toHaveBeenCalledWith(
      "/api/kawasan/3/unit/9",
      expect.objectContaining({ method: "DELETE", credentials: "include" }),
    );
  });

  it("mengekspor, mengimpor, dan mengambil peta SVG", async () => {
    const fetchMock = stubFetch({ format: "dexter-kawasan", versi: 1 });
    await exportKawasan(3);
    expect(fetchMock).toHaveBeenNthCalledWith(
      1,
      "/api/kawasan/3/ekspor",
      expect.objectContaining({ credentials: "include" }),
    );
    const berkas = {
      format: "dexter-kawasan" as const,
      versi: 1,
      diekspor_pada: "2027-01-01T00:00:00Z",
      kawasan: KAWASAN,
      zona: [],
      koneksi: [],
      unit: [],
    };
    await importKawasan(berkas);
    expect(fetchMock).toHaveBeenNthCalledWith(
      2,
      "/api/kawasan/impor",
      expect.objectContaining({ method: "POST", body: JSON.stringify(berkas) }),
    );

    const svgFetch = vi.fn().mockResolvedValue(
      new Response("<svg></svg>", {
        status: 200,
        headers: { "Content-Type": "image/svg+xml" },
      }),
    );
    vi.stubGlobal("fetch", svgFetch);
    await expect(getKawasanPetaSvg(3)).resolves.toBe("<svg></svg>");
    expect(svgFetch).toHaveBeenCalledWith(
      "/api/kawasan/3/peta.svg",
      expect.objectContaining({ credentials: "include" }),
    );
  });
});

describe("klien API zona dan koneksi", () => {
  const ZONA = {
    nama: "Zona Kelas",
    jenis: "pendidikan" as const,
    luas_m2: 500,
    posisi_x: 20,
    posisi_y: 30,
    catatan: "",
  };

  it("mengelola zona kawasan", async () => {
    const fetchMock = stubFetch({ id: 5 });
    await getZonaList(3);
    expect(fetchMock).toHaveBeenNthCalledWith(
      1,
      "/api/kawasan/3/zona",
      expect.objectContaining({ credentials: "include" }),
    );
    await postZona(3, ZONA);
    expect(fetchMock).toHaveBeenNthCalledWith(
      2,
      "/api/kawasan/3/zona",
      expect.objectContaining({ method: "POST", body: JSON.stringify(ZONA) }),
    );
    await putZona(3, 5, { ...ZONA, nama: "Zona Baru" });
    expect(fetchMock).toHaveBeenNthCalledWith(
      3,
      "/api/kawasan/3/zona/5",
      expect.objectContaining({
        method: "PUT",
        body: JSON.stringify({ ...ZONA, nama: "Zona Baru" }),
      }),
    );
    await attachZonaUnit(3, 5, 9);
    expect(fetchMock).toHaveBeenNthCalledWith(
      4,
      "/api/kawasan/3/zona/5/unit/9",
      expect.objectContaining({ method: "POST" }),
    );
    await detachZonaUnit(3, 5, 9);
    expect(fetchMock).toHaveBeenNthCalledWith(
      5,
      "/api/kawasan/3/zona/5/unit/9",
      expect.objectContaining({ method: "DELETE" }),
    );

    const deleteMock = vi.fn().mockResolvedValue(new Response(null, { status: 204 }));
    vi.stubGlobal("fetch", deleteMock);
    await expect(deleteZona(3, 5)).resolves.toBeUndefined();
    expect(deleteMock).toHaveBeenCalledWith(
      "/api/kawasan/3/zona/5",
      expect.objectContaining({ method: "DELETE", credentials: "include" }),
    );
  });

  it("mengelola koneksi antarzona", async () => {
    const fetchMock = stubFetch({ id: 7 });
    await getKoneksiList(3);
    expect(fetchMock).toHaveBeenNthCalledWith(
      1,
      "/api/kawasan/3/koneksi",
      expect.objectContaining({ credentials: "include" }),
    );
    const koneksi = { zona_a: 1, zona_b: 2, jenis: "pedestrian" as const, catatan: "trotoar" };
    await postKoneksi(3, koneksi);
    expect(fetchMock).toHaveBeenNthCalledWith(
      2,
      "/api/kawasan/3/koneksi",
      expect.objectContaining({ method: "POST", body: JSON.stringify(koneksi) }),
    );

    const deleteMock = vi.fn().mockResolvedValue(new Response(null, { status: 204 }));
    vi.stubGlobal("fetch", deleteMock);
    await expect(deleteKoneksi(3, 7)).resolves.toBeUndefined();
    expect(deleteMock).toHaveBeenCalledWith(
      "/api/kawasan/3/koneksi/7",
      expect.objectContaining({ method: "DELETE", credentials: "include" }),
    );
  });
});
