import { requireUser } from "@/lib/auth";

import { ResearchDashboard } from "@/components/research/research-dashboard";

export const instant = false;

export const metadata = {
    title: "Research dashboard",
};

export default async function DashboardPage() {
    const user = await requireUser();

    return (
        <ResearchDashboard
            key={user.id}
            userId={user.id}
        />
    );
}