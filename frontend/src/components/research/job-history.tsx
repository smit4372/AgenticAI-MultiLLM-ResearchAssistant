"use client";

import { useState } from "react";

import {
    FileText,
    History,
    Search,
    Play,
    LoaderCircle,
} from "lucide-react";

import { ApiError } from "@/lib/api-client";
import { useExecuteJob } from "@/lib/research-queries";

import { StatusBadge } from "./status-badge";

import type {
    JobStatus,
    ResearchJob,
} from "@/types/api";

import Link from "next/link";
import { ArrowRight } from "lucide-react";

type Filter = "all" | JobStatus;

export function JobHistory({
    jobs,
    userId,
    onSessionExpired,
}: {
    jobs: ResearchJob[];
    userId: string;
    onSessionExpired: () => void;
}) {
    const [search, setSearch] = useState("");
    const [filter, setFilter] =
        useState<Filter>("all");

    const [error, setError] = useState("");

    const execute = useExecuteJob(userId);

    const filteredJobs = jobs.filter((job) => {
        const matchesSearch = job.question
            .toLowerCase()
            .includes(search.toLowerCase());

        const matchesFilter =
            filter === "all" ||
            job.status === filter;

        return matchesSearch && matchesFilter;
    });

    async function submitExisting(id: string) {
        if (execute.isPending) return;

        setError("");

        try {
            await execute.mutateAsync(id);
        } catch (err) {
            if (
                err instanceof ApiError &&
                err.status === 401
            ) {
                onSessionExpired();
                return;
            }

            setError(
                err instanceof Error
                    ? err.message
                    : "Unable to submit research.",
            );
        }
    }

    return (
        <section
            id="research-history"
            className="scroll-mt-6"
        >
            <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-2">
                    <History
                        size={21}
                        className="text-primary"
                    />

                    <h2 className="text-xl font-semibold">
                        Research history
                    </h2>
                </div>

                <span className="text-sm text-muted">
                    {jobs.length} jobs
                </span>
            </div>

            <div className="mb-4 flex flex-wrap gap-3">
                <div className="relative min-w-0 flex-1">
                    <Search
                        size={17}
                        className="absolute left-3 top-1/2 -translate-y-1/2 text-muted"
                    />

                    <input
                        aria-label="Search research history"
                        value={search}
                        onChange={(event) =>
                            setSearch(event.target.value)
                        }
                        placeholder="Search research..."
                        className="w-full rounded-lg border border-border bg-surface py-2.5 pl-10 pr-4 text-sm"
                    />
                </div>

                <select
                    aria-label="Filter by job status"
                    value={filter}
                    onChange={(event) =>
                        setFilter(event.target.value as Filter)
                    }
                    className="rounded-lg border border-border bg-surface px-3 py-2.5 text-sm"
                >
                    <option value="all">All statuses</option>
                    <option value="pending">Pending</option>
                    <option value="running">Running</option>
                    <option value="completed">Completed</option>
                    <option value="failed">Failed</option>
                </select>
            </div>

            {error && (
                <p
                    role="alert"
                    className="mb-4 rounded-lg border border-danger/20 bg-danger/5 p-3 text-sm text-danger"
                >
                    {error}
                </p>
            )}

            {filteredJobs.length === 0 ? (
                <div className="rounded-xl border border-dashed border-border bg-surface p-10 text-center">
                    <FileText
                        size={36}
                        className="mx-auto mb-4 text-muted"
                    />

                    <h3 className="font-semibold">
                        {jobs.length === 0
                            ? "No research yet"
                            : "No matching research"}
                    </h3>

                    <p className="mt-2 text-sm text-muted">
                        {jobs.length === 0
                            ? "Submit your first research question to get started."
                            : "Try a different search or status filter."}
                    </p>
                </div>
            ) : (
                <div className="space-y-3">
                    {filteredJobs.map((job) => (
                        <article
                            key={job.id}
                            className="rounded-xl border border-border bg-surface p-4 sm:p-5"
                        >
                            <div className="flex items-start gap-3">
                                <div className="rounded-lg bg-primary/10 p-2 text-primary">
                                    <FileText size={19} />
                                </div>

                                <div className="min-w-0 flex-1">
                                    <h3 className="break-words text-sm font-medium leading-relaxed sm:text-base">
                                        {job.question}
                                    </h3>

                                    <p className="mt-2 text-xs text-muted">
                                        {new Date(
                                            job.created_at,
                                        ).toLocaleString()}
                                    </p>

                                    <div className="mt-3 flex flex-wrap items-center gap-3">
                                        <StatusBadge
                                            status={job.status}
                                        />
                                        <Link
                                            href={`/dashboard/jobs/${job.id}`}
                                            className="inline-flex items-center gap-1.5 rounded-md border border-border px-3 py-1.5 text-xs text-primary hover:border-primary/40"
                                            >
                                            {job.status === "completed"
                                                ? "View report"
                                                : "View details"}

                                            <ArrowRight size={13} />
                                        </Link>

                                        {job.status === "pending" && (
                                            <button
                                                disabled={execute.isPending}
                                                onClick={() =>
                                                    submitExisting(job.id)
                                                }
                                                className="flex items-center gap-1.5 rounded-md border border-border px-3 py-1.5 text-xs text-muted hover:text-foreground disabled:opacity-50"
                                            >
                                                {execute.isPending &&
                                                    execute.variables === job.id ? (
                                                    <LoaderCircle
                                                        size={13}
                                                        className="animate-spin"
                                                    />
                                                ) : (
                                                    <Play size={13} />
                                                )}

                                                Submit / retry dispatch
                                            </button>
                                        )}

                                        {job.status === "running" && (
                                            <span className="text-xs text-muted">
                                                Research in progress
                                            </span>
                                        )}

                                        {job.status === "failed" && (
                                            <span className="text-xs text-muted">
                                                Execution unsuccessful
                                            </span>
                                        )}
                                    </div>
                                </div>
                            </div>
                        </article>
                    ))}
                </div>
            )}
        </section>
    );
}