import { NextResponse } from "next/server";

import { backendFetch } from "@/lib/backend";
import {
  backendUnavailable,
  forwardError,
  verifyOrigin,
} from "@/lib/api-utils";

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
    const response = await backendFetch(
      "/api/v1/auth/register",
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          email: body.email,
          password: body.password,
        }),
      },
    );

    if (!response.ok) {
      return forwardError(response);
    }

    return NextResponse.json(
      await response.json(),
      { status: 201 },
    );
  } catch {
    return backendUnavailable();
  }
}