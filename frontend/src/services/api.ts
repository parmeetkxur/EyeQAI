import type {
  DetectionMetrics,
  HealthStatus,
  LogsResponse,
  SessionCreateResponse,
  SessionRecord,
  SessionStopResponse,
  SessionSummary,
  UserPreferences,
  UserProfile,
} from "@/types/eyeq";

const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000";

const WS_BASE =
  process.env.NEXT_PUBLIC_WS_URL?.replace(/\/$/, "") ||
  API_BASE.replace(/^http/, "ws");

function getAuthHeader(): Record<string, string> {
  if (typeof window === "undefined") return {};
  const token = localStorage.getItem("eyeq_token");
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...getAuthHeader(),
      ...(init?.headers || {}),
    },
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const body = (await res.json()) as { detail?: string };
      if (body.detail) detail = body.detail;
    } catch {
      // ignore non-JSON error bodies
    }
    throw new Error(detail);
  }
  return (await res.json()) as T;
}

export const api = {
  getHealth: () => request<HealthStatus>("/health"),

  createSession: () =>
    request<SessionCreateResponse>("/api/v1/sessions", { method: "POST" }),

  stopSession: (sessionId: string) =>
    request<SessionStopResponse>(`/api/v1/sessions/${sessionId}`, {
      method: "DELETE",
    }),

  getSessionMetrics: (sessionId: string) =>
    request<DetectionMetrics>(`/api/v1/sessions/${sessionId}/metrics`),

  getSessionLogs: (sessionId: string, limit = 50) =>
    request<LogsResponse>(`/api/v1/sessions/${sessionId}/logs?limit=${limit}`),

  getSessionSummary: (sessionId: string) =>
    request<SessionSummary>(`/api/v1/sessions/${sessionId}/summary`),

  getMonitorWsUrl: (sessionId: string) => {
    const token =
      typeof window !== "undefined" ? localStorage.getItem("eyeq_token") : null;
    const base = `${WS_BASE}/api/v1/ws/monitor/${sessionId}`;
    return token ? `${base}?token=${encodeURIComponent(token)}` : base;
  },

  // Auth & Analytics endpoints (implemented in Phase 4)
  login: (email: string, password: string) =>
    request<{ access_token: string; token_type: string; user: UserProfile }>(
      "/api/v1/auth/login",
      {
        method: "POST",
        body: JSON.stringify({ email, password }),
      }
    ),

  register: (name: string, email: string, password: string) =>
    request<{ access_token: string; token_type: string; user: UserProfile }>(
      "/api/v1/auth/register",
      {
        method: "POST",
        body: JSON.stringify({ name, email, password }),
      }
    ),

  getMe: () => request<UserProfile>("/api/v1/auth/me"),

  updatePreferences: (preferences: Partial<UserPreferences>) =>
    request<UserProfile>("/api/v1/auth/preferences", {
      method: "PATCH",
      body: JSON.stringify(preferences),
    }),

  getSessionHistory: () =>
    request<{ sessions: SessionRecord[] }>("/api/v1/analytics/sessions"),

  getSessionDetail: (sessionId: string) =>
    request<{ session: SessionRecord; events: LogsResponse["events"] }>(
      `/api/v1/analytics/sessions/${sessionId}`
    ),
};
