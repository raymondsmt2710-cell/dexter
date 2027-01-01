/** Klien HTTP tipis untuk API StructCollapse AI. */

import type {
  AnalysisOut,
  AnalyzeRequest,
  ArchitectureStyleOut,
  BagikanPublikOut,
  BatchHargaDetailOut,
  BatchHargaOut,
  EstimateOut,
  GeotechScreeningIn,
  GeotechScreeningOut,
  GuardrailIn,
  GuardrailOut,
  GuideOut,
  GuideSummaryOut,
  HealthOut,
  ImporHargaIn,
  ImporHargaOut,
  ImporTanahIn,
  ImporTanahOut,
  JobOut,
  KalkulatorIn,
  KawasanEksporOut,
  KawasanImporIn,
  KawasanIn,
  KawasanOut,
  KawasanSummaryOut,
  KoneksiIn,
  KoneksiOut,
  MaterialOut,
  MeOut,
  PrecheckIn,
  PrecheckOut,
  PriceIn,
  ProjectIn,
  ProjectOut,
  ProjectSummaryOut,
  ProyekEksporOut,
  ProyekImporIn,
  RabOut,
  RabSensitivitasIn,
  RabSensitivitasOut,
  RabSkenarioIn,
  RabSkenarioOut,
  RecommendationIn,
  RecommendationOut,
  RevisiRuangKerjaOut,
  RingkasanOut,
  RuangKerjaIn,
  RuangKerjaOut,
  SourceOut,
  StandardOut,
  StudiKasusIn,
  StudiKasusOut,
  StudiKasusPatchIn,
  StudiKasusSummaryOut,
  TanyaIn,
  TanyaOut,
  TautanBagikanOut,
  UserOut,
  ZonaIn,
  ZonaOut,
} from "./types";

const API_BASE = import.meta.env.VITE_API_BASE ?? "";

/** Bangun URL absolut API (untuk tautan unduhan langsung). */
export function apiUrl(path: string): string {
  return `${API_BASE}${path}`;
}

/**
 * Ubah error apa pun menjadi pesan berbahasa Indonesia yang bisa ditampilkan.
 *
 * Bila `error` adalah `Error`, pesannya diteruskan. Selain itu, kembalikan
 * pesan umum agar UI tidak pernah menampilkan "undefined" atau objek mentah.
 */
export function describeApiError(error: unknown): string {
  if (error instanceof Error && error.message) {
    return error.message;
  }
  return "Terjadi kesalahan. Periksa koneksi ke server lalu coba lagi.";
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
  });

  if (!response.ok) {
    let message = `Permintaan gagal (HTTP ${response.status}).`;
    try {
      const body = (await response.json()) as { detail?: unknown };
      if (typeof body.detail === "string") {
        message = body.detail;
      } else if (body.detail !== undefined) {
        message = JSON.stringify(body.detail);
      }
    } catch {
      // Respons bukan JSON; pakai pesan status di atas.
    }
    throw new Error(message);
  }

  return (await response.json()) as T;
}

async function requestVoid(path: string, init?: RequestInit): Promise<void> {
  const response = await fetch(`${API_BASE}${path}`, {
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
  });

  if (!response.ok) {
    let message = `Permintaan gagal (HTTP ${response.status}).`;
    try {
      const body = (await response.json()) as { detail?: unknown };
      if (typeof body.detail === "string") {
        message = body.detail;
      }
    } catch {
      // Respons bukan JSON; pakai pesan status di atas.
    }
    throw new Error(message);
  }
}

export function getHealth(): Promise<HealthOut> {
  return requestJson<HealthOut>("/api/health");
}

export function getDemo(): Promise<AnalyzeRequest> {
  return requestJson<AnalyzeRequest>("/api/demo");
}

export function runAnalysis(request: AnalyzeRequest): Promise<AnalysisOut> {
  return requestJson<AnalysisOut>("/api/analyze", {
    method: "POST",
    body: JSON.stringify(request),
  });
}

export function getStandards(): Promise<StandardOut[]> {
  return requestJson<StandardOut[]>("/api/standar");
}

export function getGuide(): Promise<GuideSummaryOut[]> {
  return requestJson<GuideSummaryOut[]>("/api/panduan");
}

export function getGuideArticle(slug: string): Promise<GuideOut> {
  return requestJson<GuideOut>(`/api/panduan/${encodeURIComponent(slug)}`);
}

