import { afterEach, describe, expect, it, vi } from "vitest";

import {
  describeApiError,
  getGayaArsitektur,
  getGayaDetail,
  getMaterialKatalog,
  getSumberGeologi,
  postRekomendasi,
  postSkriningGeologi,
} from "./api";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("describeApiError", () => {
  it("meneruskan pesan Error", () => {
    expect(describeApiError(new Error("Server mati"))).toBe("Server mati");
  });

  it("menjelaskan error tak dikenal", () => {
    expect(describeApiError("aneh")).toBeTruthy();
  });
});

describe("klien API geologi", () => {
  it("mengambil daftar sumber resmi", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify([]), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);

    await getSumberGeologi();

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/geologi/sumber",
      expect.objectContaining({ credentials: "include" }),
    );
  });

  it("mengirim skrining geologi sebagai POST JSON", async () => {
    const respons = {
      lokasi: "Semarang, Jawa Tengah",
      koordinat: null,
      kartu_bahaya: [],
      skrining_pondasi: {
        status: "data_tanah_kurang",
        jenis_indikasi: null,
        dimensi_indikasi: null,
        alasan: [],
        asumsi: [],
        rujukan: [],
        data_hilang: [],
        keyakinan: "rendah",
      },
      data_hilang: [],
      disclaimer: "perkiraan awal",
      perkiraan_awal: true,
      label: "perkiraan awal",
    };
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify(respons), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);

    const payload = {
      provinsi: "Jawa Tengah",
      kabupaten: "Semarang",
    };
    const hasil = await postSkriningGeologi(payload);

    expect(hasil.lokasi).toBe("Semarang, Jawa Tengah");
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/geologi/skrining",
      expect.objectContaining({
        method: "POST",
        credentials: "include",
        body: JSON.stringify(payload),
      }),
    );
  });
});

describe("klien API material dan arsitektur", () => {
  it("mengambil katalog material", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify([]), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);

    await getMaterialKatalog();

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/material/katalog",
      expect.objectContaining({ credentials: "include" }),
    );
  });

  it("mengambil galeri dan detail gaya dengan slug ter-encode", async () => {
    const fetchMock = vi.fn().mockImplementation(async () =>
      new Response(JSON.stringify({}), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);

    await getGayaArsitektur();
    await getGayaDetail("rumah joglo");

    expect(fetchMock).toHaveBeenNthCalledWith(
      1,
      "/api/arsitektur/gaya",
      expect.objectContaining({ credentials: "include" }),
    );
    expect(fetchMock).toHaveBeenNthCalledWith(
      2,
      "/api/arsitektur/gaya/rumah%20joglo",
      expect.objectContaining({ credentials: "include" }),
    );
  });

  it("meneruskan pesan detail 404 dari API", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ detail: "Gaya arsitektur tidak ditemukan." }), {
        status: 404,
        headers: { "Content-Type": "application/json" },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);

    await expect(getGayaDetail("gotik")).rejects.toThrow(
      "Gaya arsitektur tidak ditemukan.",
    );
  });
});

describe("klien API rekomendasi", () => {
  it("mengirim permintaan rekomendasi sebagai POST JSON", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ lokasi: "Semarang, Jawa Tengah", opsi: [] }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);

    const payload = {
      luas_m2: 100,
      jumlah_lantai: 1,
      provinsi: "Jawa Tengah",
      kabupaten: "Semarang",
    };
    const hasil = await postRekomendasi(payload);

    expect(hasil.lokasi).toBe("Semarang, Jawa Tengah");
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/rekomendasi",
      expect.objectContaining({
        method: "POST",
        credentials: "include",
        body: JSON.stringify(payload),
      }),
    );
  });
});
