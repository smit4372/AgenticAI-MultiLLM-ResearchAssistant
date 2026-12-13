import { NextResponse } from "next/server";

import { backendFetch } from "@/lib/backend";
import {
    backendUnavailable,
    forwardError,
} from "@/lib/api-utils";
import {
    clearSession,
    getSessionToken,
} from "@/lib/session";

export async function GET() {
    const token = await getSessionToken();

    if (!token) {
        return NextResponse.json(
            { detail: "Authentication required" },
            { status: 401 },
        );
    }

    try {
        const response = await backendFetch(
            "/api/v1/auth/me",
            {},
            token,
        );

        if (!response.ok) {
            const result = await forwardError(response);

            if (response.status === 401) {
                clearSession(result);
            }

            return result;
        }

        return NextResponse.json(
            await response.json(),
        );
    } catch {
        return backendUnavailable();
    }
}