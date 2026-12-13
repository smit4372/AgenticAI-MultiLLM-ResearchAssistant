"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { LogOut } from "lucide-react";

import { apiRequest } from "@/lib/api-client";

export function LogoutButton() {
    const router = useRouter();
    const queryClient = useQueryClient();

    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");

    async function logout() {
        setLoading(true);
        setError("");

        try {
            await apiRequest("/api/auth/logout", {
                method: "POST",
            });

            queryClient.clear();

            router.replace("/login");
            router.refresh();
        } catch {
            setError("Unable to sign out. Try again.");
        } finally {
            setLoading(false);
        }
    }

    return (
        <div>
            <button
                onClick={logout}
                disabled={loading}
                className="flex items-center gap-2 rounded-lg border border-border px-4 py-2 text-sm text-muted hover:text-foreground disabled:opacity-50"
            >
                <LogOut size={16} />
                {loading ? "Signing out..." : "Sign out"}
            </button>

            {error && (
                <p role="alert" className="mt-2 text-xs text-danger">
                    {error}
                </p>
            )}
        </div>
    );
}