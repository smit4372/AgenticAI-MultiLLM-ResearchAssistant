import "server-only";

export function backendUrl(path: string): string {
  const baseUrl =
    process.env.BACKEND_URL ??
    "http://127.0.0.1:8000";

  return `${baseUrl.replace(/\/+$/, "")}${path}`;
}

export async function backendFetch(
  path: string,
  options: RequestInit = {},
  token?: string,
): Promise<Response> {
  const headers = new Headers(options.headers);

  headers.set("Accept", "application/json");

  if (token) {
    headers.set(
      "Authorization",
      `Bearer ${token}`,
    );
  }

  return fetch(backendUrl(path), {
    ...options,
    headers,
    cache: "no-store",
    signal:
      options.signal ??
      AbortSignal.timeout(15_000),
  });
}