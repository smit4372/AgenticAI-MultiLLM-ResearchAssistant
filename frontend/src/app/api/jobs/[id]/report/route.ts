import {
    authenticatedFetch,
    invalidJobId,
    isValidJobId,
} from "@/lib/authenticated-fetch";

export async function GET(
    request: Request,
    { params }: {
        params: Promise<{ id: string }>;
    },
) {
    const { id } = await params;

    if (!isValidJobId(id)) {
        return invalidJobId();
    }

    return authenticatedFetch(
        `/api/v1/jobs/${id}/report`,
    );
}