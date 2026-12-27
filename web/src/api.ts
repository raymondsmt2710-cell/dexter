/** Klien HTTP tipis untuk API StructCollapse AI. */

import type {
  AnalysisOut,
  AnalyzeRequest,
  ArchitectureStyleOut,
  EstimateOut,
  GeotechScreeningIn,
  GeotechScreeningOut,
  GuideOut,
  GuideSummaryOut,
  HealthOut,
  KalkulatorIn,
  MaterialOut,
  MeOut,
  PriceIn,
  ProjectIn,
  ProjectOut,
  ProjectSummaryOut,
  RabOut,
  RecommendationIn,
  RecommendationOut,
  SourceOut,
  StandardOut,
  StudiKasusIn,
  StudiKasusOut,
  StudiKasusPatchIn,
  StudiKasusSummaryOut,
  UserOut,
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
}): Promise<RabOut> {
  return requestJson<RabOut>("/api/rab", {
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