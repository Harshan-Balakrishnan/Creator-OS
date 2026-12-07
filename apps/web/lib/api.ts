const CONFIGURED_API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL?.trim();
const API_BASE =
  CONFIGURED_API_BASE?.replace(/\/+$/, "") ||
  (process.env.NODE_ENV === "development" ? "http://localhost:8000/api/v1" : "");

function apiEndpoint(path: string): string {
  if (!API_BASE) {
    throw new Error(
      "Creator OS services are not connected to this preview yet. Your information has not been sent. Please try again after the secure backend is connected.",
    );
  }
  return \`${API_BASE}${path}\`;
}

function readCookie(name: string): string | null {
  if (typeof document === "undefined") return null;
  const prefix = \`${name}=\`;
  const item = document.cookie.split("; ").find((entry) => entry.startsWith(prefix));
  return item ? decodeURIComponent(item.slice(prefix.length)) : null;
}

async function ensureCsrfCookie(): Promise<void> {
  await fetch(apiEndpoint("/auth/csrf"), {
    method: "GET",
    credentials: "include",
    cache: "no-store",
  });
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
    if (!readCookie("creator_os_csrf")) {
      await ensureCsrfCookie();
    }
    const csrf = readCookie("creator_os_csrf");
    if (csrf) headers.set("X-CSRF-Token", csrf);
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

  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}
