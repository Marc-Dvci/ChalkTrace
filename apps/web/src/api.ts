import type {
  AttemptResult,
  AuthContext,
  ChallengeResult,
  CourseChallenge,
  CourseDraft,
  CourseSourceDocument,
  CourseSummary,
  DemoPayload,
  EducatorAudit,
  HintResult,
  ModelPlaneStatus,
  ProofVerification,
  PublishedCourseLesson,
  TeachBackResult
} from "./types";

async function json<T>(url: string, options?: RequestInit): Promise<T> {
  const headers = options?.body instanceof FormData
    ? options.headers
    : { "content-type": "application/json", ...options?.headers };
  const response = await fetch(url, {
    ...options,
    credentials: "include",
    headers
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
  authMe: () => json<AuthContext>("/api/v1/auth/me"),
  register: (values: {
    organization_name?: string;
    invitation_code?: string;
    display_name: string;
    email: string;
    password: string;
  }) => json<AuthContext>("/api/v1/auth/register", {
    method: "POST",
    body: JSON.stringify(values)
  }),
  login: (email: string, password: string) => json<AuthContext>("/api/v1/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password })
  }),
  logout: () => json<{ status: string }>("/api/v1/auth/logout", { method: "POST" }),
  courses: () => json<CourseSummary[]>("/api/v1/courses"),
  createCourse: (title: string, description: string) => json<CourseSummary>("/api/v1/courses", {
    method: "POST",
    body: JSON.stringify({ title, description })
  }),
  courseSources: (courseId: string) =>
    json<CourseSourceDocument[]>(`/api/v1/courses/${encodeURIComponent(courseId)}/sources`),
  uploadCourseSource: (courseId: string, file: File) => {
    const body = new FormData();
    body.append("file", file);
    return json<{ document_id: string; span_count: number; content_hash: string }>(
      `/api/v1/courses/${encodeURIComponent(courseId)}/sources`,
      { method: "POST", body }
    );
  },
  courseDrafts: (courseId: string) =>
    json<CourseDraft[]>(`/api/v1/courses/${encodeURIComponent(courseId)}/drafts`),
  createCourseDraft: (courseId: string, mode: "template" | "openai") =>
    json<CourseDraft>(`/api/v1/courses/${encodeURIComponent(courseId)}/drafts`, {
      method: "POST",
      body: JSON.stringify({ mode })
    }),
  reviewCourseDraft: (courseId: string, draftId: string, expectedChoiceId: string, notes: string) =>
    json<CourseDraft>(
      `/api/v1/courses/${encodeURIComponent(courseId)}/drafts/${encodeURIComponent(draftId)}/review`,
      {
        method: "POST",
        body: JSON.stringify({ expected_choice_id: expectedChoiceId, notes })
      }
    ),
  publishCourseDraft: (courseId: string, draftId: string) =>
    json<PublishedCourseLesson>(
      `/api/v1/courses/${encodeURIComponent(courseId)}/drafts/${encodeURIComponent(draftId)}/publish`,
      { method: "POST" }
    ),
  courseLessons: (courseId: string) =>
    json<PublishedCourseLesson[]>(`/api/v1/courses/${encodeURIComponent(courseId)}/lessons`),
  verifyCourseLesson: (courseId: string, lessonId: string) =>
    json<{ valid: boolean; object_hash: string; proof_id: string; key_id: string | null }>(
      `/api/v1/courses/${encodeURIComponent(courseId)}/lessons/${encodeURIComponent(lessonId)}/verify`
    ),
  courseChallenges: (courseId: string) =>
    json<CourseChallenge[]>(`/api/v1/courses/${encodeURIComponent(courseId)}/challenges`),
  resolveCourseChallenge: (
    courseId: string,
    challengeId: string,
    outcome: "resolved" | "withdrawn" | "rejected",
    resolution: string
  ) => json<CourseChallenge>(
    `/api/v1/courses/${encodeURIComponent(courseId)}/challenges/${encodeURIComponent(challengeId)}/resolve`,
    { method: "POST", body: JSON.stringify({ outcome, resolution }) }
  ),
  createInvitation: (courseId: string, role: "educator" | "learner") =>
    json<{ code: string; expires_at: string }>("/api/v1/invitations", {
      method: "POST",
      body: JSON.stringify({ course_id: courseId, role, expires_in_hours: 72, max_uses: 1 })
    }),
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
