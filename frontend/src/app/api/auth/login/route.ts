import { NextResponse } from "next/server";

import { backendFetch } from "@/lib/backend";
import {
  backendUnavailable,
  forwardError,
  verifyOrigin,
} from "@/lib/api-utils";
import { setSession } from "@/lib/session";

export async function POST(request: Request) {
  const originError = verifyOrigin(request);

  if (originError) return originError;

  const body = await request.json().catch(() => null);

  if (
    typeof body?.email !== "string" ||
    typeof body?.password !== "string"
  ) {
    return NextResponse.json(
      { detail: "Email and password are required." },
      { status: 400 },
    );
  }

  try {
    const form = new URLSearchParams({
      username: body.email,
      password: body.password,
    });

    const response = await backendFetch(
      "/api/v1/auth/login",
      {
        method: "POST",
        headers: {
          "Content-Type":
            "application/x-www-form-urlencoded",
        },
        body: form,
      },
    );

    if (!response.ok) {
      return forwardError(response);
    }

    const data = await response.json();

    if (typeof data.access_token !== "string") {
      return backendUnavailable();
    }

    const result = NextResponse.json({
      success: true,
    });

    setSession(result, data.access_token);

    return result;
  } catch {
    return backendUnavailable();
  }
}