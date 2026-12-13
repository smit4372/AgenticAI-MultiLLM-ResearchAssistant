import { NextResponse } from "next/server";

import { verifyOrigin } from "@/lib/api-utils";
import { clearSession } from "@/lib/session";

export async function POST(request: Request) {
  const originError = verifyOrigin(request);

  if (originError) return originError;

  const response = NextResponse.json({
    success: true,
  });

  clearSession(response);

  return response;
}