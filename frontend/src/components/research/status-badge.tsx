import {
    CheckCircle2,
    Clock3,
    LoaderCircle,
    XCircle,
} from "lucide-react";

import type { JobStatus } from "@/types/api";

const statuses = {
    pending: {
        label: "Pending",
        icon: Clock3,
        className: "bg-warning/10 text-warning",
    },
    running: {
        label: "Running",
        icon: LoaderCircle,
        className: "bg-primary/10 text-primary",
    },
    completed: {
        label: "Completed",
        icon: CheckCircle2,
        className: "bg-success/10 text-success",
    },
    failed: {
        label: "Failed",
        icon: XCircle,
        className: "bg-danger/10 text-danger",
    },
};

export function StatusBadge({
    status,
}: {
    status: JobStatus;
}) {
    const config = statuses[status];
    const Icon = config.icon;

    return (
        <span
            className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium ${config.className}`}
        >
            <Icon
                size={13}
                className={
                    status === "running"
                        ? "animate-spin"
                        : undefined
                }
            />

            {config.label}
        </span>
    );
}