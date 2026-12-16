import type {
  AuthResponse,
  ChatMessage,
  GeneratedReport,
  ResearchProject,
  ResearchQueryDetail,
  ResearchQuerySummary,
  User,
} from "../types/research";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api/v1";
const TOKEN_KEY = "scholarmind_token";

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(options.headers || {});
  if (!headers.has("Content-Type") && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const errBody = await response.json();
      if (errBody?.detail) {
        detail = typeof errBody.detail === "string" ? errBody.detail : JSON.stringify(errBody.detail);
      }
    } catch {
      // ignore non-json errors
    }
    throw new Error(detail);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return response.json() as Promise<T>;
}

export const api = {
  register(payload: { email: string; full_name: string; password: string }): Promise<AuthResponse> {
    return request("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  login(payload: { email: string; password: string }): Promise<AuthResponse> {
    return request("/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  getMe(): Promise<User> {
    return request("/auth/me");
  },
  listProjects(): Promise<ResearchProject[]> {
    return request("/research/projects");
  },
  startRun(payload: {
    query_text: string;
    project_id?: string;
    project_title?: string;
    depth: "quick" | "standard" | "deep";
    max_sources: number;
  }): Promise<ResearchQuerySummary> {
    return request("/research/runs", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  getRunDetail(queryId: string): Promise<ResearchQueryDetail> {
    return request(`/research/runs/${queryId}`);
  },
  approveRun(queryId: string, decision: "approve" | "revise", feedback?: string): Promise<ResearchQuerySummary> {
    return request(`/research/runs/${queryId}/approve`, {
      method: "POST",
      body: JSON.stringify({ decision, feedback }),
    });
  },
  deleteRun(queryId: string): Promise<void> {
    return request(`/research/runs/${queryId}`, { method: "DELETE" });
  },
  getStreamUrl(queryId: string): string {
    const token = getStoredToken() || "";
    return `${API_BASE}/research/runs/${queryId}/stream?token=${encodeURIComponent(token)}`;
  },
  getReport(queryId: string): Promise<GeneratedReport> {
    return request(`/reports/${queryId}`);
  },
  async downloadExport(queryId: string, format: "pdf" | "markdown"): Promise<void> {
    const token = getStoredToken();
    const res = await fetch(`${API_BASE}/reports/${queryId}/export/${format}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) {
      throw new Error(`Failed to download ${format.toUpperCase()} report.`);
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `research_report_${queryId.slice(0, 8)}.${format === "pdf" ? "pdf" : "md"}`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },
  getChatHistory(queryId: string): Promise<ChatMessage[]> {
    return request(`/chat/${queryId}`);
  },
  sendChatMessage(queryId: string, message: string): Promise<ChatMessage> {
    return request(`/chat/${queryId}`, {
      method: "POST",
      body: JSON.stringify({ message }),
    });
  },
};
