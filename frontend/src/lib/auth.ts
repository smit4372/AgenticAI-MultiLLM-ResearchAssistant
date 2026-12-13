import "server-only";

import { cache } from "react";
import { redirect } from "next/navigation";

import { backendFetch } from "@/lib/backend";
import { getSessionToken } from "@/lib/session";
import type { User } from "@/types/api";

export const requireUser = cache(
    async (): Promise<User> => {
        const token = await getSessionToken();

        if (!token) {
            redirect("/login");
        }

        const response = await backendFetch(
            "/api/v1/auth/me",
            {},
            token,
        );

        if (response.status === 401) {
            redirect("/login");
        }

        if (!response.ok) {
            throw new Error(
                "Unable to verify your session.",
            );
        }

        return response.json();
    },
);