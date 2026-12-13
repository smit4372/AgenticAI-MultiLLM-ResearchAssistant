import "server-only";

import { cookies } from "next/headers";
import type { NextResponse } from "next/server";

export const SESSION_COOKIE = "autoresearch_session";

const COOKIE_OPTIONS = {
  httpOnly: true,
  secure: process.env.NODE_ENV === "production",
  sameSite: "lax" as const,
  path: "/",
};

export async function getSessionToken(): Promise<
  string | undefined
> {
  const cookieStore = await cookies();

  return cookieStore.get(SESSION_COOKIE)?.value;
}

export function setSession(
  response: NextResponse,
  token: string,
): void {
  response.cookies.set(SESSION_COOKIE, token, {
    ...COOKIE_OPTIONS,
    maxAge: 30 * 60,
  });
}

export function clearSession(
  response: NextResponse,
): void {
  response.cookies.set(SESSION_COOKIE, "", {
    ...COOKIE_OPTIONS,
    maxAge: 0,
  });
}