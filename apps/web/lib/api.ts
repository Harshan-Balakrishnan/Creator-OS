const CONFIGURED_API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL?.trim();
const API_BASE =
  CONFIGURED_API_BASE?.replace(/\/+$/, "") ||
  (process.env.NODE_ENV === "development" ? "http://localhost:8000/api/v1" : "/api/backend/api/v1");

let csrfToken: string | null = null;

function apiEndpoint(path: string): string {
  if (!API_BASE) {
    throw new Error(
      "Creator OS services are not connected to this preview yet. Your information has not been sent. Please try again after the secure backend is connected.",
    );
  }
  return API_BASE + path;
}

async function ensureCsrfToken(): Promise<void> {
  if (csrfToken) return;
  const response = await fetch(apiEndpoint("/auth/csrf"), {
    method: "GET",
    credentials: "include",
    cache: "no-store",
  });
  if (!response.ok) {
    throw new Error("A secure session could not be started. Please refresh and try again.");
  }
  const payload = (await response.json()) as { csrf_token?: string };
  if (!payload.csrf_token) {
    throw new Error("The secure session token was not returned. Please try again.");
  }
  csrfToken = payload.csrf_token;
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const method = (options.method ?? "GET").toUpperCase();
  const headers = new Headers(options.headers);
  const endpoint = apiEndpoint(path);

  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  if (!["GET", "HEAD", "OPTIONS"].includes(method)) {
    await ensureCsrfToken();
    if (csrfToken) headers.set("X-CSRF-Token", csrfToken);
  }

  const response = await fetch(endpoint, {
    ...options,
    method,
    headers,
    credentials: "include",
    cache: "no-store",
  });

  if (!response.ok) {
    let message = "Something went wrong. Please try again.";
    try {
      const payload = (await response.json()) as { detail?: string };
      if (payload.detail) message = payload.detail;
    } catch {
      // Keep the safe fallback when the server does not return JSON.
    }
    throw new Error(message);
  }

  if (response.status === 204) {
    if (path === "/auth/logout") csrfToken = null;
    return undefined as T;
  }

  const payload: unknown = await response.json();
  if (
    payload &&
    typeof payload === "object" &&
    "csrf_token" in payload &&
    typeof payload.csrf_token === "string"
  ) {
    csrfToken = payload.csrf_token;
  }
  if (path === "/auth/logout") csrfToken = null;
  return payload as T;
}
