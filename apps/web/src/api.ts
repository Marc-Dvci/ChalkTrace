import type { AttemptResult, ChallengeResult, DemoPayload, EducatorAudit, HintResult, ModelPlaneStatus, ProofVerification, TeachBackResult } from "./types";

async function json<T>(url: string, options?: RequestInit): Promise<T> {
  const response = await fetch(url, {
    ...options,
    headers: { "content-type": "application/json", ...options?.headers }
  });
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const body = await response.json() as { detail?: unknown };
      if (typeof body.detail === "string") detail = body.detail;
      else if (body.detail && typeof body.detail === "object" && "message" in body.detail) {
        const message = (body.detail as { message?: unknown }).message;
        if (typeof message === "string") detail = message;
      }
    } catch {
      // Keep the stable fallback; raw server exceptions are never rendered.
    }
    throw new Error(detail);
  }
  return response.json() as Promise<T>;
}

export const api = {
  demo: (sessionId?: string) => json<DemoPayload>(`/api/v1/demo${sessionId ? `?session_id=${encodeURIComponent(sessionId)}` : ""}`),
  modelPlane: () => json<ModelPlaneStatus>("/api/v1/model-plane"),
  educatorAudit: () => json<EducatorAudit>("/api/v1/educator/course-audit"),
  teachBack: (sessionId: string, derivedText: string) =>
    json<TeachBackResult>("/api/v1/teach-back", {
      method: "POST",
      body: JSON.stringify({ session_id: sessionId, media_kind: "text", derived_text: derivedText })
    }),
  attempt: (sessionId: string, itemId: string, choiceId: string) =>
    json<AttemptResult>("/api/v1/attempts", {
      method: "POST",
      body: JSON.stringify({ session_id: sessionId, item_id: itemId, choice_id: choiceId })
    }),
  hint: (sessionId: string, itemId: string) =>
    json<HintResult>("/api/v1/hints/next", {
      method: "POST",
      body: JSON.stringify({ session_id: sessionId, item_id: itemId })
    }),
  challenge: (sessionId: string, targetId: string, reason: string) =>
    json<ChallengeResult>("/api/v1/challenges", {
      method: "POST",
      body: JSON.stringify({ session_id: sessionId, target_id: targetId, reason })
    }),
  reset: (sessionId: string) =>
    json<{ status: string }>("/api/v1/demo/reset", {
      method: "POST",
      body: JSON.stringify({ session_id: sessionId })
    }),
  verifyProof: () => json<ProofVerification>("/api/v1/proof-card/verify"),
  offlineReady: async () => {
    if (!("caches" in window)) return false;
    const required = ["/", "/api/v1/demo", "/api/v1/proof-card/verify"];
    const matches = await Promise.all(required.map((path) => window.caches.match(path)));
    return matches.every(Boolean);
  },
  revokeCachedPaths: async (paths: string[]) => {
    if (paths.length === 0) return;
    if (!("caches" in window) || !window.caches) {
      throw new Error("Browser cache revocation could not be confirmed because the Cache API is unavailable.");
    }
    const pathSet = new Set(paths);
    for (const cacheName of await window.caches.keys()) {
      const cache = await window.caches.open(cacheName);
      for (const request of await cache.keys()) {
        if (pathSet.has(new URL(request.url).pathname) && !(await cache.delete(request))) {
          throw new Error(`Browser cache revocation failed for ${new URL(request.url).pathname}.`);
        }
      }
    }
  }
};
