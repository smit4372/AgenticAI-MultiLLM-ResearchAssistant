import { NextResponse } from "next/server";

import { verifyOrigin } from "@/lib/api-utils";
import { authenticatedFetch } from "@/lib/authenticated-fetch";

export async function GET() {
    return authenticatedFetch("/api/v1/jobs");
}

export async function POST(request: Request) {
    const originError = verifyOrigin(request);

    if (originError) return originError;

    const body = await request.json().catch(() => null);

    if (typeof body?.question !== "string") {
        return NextResponse.json(
            { detail: "A research question is required." },
            { status: 400 },
        );
    }

    const question = body.question.trim();

    if (question.length < 5 || question.length > 2000) {
        return NextResponse.json(
            {
                detail:
                    "Research questions must contain 5–2000 characters.",
            },
            { status: 422 },
        );
    }

    return authenticatedFetch("/api/v1/jobs", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify({ question }),
    });
}