import { Suspense } from "react";

import { requireUser } from "@/lib/auth";
import { WorkspaceShell } from "@/components/layout/workspace-shell";

export const instant = false;

async function AuthenticatedDashboardLayout({
    children,
}: {
    children: React.ReactNode;
}) {
    const user = await requireUser();

    return (
        <WorkspaceShell email={user.email}>
            {children}
        </WorkspaceShell>
    );
}

export default function DashboardLayout({
    children,
}: {
    children: React.ReactNode;
}) {
    return (
        <Suspense
            fallback={
                <div
                    role="status"
                    className="flex min-h-screen items-center justify-center"
                >
                    <div className="flex items-center gap-3 text-sm text-muted">
                        <div className="h-5 w-5 animate-spin rounded-full border-2 border-primary border-t-transparent" />

                        Loading your workspace...
                    </div>
                </div>
            }
        >
            <AuthenticatedDashboardLayout>
                {children}
            </AuthenticatedDashboardLayout>
        </Suspense>
    );
}