export function postProject(payload: ProjectIn): Promise<ProjectOut> {
  return requestJson<ProjectOut>("/api/proyek", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getProject(id: number | string): Promise<ProjectOut> {
  return requestJson<ProjectOut>(`/api/proyek/${encodeURIComponent(String(id))}`);
}

export function postEstimate(payload: {
  luas_m2: number;
  jumlah_lantai: number;
}): Promise<EstimateOut> {
  return requestJson<EstimateOut>("/api/estimasi", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getMe(): Promise<MeOut> {
  return requestJson<MeOut>("/api/auth/saya");
}

export function registerAccount(payload: {
  email: string;
  nama: string;
  password: string;
}): Promise<UserOut> {
  return requestJson<UserOut>("/api/auth/daftar", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function loginAccount(payload: { email: string; password: string }): Promise<UserOut> {
  return requestJson<UserOut>("/api/auth/masuk", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function logoutAccount(): Promise<{ ok: boolean }> {
  return requestJson<{ ok: boolean }>("/api/auth/keluar", { method: "POST" });
}

export function getProjects(): Promise<ProjectSummaryOut[]> {
  return requestJson<ProjectSummaryOut[]>("/api/proyek");
}

export function postCalculator(payload: KalkulatorIn): Promise<EstimateOut> {
  return requestJson<EstimateOut>("/api/kalkulator", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function postRab(payload: {
  luas_m2: number;
  jumlah_lantai: number;
  prices?: PriceIn[];
  variasi_persen?: number;
  tanggal_rencana?: string | null;
  eskalasi_tahunan_persen?: number;
}): Promise<RabOut> {
  return requestJson<RabOut>("/api/rab", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function postRabSkenario(payload: RabSkenarioIn): Promise<RabSkenarioOut> {
  return requestJson<RabSkenarioOut>("/api/rab/skenario", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function postRabSensitivitas(
  payload: RabSensitivitasIn,
): Promise<RabSensitivitasOut> {
  return requestJson<RabSensitivitasOut>("/api/rab/sensitivitas", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getSumberGeologi(): Promise<SourceOut[]> {
  return requestJson<SourceOut[]>("/api/geologi/sumber");
}

export function postSkriningGeologi(
  payload: GeotechScreeningIn,
): Promise<GeotechScreeningOut> {
  return requestJson<GeotechScreeningOut>("/api/geologi/skrining", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getMaterialKatalog(): Promise<MaterialOut[]> {
  return requestJson<MaterialOut[]>("/api/material/katalog");
}

export function getGayaArsitektur(): Promise<ArchitectureStyleOut[]> {
  return requestJson<ArchitectureStyleOut[]>("/api/arsitektur/gaya");
}

export function getGayaDetail(slug: string): Promise<ArchitectureStyleOut> {
  return requestJson<ArchitectureStyleOut>(
    `/api/arsitektur/gaya/${encodeURIComponent(slug)}`,
  );
}

export function postRekomendasi(
  payload: RecommendationIn,
): Promise<RecommendationOut> {
  return requestJson<RecommendationOut>("/api/rekomendasi", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getStudiKasusList(): Promise<StudiKasusSummaryOut[]> {
  return requestJson<StudiKasusSummaryOut[]>("/api/studikasus");
}

export function getStudiKasus(id: number | string): Promise<StudiKasusOut> {
  return requestJson<StudiKasusOut>(`/api/studikasus/${id}`);
}

export function postStudiKasus(payload: StudiKasusIn): Promise<StudiKasusOut> {
  return requestJson<StudiKasusOut>("/api/studikasus", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function patchStudiKasus(
  id: number | string,
  payload: StudiKasusPatchIn,
): Promise<StudiKasusOut> {
  return requestJson<StudiKasusOut>(`/api/studikasus/${id}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function deleteStudiKasus(id: number | string): Promise<void> {
  return requestVoid(`/api/studikasus/${id}`, { method: "DELETE" });
}

/* -------------------------------------------------------------------------
   Ruang kerja proyek, revisi, berbagi, ekspor/impor
   ------------------------------------------------------------------------- */

export function getProjectWorkspace(projectId: number | string): Promise<RuangKerjaOut> {
  return requestJson<RuangKerjaOut>(
    `/api/proyek/${encodeURIComponent(String(projectId))}/ruang-kerja`,
  );
}

export function putProjectWorkspace(
  projectId: number | string,
  payload: RuangKerjaIn,
): Promise<RuangKerjaOut> {
  return requestJson<RuangKerjaOut>(
    `/api/proyek/${encodeURIComponent(String(projectId))}/ruang-kerja`,
    {
      method: "PUT",
      body: JSON.stringify(payload),
    },
  );
}

export function getWorkspaceRevisions(
  projectId: number | string,
): Promise<RevisiRuangKerjaOut[]> {
  return requestJson<RevisiRuangKerjaOut[]>(
    `/api/proyek/${encodeURIComponent(String(projectId))}/ruang-kerja/revisi`,
  );
}

export function restoreWorkspaceRevision(
  projectId: number | string,
  nomor: number,
): Promise<RuangKerjaOut> {
  return requestJson<RuangKerjaOut>(
    `/api/proyek/${encodeURIComponent(String(projectId))}/ruang-kerja/revisi/${nomor}/pulihkan`,
    { method: "POST" },
  );
}

export function createShareLink(projectId: number | string): Promise<TautanBagikanOut> {
  return requestJson<TautanBagikanOut>(
    `/api/proyek/${encodeURIComponent(String(projectId))}/bagikan`,
    { method: "POST" },
  );
}

export function getShareLinks(projectId: number | string): Promise<TautanBagikanOut[]> {
  return requestJson<TautanBagikanOut[]>(
    `/api/proyek/${encodeURIComponent(String(projectId))}/bagikan`,
  );
}

export function deleteShareLink(
  projectId: number | string,
  shareId: number,
): Promise<void> {
  return requestVoid(
    `/api/proyek/${encodeURIComponent(String(projectId))}/bagikan/${shareId}`,
    { method: "DELETE" },
  );
}

export function getPublicShare(token: string): Promise<BagikanPublikOut> {
  return requestJson<BagikanPublikOut>(`/api/bagikan/${encodeURIComponent(token)}`);
}

export function getProjectSummary(projectId: number | string): Promise<RingkasanOut> {
  return requestJson<RingkasanOut>(
    `/api/proyek/${encodeURIComponent(String(projectId))}/ringkasan`,
  );
}

export function exportProject(projectId: number | string): Promise<ProyekEksporOut> {
  return requestJson<ProyekEksporOut>(
    `/api/proyek/${encodeURIComponent(String(projectId))}/ekspor`,
  );
}

export function importProject(payload: ProyekImporIn): Promise<ProjectOut> {
  return requestJson<ProjectOut>("/api/proyek/impor", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/* -------------------------------------------------------------------------
   Impor harga, cek awal SNI, impor tanah, asisten, antrean
   ------------------------------------------------------------------------- */

export function postImportHarga(payload: ImporHargaIn): Promise<ImporHargaOut> {
  return requestJson<ImporHargaOut>("/api/harga/impor", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getHargaHistory(): Promise<BatchHargaOut[]> {
  return requestJson<BatchHargaOut[]>("/api/harga/riwayat");
}

export function getHargaHistoryDetail(batchId: number): Promise<BatchHargaDetailOut> {
  return requestJson<BatchHargaDetailOut>(`/api/harga/riwayat/${batchId}`);
}

export function postPrecheck(payload: PrecheckIn): Promise<PrecheckOut> {
  return requestJson<PrecheckOut>("/api/analisis/precheck", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function postImportTanah(payload: ImporTanahIn): Promise<ImporTanahOut> {
  return requestJson<ImporTanahOut>("/api/tanah/impor", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function postAssistantTanya(payload: TanyaIn): Promise<TanyaOut> {
  return requestJson<TanyaOut>("/api/asisten/tanya", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function postAssistantGuardrail(payload: GuardrailIn): Promise<GuardrailOut> {
  return requestJson<GuardrailOut>("/api/asisten/guardrail", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function postAnalysisJob(payload: AnalyzeRequest): Promise<JobOut> {
  return requestJson<JobOut>("/api/pekerjaan/analisis", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getAnalysisJob(jobId: string): Promise<JobOut> {
  return requestJson<JobOut>(`/api/pekerjaan/${encodeURIComponent(jobId)}`);
}
/* -------------------------------------------------------------------------
   Kawasan multi-unit, zona, koneksi antarzona, peta skematis
   ------------------------------------------------------------------------- */

export function getKawasanList(): Promise<KawasanSummaryOut[]> {
  return requestJson<KawasanSummaryOut[]>("/api/kawasan");
}

export function getKawasan(id: number | string): Promise<KawasanOut> {
  return requestJson<KawasanOut>(`/api/kawasan/${encodeURIComponent(String(id))}`);
}

export function postKawasan(payload: KawasanIn): Promise<KawasanOut> {
  return requestJson<KawasanOut>("/api/kawasan", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function putKawasan(id: number | string, payload: KawasanIn): Promise<KawasanOut> {
  return requestJson<KawasanOut>(`/api/kawasan/${encodeURIComponent(String(id))}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export function deleteKawasan(id: number | string): Promise<void> {
  return requestVoid(`/api/kawasan/${encodeURIComponent(String(id))}`, {
    method: "DELETE",
  });
}

export function postKawasanUnit(
  kawasanId: number | string,
  payload: ProjectIn,
): Promise<ProjectOut> {
  return requestJson<ProjectOut>(
    `/api/kawasan/${encodeURIComponent(String(kawasanId))}/unit`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
  );
}

export function attachKawasanUnit(
  kawasanId: number | string,
  projectId: number | string,
): Promise<ProjectOut> {
  return requestJson<ProjectOut>(
    `/api/kawasan/${encodeURIComponent(String(kawasanId))}/unit/${encodeURIComponent(String(projectId))}`,
    { method: "POST" },
  );
}

export function detachKawasanUnit(
  kawasanId: number | string,
  projectId: number | string,
): Promise<void> {
  return requestVoid(
    `/api/kawasan/${encodeURIComponent(String(kawasanId))}/unit/${encodeURIComponent(String(projectId))}`,
    { method: "DELETE" },
  );
}

export function exportKawasan(kawasanId: number | string): Promise<KawasanEksporOut> {
  return requestJson<KawasanEksporOut>(
    `/api/kawasan/${encodeURIComponent(String(kawasanId))}/ekspor`,
  );
}

export function importKawasan(payload: KawasanImporIn): Promise<KawasanOut> {
  return requestJson<KawasanOut>("/api/kawasan/impor", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function getKawasanPetaSvg(kawasanId: number | string): Promise<string> {
  const response = await fetch(
    `${API_BASE}/api/kawasan/${encodeURIComponent(String(kawasanId))}/peta.svg`,
    { credentials: "include" },
  );
  if (!response.ok) {
    throw new Error(`Peta kawasan gagal dimuat (HTTP ${response.status}).`);
  }
  return response.text();
}

export function getZonaList(kawasanId: number | string): Promise<ZonaOut[]> {
  return requestJson<ZonaOut[]>(
    `/api/kawasan/${encodeURIComponent(String(kawasanId))}/zona`,
  );
}

export function postZona(kawasanId: number | string, payload: ZonaIn): Promise<ZonaOut> {
  return requestJson<ZonaOut>(
    `/api/kawasan/${encodeURIComponent(String(kawasanId))}/zona`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
  );
}

export function putZona(
  kawasanId: number | string,
  zonaId: number | string,
  payload: ZonaIn,
): Promise<ZonaOut> {
  return requestJson<ZonaOut>(
    `/api/kawasan/${encodeURIComponent(String(kawasanId))}/zona/${encodeURIComponent(String(zonaId))}`,
    {
      method: "PUT",
      body: JSON.stringify(payload),
    },
  );
}

export function deleteZona(
  kawasanId: number | string,
  zonaId: number | string,
): Promise<void> {
  return requestVoid(
    `/api/kawasan/${encodeURIComponent(String(kawasanId))}/zona/${encodeURIComponent(String(zonaId))}`,
    { method: "DELETE" },
  );
}

export function attachZonaUnit(
  kawasanId: number | string,
  zonaId: number | string,
  projectId: number | string,
): Promise<void> {
  return requestVoid(
    `/api/kawasan/${encodeURIComponent(String(kawasanId))}/zona/${encodeURIComponent(String(zonaId))}/unit/${encodeURIComponent(String(projectId))}`,
    { method: "POST" },
  );
}

export function detachZonaUnit(
  kawasanId: number | string,
  zonaId: number | string,
  projectId: number | string,
): Promise<void> {
  return requestVoid(
    `/api/kawasan/${encodeURIComponent(String(kawasanId))}/zona/${encodeURIComponent(String(zonaId))}/unit/${encodeURIComponent(String(projectId))}`,
    { method: "DELETE" },
  );
}

export function getKoneksiList(kawasanId: number | string): Promise<KoneksiOut[]> {
  return requestJson<KoneksiOut[]>(
    `/api/kawasan/${encodeURIComponent(String(kawasanId))}/koneksi`,
  );
}

export function postKoneksi(
  kawasanId: number | string,
  payload: KoneksiIn,
): Promise<KoneksiOut> {
  return requestJson<KoneksiOut>(
    `/api/kawasan/${encodeURIComponent(String(kawasanId))}/koneksi`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
  );
}

export function deleteKoneksi(
  kawasanId: number | string,
  koneksiId: number | string,
): Promise<void> {
  return requestVoid(
    `/api/kawasan/${encodeURIComponent(String(kawasanId))}/koneksi/${encodeURIComponent(String(koneksiId))}`,
    { method: "DELETE" },
  );
}
