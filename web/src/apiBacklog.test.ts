import { afterEach, describe, expect, it, vi } from "vitest";

import {
  createShareLink,
  deleteShareLink,
  exportProject,
  getAnalysisJob,
  getHargaHistory,
  getHargaHistoryDetail,
  getProjectSummary,
  getProjectWorkspace,
  getPublicShare,
  getShareLinks,
  getWorkspaceRevisions,
  importProject,
  postAnalysisJob,
  postAssistantGuardrail,
  postAssistantTanya,
  postImportHarga,
  postImportTanah,
  postPrecheck,
  postRab,
  postRabSensitivitas,
  postRabSkenario,
  putProjectWorkspace,
  restoreWorkspaceRevision,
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

describe("klien API RAB lanjutan", () => {
  it("mengirim asumsi rentang dan eskalasi ke /api/rab", async () => {
    const fetchMock = stubFetch({ lines: [], total: 0 });
    const payload = {
      luas_m2: 100,
      jumlah_lantai: 1,
      variasi_persen: 10,
      tanggal_rencana: "2027-06-01",
      eskalasi_tahunan_persen: 5,
    };
    await postRab(payload);
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/rab",
      expect.objectContaining({
        method: "POST",
        credentials: "include",
        body: JSON.stringify(payload),
      }),
    );
  });

  it("mengirim skenario dan sensitivitas ke endpoint masing-masing", async () => {
    const fetchMock = stubFetch({ skenario: [] });
    const skenario = {
      luas_m2: 100,
      jumlah_lantai: 1,
      skenario: [{ nama: "Dasar", variasi_persen: 10 }],
    };
    await postRabSkenario(skenario);
    expect(fetchMock).toHaveBeenNthCalledWith(
      1,
      "/api/rab/skenario",
      expect.objectContaining({ method: "POST", body: JSON.stringify(skenario) }),
    );

    const sensitivitas = {
      luas_m2: 100,
      jumlah_lantai: 1,
      variasi_persen_list: [0, 10],
      eskalasi_tahunan_persen_list: [0, 5],
    };
    await postRabSensitivitas(sensitivitas);
    expect(fetchMock).toHaveBeenNthCalledWith(
      2,
      "/api/rab/sensitivitas",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify(sensitivitas),
      }),
    );
  });

  it("mengimpor harga dan membaca riwayat", async () => {
    const fetchMock = stubFetch({ harga: [] });
    const payload = { format: "csv" as const, teks: "a,b\n1,2", nama_berkas: "harga.csv" };
    await postImportHarga(payload);
    expect(fetchMock).toHaveBeenNthCalledWith(
      1,
      "/api/harga/impor",
      expect.objectContaining({ method: "POST", body: JSON.stringify(payload) }),
    );

    await getHargaHistory();
    expect(fetchMock).toHaveBeenNthCalledWith(
      2,
      "/api/harga/riwayat",
      expect.objectContaining({ credentials: "include" }),
    );

    await getHargaHistoryDetail(7);
    expect(fetchMock).toHaveBeenNthCalledWith(
      3,
      "/api/harga/riwayat/7",
      expect.objectContaining({ credentials: "include" }),
    );
  });
});

describe("klien API cek awal, tanah, asisten, antrean", () => {
  const precheck = {
    n_bays_x: 2,
    n_bays_z: 2,
    n_stories: 2,
    bay_width_x: 4,
    bay_width_z: 4,
    story_height: 3.2,
    gravity_per_floor_node: 100000,
    lateral_top: 50000,
    lateral_direction: "X" as const,
    support_type: "fixed" as const,
  };

  it("mengirim precheck dan impor tanah", async () => {
    const fetchMock = stubFetch({});
    await postPrecheck(precheck);
    expect(fetchMock).toHaveBeenNthCalledWith(
      1,
      "/api/analisis/precheck",
      expect.objectContaining({ method: "POST", body: JSON.stringify(precheck) }),
    );
    const tanah = { format: "csv" as const, teks: "titik,jenis\nT1,sondir" };
    await postImportTanah(tanah);
    expect(fetchMock).toHaveBeenNthCalledWith(
      2,
      "/api/tanah/impor",
      expect.objectContaining({ method: "POST", body: JSON.stringify(tanah) }),
    );
  });

  it("mengirim pertanyaan asisten dan memeriksa guardrail draf", async () => {
    const fetchMock = stubFetch({ jawaban: "x" });
    await postAssistantTanya({ pertanyaan: "apa itu eskalasi harga?" });
    expect(fetchMock).toHaveBeenNthCalledWith(
      1,
      "/api/asisten/tanya",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ pertanyaan: "apa itu eskalasi harga?" }),
      }),
    );
    await postAssistantGuardrail({ teks: "Draf bebas." });
    expect(fetchMock).toHaveBeenNthCalledWith(
      2,
      "/api/asisten/guardrail",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ teks: "Draf bebas." }),
      }),
    );
  });

  it("mengirim pekerjaan analisis dan membaca status dengan id ter-encode", async () => {
    const fetchMock = stubFetch({ id: "job-1" });
    await postAnalysisJob(precheck as never);
    expect(fetchMock).toHaveBeenNthCalledWith(
      1,
      "/api/pekerjaan/analisis",
      expect.objectContaining({ method: "POST", body: JSON.stringify(precheck) }),
    );
    await getAnalysisJob("job 1/aneh");
    expect(fetchMock).toHaveBeenNthCalledWith(
      2,
      "/api/pekerjaan/job%201%2Faneh",
      expect.objectContaining({ credentials: "include" }),
    );
  });
});

