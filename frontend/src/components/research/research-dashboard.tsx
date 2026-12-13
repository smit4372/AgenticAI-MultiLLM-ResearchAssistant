"use client";

import Link from "next/link";
import { useState } from "react";

import {
    RefreshCw,
    LoaderCircle,
    AlertCircle,
} from "lucide-react";

import { ApiError } from "@/lib/api-client";
import { useJobs } from "@/lib/research-queries";

import { DashboardStats } from "./dashboard-stats";
import { ResearchForm } from "./research-form";
import { JobHistory } from "./job-history";

export function ResearchDashboard({
    userId,
}: {
    userId: string;
}) {
    const jobsQuery = useJobs(userId);

    const [sessionExpired, setSessionExpired] =
        useState(false);

    const unauthorized =
        jobsQuery.error instanceof ApiError &&
        jobsQuery.error.status === 401;

    if (sessionExpired || unauthorized) {
        return (
            <main className="mx-auto max-w-xl px-6 py-16">
                <h1 className="text-2xl font-semibold">
                    Your session has expired
                </h1>

                <p className="mt-3 text-muted">
                    Sign in again to continue accessing
                    your research.
                </p>

                <Link
                    href="/login"
                    className="mt-6 inline-flex rounded-lg bg-primary px-5 py-3 text-sm font-semibold text-background"
                >
                    Sign in
                </Link>
            </main>
        );
    }

    if (jobsQuery.isPending) {
        return (
            <div
                role="status"
                className="flex items-center justify-center gap-3 py-24 text-sm text-muted"
            >
                <LoaderCircle
                    size={22}
                    className="animate-spin text-primary"
                />

                Loading research workspace...
            </div>
        );
    }

    if (jobsQuery.isError) {
        return (
            <main className="mx-auto max-w-xl px-6 py-16">
                <AlertCircle
                    size={30}
                    className="mb-4 text-danger"
                />

                <h1 className="text-xl font-semibold">
                    Unable to load research
                </h1>

                <p className="mt-3 text-sm text-muted">
                    {jobsQuery.error.message}
                </p>

                <button
                    onClick={() => jobsQuery.refetch()}
                    className="mt-5 rounded-lg border border-border px-4 py-2 text-sm"
                >
                    Try again
                </button>
            </main>
        );
    }

    const jobs = jobsQuery.data ?? [];

    return (
        <main className="mx-auto max-w-6xl space-y-8 px-4 py-10 sm:px-6">
            <header>
                <p className="mb-3 text-xs font-semibold tracking-widest text-primary">
                    YOUR RESEARCH WORKSPACE
                </p>

                <div className="flex flex-wrap items-center justify-between gap-4">
                    <h1 className="text-3xl font-bold tracking-tight">
                        What would you like to explore?
                    </h1>

                    <button
                        onClick={() => jobsQuery.refetch()}
                        disabled={jobsQuery.isFetching}
                        aria-label="Refresh research jobs"
                        className="rounded-lg border border-border p-2.5 text-muted hover:text-foreground"
                    >
                        <RefreshCw
                            size={18}
                            className={
                                jobsQuery.isFetching
                                    ? "animate-spin"
                                    : undefined
                            }
                        />
                    </button>
                </div>

                <p className="mt-3 text-sm text-muted">
                    Five specialized agents. One comprehensive
                    research workflow.
                </p>
            </header>

            <DashboardStats jobs={jobs} />

            <ResearchForm
                userId={userId}
                onSessionExpired={() =>
                    setSessionExpired(true)
                }
            />

            <JobHistory
                jobs={jobs}
                userId={userId}
                onSessionExpired={() =>
                    setSessionExpired(true)
                }
            />
        </main>
    );
}