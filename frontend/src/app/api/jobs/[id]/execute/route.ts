import { verifyOrigin } from "@/lib/api-utils";
import {
    authenticatedFetch,
    invalidJobId,
    isValidJobId,
} from "@/lib/authenticated-fetch";

export async function POST(
    request: Request,
    { params }: {
        params: Promise<{ id: string }>;
    },
) {
    const originError = verifyOrigin(request);

    if (originError) return originError;

    const { id } = await params;

    if (!isValidJobId(id)) {
        return invalidJobId();
    }

    return authenticatedFetch(
        `/api/v1/jobs/${id}/execute`,
        { method: "POST" },
    );
}