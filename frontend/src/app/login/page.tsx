import { Suspense } from "react";

import { AuthForm } from "@/components/auth/auth-form";

export const metadata = {
    title: "Sign in",
};

type LoginSearchParams = Promise<{
    registered?: string;
}>;

async function RegistrationNotice({
    searchParams,
}: {
    searchParams: LoginSearchParams;
}) {
    const params = await searchParams;

    if (params.registered !== "1") {
        return null;
    }

    return (
        <div
            role="status"
            className="border-b border-success/20 bg-success/5 px-6 py-3 text-center text-sm text-success"
        >
            Account created successfully. You can now sign in.
        </div>
    );
}

export default function LoginPage({
    searchParams,
}: {
    searchParams: LoginSearchParams;
}) {
    return (
        <>
            <Suspense fallback={null}>
                <RegistrationNotice searchParams={searchParams} />
            </Suspense>

            <AuthForm mode="login" />
        </>
    );
}