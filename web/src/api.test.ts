import { afterEach, describe, expect, it, vi } from "vitest";

import {
  deleteStudiKasus,
  describeApiError,
  getGayaArsitektur,
  getGayaDetail,
  getMaterialKatalog,
  getStudiKasus,
  getStudiKasusList,
  getSumberGeologi,
  patchStudiKasus,
  postRekomendasi,
  postSkriningGeologi,
  postStudiKasus,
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

describe("klien API studi kasus", () => {
  const jsonOk = (body: unknown) =>
    new Response(JSON.stringify(body), {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });

  it("mengambil daftar studi kasus", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonOk([]));
    vi.stubGlobal("fetch", fetchMock);

    await getStudiKasusList();

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/studikasus",
      expect.objectContaining({ credentials: "include" }),
    );
  });

  it("mengambil detail studi kasus", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonOk({ id: 5 }));
    vi.stubGlobal("fetch", fetchMock);

    await getStudiKasus(5);

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/studikasus/5",
      expect.objectContaining({ credentials: "include" }),
    );
  });

  it("mengirim studi kasus baru sebagai POST JSON", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ id: 1 }), {
        status: 201,
        headers: { "Content-Type": "application/json" },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);

    const payload = {
      nama: "Rumah Budi",
      alamat: "Medan",
      panjang_m: 15,
      lebar_m: 10,
      arah_hadap: "utara",
      kemiringan: "datar",
    };
    await postStudiKasus(payload);

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/studikasus",
      expect.objectContaining({
        method: "POST",
        credentials: "include",
        body: JSON.stringify(payload),
      }),
    );
  });

  it("mengirim PATCH JSON untuk perubahan studi kasus", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonOk({ id: 5 }));
    vi.stubGlobal("fetch", fetchMock);

    await patchStudiKasus(5, { nama: "Baru", latitude: null, longitude: null });

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/studikasus/5",
      expect.objectContaining({
        method: "PATCH",
        credentials: "include",
        body: JSON.stringify({ nama: "Baru", latitude: null, longitude: null }),
      }),
    );
  });

  it("menghapus studi kasus dengan DELETE tanpa membaca body 204", async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(null, { status: 204 }));
    vi.stubGlobal("fetch", fetchMock);

    await expect(deleteStudiKasus(5)).resolves.toBeUndefined();
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/studikasus/5",
      expect.objectContaining({ method: "DELETE", credentials: "include" }),
    );
  });

  it("meneruskan pesan detail 404 dari API studi kasus", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ detail: "Studi kasus tidak ditemukan." }), {
        status: 404,
        headers: { "Content-Type": "application/json" },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);

    await expect(getStudiKasus(9)).rejects.toThrow("Studi kasus tidak ditemukan.");
  });
});
