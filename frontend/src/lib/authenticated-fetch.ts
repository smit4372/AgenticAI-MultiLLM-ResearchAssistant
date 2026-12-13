import "server-only";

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

export async function authenticatedFetch(
    path: string,
    options: RequestInit = {},
): Promise<NextResponse> {
    const token = await getSessionToken();

    if (!token) {
        return NextResponse.json(
            { detail: "Authentication required" },
            { status: 401 },
        );
    }

    try {
        const response = await backendFetch(
            path,
            options,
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
            {
                status: response.status,
                headers: {
                    "Cache-Control": "private, no-store",
                },
            },
        );
    } catch {
        return backendUnavailable();
    }
}

export function isValidJobId(id: string): boolean {
    return /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(
        id,
    );
}

export function invalidJobId() {
    return NextResponse.json(
        { detail: "Invalid research job ID" },
        { status: 400 },
    );
}