import {
    Files,
    CheckCircle2,
    Activity,
    XCircle,
    Clock3,
} from "lucide-react";

import type { ResearchJob } from "@/types/api";

export function DashboardStats({
    jobs,
}: {
    jobs: ResearchJob[];
}) {
    const stats = [
        {
            label: "Total research",
            value: jobs.length,
            icon: Files,
            color: "text-primary",
        },
        {
            label: "Completed",
            value: jobs.filter(
                (job) => job.status === "completed",
            ).length,
            icon: CheckCircle2,
            color: "text-success",
        },
        {
            label: "Pending",
            value: jobs.filter(
                (job) => job.status === "pending",
            ).length,
            icon: Clock3,
            color: "text-warning",
        },
        {
            label: "Running",
            value: jobs.filter(
                (job) => job.status === "running",
            ).length,
            icon: Activity,
            color: "text-primary",
        },
        {
            label: "Failed",
            value: jobs.filter(
                (job) => job.status === "failed",
            ).length,
            icon: XCircle,
            color: "text-danger",
        },
    ];

    return (
        <div className="grid grid-cols-2 gap-4 md:grid-cols-3 2xl:grid-cols-5">
            {stats.map((stat) => (
                <article
                    key={stat.label}
                    className="rounded-xl border border-border bg-surface p-5"
                >
                    <stat.icon
                        size={21}
                        className={stat.color}
                    />

                    <p className="mt-4 text-3xl font-semibold">
                        {stat.value}
                    </p>

                    <p className="mt-1 text-sm text-muted">
                        {stat.label}
                    </p>
                </article>
            ))}
        </div>
    );
}