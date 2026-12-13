"use client";

import Link from "next/link";

import {
    ArrowLeft,
    LoaderCircle,
    AlertCircle,
    Clock3,
    BrainCircuit,
    RefreshCw,
} from "lucide-react";

import { ApiError } from "@/lib/api-client";

import {
    useJob,
    useReport,
} from "@/lib/research-queries";

import { StatusBadge } from "./status-badge";
import { ReportViewer } from "./report-viewer";

export function JobDetail({
    userId,
    jobId,
}: {
    userId: string;
    jobId: string;
}) {
    const jobQuery = useJob(userId, jobId);
    const job = jobQuery.data;

    const reportQuery = useReport(
        userId,
        jobId,
        job?.status === "completed",
    );

    const error =
        jobQuery.error ?? reportQuery.error;

    if (
        error instanceof ApiError &&
        error.status === 401
    ) {
        return (
            <main className="mx-auto max-w-xl px-6 py-16">
                <h1 className="text-2xl font-semibold">
                    Session expired
                </h1>

                <p className="mt-3 text-muted">
                    Sign in again to access your research.
                </p>

                <Link
                    href="/login"
                    className="mt-6 inline-block rounded-lg bg-primary px-5 py-3 font-medium text-background"
                >
                    Sign in
                </Link>
            </main>
        );
    }

    if (jobQuery.isPending) {
        return (
            <div
                role="status"
                className="flex justify-center gap-3 py-24 text-muted"
            >
                <LoaderCircle
                    className="animate-spin text-primary"
                />

                Loading research...
            </div>
        );
    }

    if (jobQuery.isError || !job) {
        return (
            <main className="mx-auto max-w-xl px-6 py-16">
                <AlertCircle
                    size={32}
                    className="mb-4 text-danger"
                />

                <h1 className="text-xl font-semibold">
                    Unable to load research
                </h1>

                <p className="mt-3 text-muted">
                    {jobQuery.error?.message ??
                        "Research job not found."}
                </p>

                <Link
                    href="/dashboard"
                    className="mt-6 inline-block text-primary"
                >
                    Back to dashboard
                </Link>
            </main>
        );
    }

    return (
        <main className="mx-auto max-w-6xl space-y-7 px-4 py-10 sm:px-6">
            <Link
                href="/dashboard"
                className="inline-flex items-center gap-2 text-sm text-muted hover:text-foreground"
            >
                <ArrowLeft size={17} />

                Back to workspace
            </Link>

            <header className="rounded-2xl border border-border bg-surface p-6">
                <div className="flex items-center justify-between gap-4">
                    <span className="text-xs font-semibold tracking-widest text-primary">
                        RESEARCH DETAILS
                    </span>

                    <button
                        aria-label="Refresh research status"
                        onClick={() => jobQuery.refetch()}
                        disabled={jobQuery.isFetching}
                        className="rounded-lg border border-border p-2"
                    >
                        <RefreshCw
                            size={17}
                            className={
                                jobQuery.isFetching
                                    ? "animate-spin"
                                    : undefined
                            }
                        />
                    </button>
                </div>

                <h1 className="mt-4 break-words text-2xl font-bold leading-relaxed sm:text-3xl">
                    {job.question}
                </h1>

                <div className="mt-5 flex flex-wrap items-center gap-4">
                    <StatusBadge status={job.status} />

                    <span className="text-xs text-muted">
                        Created{" "}
                        {new Date(
                            job.created_at,
                        ).toLocaleString()}
                    </span>
                </div>
            </header>

            {job.status === "pending" && (
                <section className="rounded-2xl border border-border bg-surface p-10 text-center">
                    <Clock3
                        size={40}
                        className="mx-auto mb-5 text-warning"
                    />

                    <h2 className="text-xl font-semibold">
                        Research pending
                    </h2>

                    <p className="mx-auto mt-3 max-w-md text-sm text-muted">
                        This research has not started yet.
                        It may be waiting for a worker or
                        require submission from the dashboard.
                    </p>
                </section>
            )}

            {job.status === "running" && (
                <section
                    role="status"
                    className="rounded-2xl border border-border bg-surface p-10 text-center"
                >
                    <div className="relative mx-auto mb-6 flex h-20 w-20 items-center justify-center">
                        <div className="absolute inset-0 animate-spin rounded-full border-2 border-primary/20 border-t-primary" />

                        <BrainCircuit
                            size={35}
                            className="text-primary"
                        />
                    </div>

                    <h2 className="text-xl font-semibold">
                        Research in progress
                    </h2>

                    <p className="mx-auto mt-3 max-w-md text-sm text-muted">
                        Our research agents are investigating
                        your question. This page updates
                        automatically when your report is ready.
                    </p>

                    <p className="mt-4 text-xs text-muted">
                        You can safely leave this page and
                        return later.
                    </p>
                </section>
            )}

            {job.status === "failed" && (
                <section className="rounded-2xl border border-danger/20 bg-surface p-10 text-center">
                    <AlertCircle
                        size={36}
                        className="mx-auto mb-4 text-danger"
                    />

                    <h2 className="text-xl font-semibold">
                        Research unsuccessful
                    </h2>

                    <p className="mt-3 text-sm text-muted">
                        The research execution could not
                        complete.
                    </p>

                    <Link
                        href="/dashboard"
                        className="mt-6 inline-block rounded-lg border border-border px-4 py-2 text-sm"
                    >
                        Return to dashboard
                    </Link>
                </section>
            )}

            {job.status === "completed" &&
                reportQuery.isPending && (
                    <div
                        role="status"
                        className="flex justify-center gap-3 py-12 text-muted"
                    >
                        <LoaderCircle className="animate-spin" />

                        Loading completed report...
                    </div>
                )}

            {job.status === "completed" &&
                reportQuery.isError && (
                    <section className="rounded-xl border border-danger/20 bg-surface p-6">
                        <h2 className="font-semibold">
                            Unable to retrieve report
                        </h2>

                        <p className="mt-2 text-sm text-muted">
                            {reportQuery.error.message}
                        </p>

                        <button
                            onClick={() => reportQuery.refetch()}
                            className="mt-4 rounded-lg border border-border px-4 py-2 text-sm"
                        >
                            Try again
                        </button>
                    </section>
                )}

            {job.status === "completed" &&
                reportQuery.data && (
                    <ReportViewer
                        report={reportQuery.data.report}
                        jobId={jobId}
                    />
                )}
        </main>
    );
}