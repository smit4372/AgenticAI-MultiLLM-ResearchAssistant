"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import {
    BrainCircuit,
    LayoutDashboard,
    History,
    Plus,
    CircleUserRound,
} from "lucide-react";

import { LogoutButton } from "@/components/auth/logout-button";

import type { ReactNode } from "react";

export function WorkspaceShell({
    email,
    children,
}: {
    email: string;
    children: ReactNode;
}) {
    const pathname = usePathname();

    const isDashboard = pathname === "/dashboard";

    return (
        <div className="min-h-screen lg:flex">
            <aside className="hidden w-64 shrink-0 border-r border-border bg-surface lg:sticky lg:top-0 lg:flex lg:h-screen lg:flex-col">
                <Link
                    href="/dashboard"
                    className="flex items-center gap-3 px-6 py-7"
                >
                    <BrainCircuit
                        size={28}
                        className="text-primary"
                    />

                    <span className="text-lg font-semibold">
                        AutoResearch
                    </span>
                </Link>

                <div className="px-4">
                    <Link
                        href="/dashboard#new-research"
                        className="flex items-center justify-center gap-2 rounded-lg bg-primary px-4 py-3 text-sm font-semibold text-background hover:bg-primary-hover"
                    >
                        <Plus size={18} />
                        New research
                    </Link>
                </div>

                <nav
                    aria-label="Workspace navigation"
                    className="mt-8 space-y-2 px-4"
                >
                    <p className="mb-4 px-3 text-xs font-semibold tracking-wider text-muted">
                        WORKSPACE
                    </p>

                    <Link
                        href="/dashboard"
                        aria-current={
                            isDashboard ? "page" : undefined
                        }
                        className={`flex items-center gap-3 rounded-lg px-3 py-3 text-sm ${isDashboard
                                ? "bg-primary/10 text-primary"
                                : "text-muted hover:bg-surface-raised hover:text-foreground"
                            }`}
                    >
                        <LayoutDashboard size={18} />
                        Overview
                    </Link>

                    <Link
                        href="/dashboard#research-history"
                        className="flex items-center gap-3 rounded-lg px-3 py-3 text-sm text-muted hover:bg-surface-raised hover:text-foreground"
                    >
                        <History size={18} />
                        Research history
                    </Link>
                </nav>

                <div className="mt-auto border-t border-border p-4">
                    <div className="mb-4 flex items-center gap-3">
                        <CircleUserRound
                            size={30}
                            className="shrink-0 text-primary"
                        />

                        <div className="min-w-0">
                            <p
                                title={email}
                                className="truncate text-sm font-medium"
                            >
                                {email}
                            </p>

                            <p className="mt-1 text-xs text-muted">
                                Private workspace
                            </p>
                        </div>
                    </div>

                    <LogoutButton />
                </div>
            </aside>

            <div className="min-w-0 flex-1">
                <header className="border-b border-border bg-surface lg:hidden">
                    <div className="flex items-center justify-between gap-3 px-4 py-4">
                        <Link
                            href="/dashboard"
                            className="flex items-center gap-2"
                        >
                            <BrainCircuit
                                size={24}
                                className="text-primary"
                            />

                            <span className="font-semibold">
                                AutoResearch
                            </span>
                        </Link>

                        <LogoutButton />
                    </div>

                    <nav
                        aria-label="Mobile workspace navigation"
                        className="flex flex-wrap gap-4 px-4 pb-4 text-xs"
                    >
                        <Link
                            href="/dashboard"
                            className="text-primary"
                        >
                            Overview
                        </Link>

                        <Link
                            href="/dashboard#new-research"
                            className="text-muted"
                        >
                            New research
                        </Link>

                        <Link
                            href="/dashboard#research-history"
                            className="text-muted"
                        >
                            History
                        </Link>
                    </nav>
                </header>

                {children}
            </div>
        </div>
    );
}