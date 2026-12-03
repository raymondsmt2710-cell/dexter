/** Klien HTTP tipis untuk API StructCollapse AI. */

import type { AnalysisOut, AnalyzeRequest, HealthOut } from "./types";

const API_BASE = import.meta.env.VITE_API_BASE ?? "";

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
