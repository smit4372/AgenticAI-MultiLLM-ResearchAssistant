import { notFound } from "next/navigation";

import { requireUser } from "@/lib/auth";
import { JobDetail } from "@/components/research/job-detail";

export const instant = false;

export const metadata = {
    title: "Research details",
};

export default async function ResearchDetailPage({
    params,
}: {
    params: Promise<{ id: string }>;
}) {
    const user = await requireUser();
    const { id } = await params;

    if (
        !/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(id)
    ) {
        notFound();
    }

    return (
        <JobDetail
            key={`${user.id}:${id}`}
            userId={user.id}
            jobId={id}
        />
    );
}