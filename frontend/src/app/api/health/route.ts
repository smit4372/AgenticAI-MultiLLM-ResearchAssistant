import { NextResponse } from "next/server";

import { backendFetch } from "@/lib/backend";

export async function GET() {
  try {
    const response = await backendFetch(
      "/health",
    );

    if (!response.ok) {
      return NextResponse.json(
        {
          status: "unavailable",
        },
        {
          status: 503,
        },
      );
    }

    return NextResponse.json({
      status: "healthy",
    });
  } catch {
    return NextResponse.json(
      {
        status: "unavailable",
      },
      {
        status: 503,
      },
    );
  }
}