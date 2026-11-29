import type {
  BatchTransactionResponse,
  ParseResult,
  Summary,
  Transaction,
  User,
} from "../types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

// Helper to read the session cookie (HttpOnly, so JS cannot read it directly.
// The cookie is sent automatically by the browser with same-origin requests.
// For Vite dev proxy, requests to /api go to the backend on the same host.)
async function request(path: string, init: RequestInit = {}): Promise<unknown> {
  const url = `${API_BASE}/api${path}`;
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ...init.headers },
    credentials: "include", // send cookies cross-origin if needed
    ...init,
  });
  const text = await res.text();
  let body: unknown = null;
  if (text) {
    try {
      body = JSON.parse(text);
    } catch {
      body = text;
    }
  }
  if (!res.ok) {
    const detail =
      typeof body === "object" && body !== null && "detail" in body
        ? (body as { detail?: unknown }).detail
        : `HTTP ${res.status}`;
    throw new Error(String(detail));
  }
  return body;
}

export const api = {
  // ---- Auth ----
  register: (payload: { username: string; password: string }) =>
    request("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }) as Promise<User>,

  login: (payload: { username: string; password: string }) =>
    request("/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    }) as Promise<{ access_token: string; token_type: string }>,

  logout: () =>
    request("/auth/logout", {
      method: "POST",
    }) as Promise<{ message: string }>,

  me: () => request("/auth/me") as Promise<User>,

  // ---- Transactions ----
  createTransaction: (payload: {
    type: string;
    amount: number;
    description: string;
  }) =>
    request("/transactions", {
      method: "POST",
      body: JSON.stringify(payload),
    }) as Promise<Transaction>,

  listTransactions: (type?: string) => {
    const params = new URLSearchParams();
    if (type) params.set("type", type);
    const qs = params.toString();
    return request(qs ? `/transactions?${qs}` : "/transactions") as Promise<
      Transaction[]
    >;
  },

  getSummary: (day?: string) =>
    request(
      day
        ? `/transactions/summary?date=${encodeURIComponent(day)}`
        : "/transactions/summary",
    ) as Promise<Summary>,

  parseText: (text: string) =>
    request(`/transactions/parse?text=${encodeURIComponent(text)}`) as Promise<
      ParseResult
    >,

  parseTextMulti: (text: string) =>
    request(`/transactions/parse/multi?text=${encodeURIComponent(text)}`) as Promise<
      ParseResult
    >,

  createTransactionsBatch: (payload: {
    items: Array<{ type: string; amount: number; description: string }>;
  }) =>
    request("/transactions/batch", {
      method: "POST",
      body: JSON.stringify(payload),
    }) as Promise<BatchTransactionResponse>,
};