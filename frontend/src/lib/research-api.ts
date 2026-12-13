import { apiRequest } from "@/lib/api-client";

import type {
    ResearchJob,
    ResearchReport,
} from "@/types/api";

export function listJobs(): Promise<ResearchJob[]> {
    return apiRequest<ResearchJob[]>("/api/jobs");
}

export function getJob(
    id: string,
): Promise<ResearchJob> {
    return apiRequest<ResearchJob>(
        `/api/jobs/${id}`,
    );
}

export function createJob(
    question: string,
): Promise<ResearchJob> {
    return apiRequest<ResearchJob>("/api/jobs", {
        method: "POST",
        body: JSON.stringify({ question }),
    });
}

export function executeJob(
    id: string,
): Promise<ResearchJob> {
    return apiRequest<ResearchJob>(
        `/api/jobs/${id}/execute`,
        { method: "POST" },
    );
}

export function getReport(
    id: string,
): Promise<ResearchReport> {
    return apiRequest<ResearchReport>(
        `/api/jobs/${id}/report`,
    );
}