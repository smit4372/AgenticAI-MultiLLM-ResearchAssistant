import "server-only";

import { NextResponse } from "next/server";

export function verifyOrigin(
  request: Request,
): NextResponse | null {
  const origin = request.headers.get("origin");

  const expectedOrigin =
    process.env.APP_ORIGIN ??
    "http://localhost:3000";

  if (origin !== expectedOrigin) {
    return NextResponse.json(
      { detail: "Invalid request origin" },
      { status: 403 },
    );
  }

  return null;
}

export async function forwardError(
  response: Response,
): Promise<NextResponse> {
  const body = await response.json().catch(() => null);

  const detail =
    typeof body?.detail === "string" &&
    response.status < 500
      ? body.detail
      : response.status === 422
        ? "Please check your input."
        : "Unable to complete the request.";

  const result = NextResponse.json(
    { detail },
    { status: response.status },
  );

  const retryAfter = response.headers.get(
    "Retry-After",
  );

  if (retryAfter) {
    result.headers.set("Retry-After", retryAfter);
  }

  return result;
}

export function backendUnavailable() {
  return NextResponse.json(
    { detail: "Backend temporarily unavailable" },
    { status: 503 },
  );
}