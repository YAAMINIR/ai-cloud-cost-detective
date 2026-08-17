import type { AnalysisDetail, HistoryItem, ResourceGroup } from "../types";

export const API_BASE = "http://localhost:8000";
export const WS_BASE = "ws://localhost:8000";

function authHeaders(): Record<string, string> {
  const token = localStorage.getItem("token");
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function handle<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      // ignore
    }
    throw new Error(detail || "Request failed");
  }
  return res.json() as Promise<T>;
}

export async function signup(email: string, password: string) {
  const res = await fetch(`${API_BASE}/api/auth/signup`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  return handle<{ access_token: string; email: string }>(res);
}

export async function login(email: string, password: string) {
  const res = await fetch(`${API_BASE}/api/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  return handle<{ access_token: string; email: string }>(res);
}

export async function getResourceGroups() {
  const res = await fetch(`${API_BASE}/api/resource-groups`, {
    headers: { ...authHeaders() },
  });
  return handle<{ resource_groups: ResourceGroup[] }>(res);
}

export async function startAnalysis(resourceGroup: string) {
  const res = await fetch(`${API_BASE}/api/analyze`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: JSON.stringify({ resource_group: resourceGroup }),
  });
  return handle<{ analysis_id: string }>(res);
}

export async function getHistory() {
  const res = await fetch(`${API_BASE}/api/history`, {
    headers: { ...authHeaders() },
  });
  return handle<{ analyses: HistoryItem[] }>(res);
}

export async function getAnalysis(id: string) {
  const res = await fetch(`${API_BASE}/api/analysis/${id}`, {
    headers: { ...authHeaders() },
  });
  return handle<AnalysisDetail>(res);
}

export function connectProgressSocket(analysisId: string): WebSocket {
  return new WebSocket(`${WS_BASE}/ws/progress/${analysisId}`);
}