describe("klien API ruang kerja, berbagi, ekspor", () => {
  it("membaca dan menyimpan ruang kerja, revisi, serta memulihkan revisi", async () => {
    const fetchMock = stubFetch({});
    await getProjectWorkspace("12");
    expect(fetchMock).toHaveBeenNthCalledWith(
      1,
      "/api/proyek/12/ruang-kerja",
      expect.objectContaining({ credentials: "include" }),
    );
    const payload = {
      decisions: [],
      timeline: [],
      parameters: { a: 1 },
      catatan: "catatan",
    };
    await putProjectWorkspace(12, payload);
    expect(fetchMock).toHaveBeenNthCalledWith(
      2,
      "/api/proyek/12/ruang-kerja",
      expect.objectContaining({ method: "PUT", body: JSON.stringify(payload) }),
    );
    await getWorkspaceRevisions(12);
    expect(fetchMock).toHaveBeenNthCalledWith(
      3,
      "/api/proyek/12/ruang-kerja/revisi",
      expect.objectContaining({ credentials: "include" }),
    );
    await restoreWorkspaceRevision(12, 2);
    expect(fetchMock).toHaveBeenNthCalledWith(
      4,
      "/api/proyek/12/ruang-kerja/revisi/2/pulihkan",
      expect.objectContaining({ method: "POST" }),
    );
  });

  it("membuat, membaca, dan mencabut tautan berbagi", async () => {
    const fetchMock = stubFetch({ id: 4, tautan: "/bagikan/tok" });
    await createShareLink(12);
    expect(fetchMock).toHaveBeenNthCalledWith(
      1,
      "/api/proyek/12/bagikan",
      expect.objectContaining({ method: "POST" }),
    );
    await getShareLinks(12);
    expect(fetchMock).toHaveBeenNthCalledWith(
      2,
      "/api/proyek/12/bagikan",
      expect.objectContaining({ credentials: "include" }),
    );
    await getPublicShare("tok en");
    expect(fetchMock).toHaveBeenNthCalledWith(
      3,
      "/api/bagikan/tok%20en",
      expect.objectContaining({ credentials: "include" }),
    );

    const deleteMock = vi
      .fn()
      .mockResolvedValue(new Response(null, { status: 204 }));
    vi.stubGlobal("fetch", deleteMock);
    await expect(deleteShareLink(12, 4)).resolves.toBeUndefined();
    expect(deleteMock).toHaveBeenCalledWith(
      "/api/proyek/12/bagikan/4",
      expect.objectContaining({ method: "DELETE", credentials: "include" }),
    );
  });

  it("membaca ringkasan, ekspor, dan impor proyek", async () => {
    const fetchMock = stubFetch({ id: 9 });
    await getProjectSummary(12);
    expect(fetchMock).toHaveBeenNthCalledWith(
      1,
      "/api/proyek/12/ringkasan",
      expect.objectContaining({ credentials: "include" }),
    );
    await exportProject(12);
    expect(fetchMock).toHaveBeenNthCalledWith(
      2,
      "/api/proyek/12/ekspor",
      expect.objectContaining({ credentials: "include" }),
    );
    const impor = {
      format: "dexter-proyek" as const,
      versi: 1 as const,
      proyek: { nama: "Rumah" },
      ruang_kerja: null,
    };
    await importProject(impor as never);
    expect(fetchMock).toHaveBeenNthCalledWith(
      3,
      "/api/proyek/impor",
      expect.objectContaining({ method: "POST", body: JSON.stringify(impor) }),
    );
  });
});
