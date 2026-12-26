/** Klien HTTP tipis untuk API StructCollapse AI. */

import type {
  AnalysisOut,
  AnalyzeRequest,
  EstimateOut,
  GuideOut,
  GuideSummaryOut,
  HealthOut,
  ProjectIn,
  ProjectOut,
  StandardOut,
} from "./types";

const API_BASE = import.meta.env.VITE_API_BASE ?? "";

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
