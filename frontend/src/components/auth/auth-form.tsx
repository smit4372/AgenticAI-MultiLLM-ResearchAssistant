"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import {
    BrainCircuit,
    Eye,
    EyeOff,
    LoaderCircle,
    ArrowRight,
    AlertCircle,
} from "lucide-react";
import { useQueryClient } from "@tanstack/react-query";

import { apiRequest } from "@/lib/api-client";

export function AuthForm({
    mode,
}: {
    mode: "login" | "register";
}) {
    const router = useRouter();
    const queryClient = useQueryClient();

    const isRegister = mode === "register";

    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [showPassword, setShowPassword] =
        useState(false);
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);

    async function handleSubmit(
        event: FormEvent<HTMLFormElement>,
    ) {
        event.preventDefault();

        if (loading) return;

        setError("");
        setLoading(true);

        try {
            await apiRequest(
                `/api/auth/${mode}`,
                {
                    method: "POST",
                    body: JSON.stringify({
                        email,
                        password,
                    }),
                },
            );

            if (isRegister) {
                router.replace("/login?registered=1");
            } else {
                queryClient.clear();
                router.replace("/dashboard");
            }

            router.refresh();
        } catch (err) {
            setError(
                err instanceof Error
                    ? err.message
                    : "Unable to complete the request.",
            );
        } finally {
            setLoading(false);
        }
    }

    return (
        <main className="flex min-h-screen items-center justify-center px-6 py-12">
            <div className="w-full max-w-md">
                <Link
                    href="/"
                    className="mb-10 flex items-center justify-center gap-3"
                >
                    <div className="rounded-xl bg-primary/10 p-3 text-primary">
                        <BrainCircuit size={28} />
                    </div>

                    <span className="text-xl font-semibold">
                        AutoResearch
                    </span>
                </Link>

                <section className="rounded-2xl border border-border bg-surface p-8">
                    <h1 className="text-2xl font-bold">
                        {isRegister
                            ? "Create your account"
                            : "Welcome back"}
                    </h1>

                    <p className="mt-2 text-sm text-muted">
                        {isRegister
                            ? "Create your private AI research workspace."
                            : "Sign in to your research workspace."}
                    </p>

                    <form
                        onSubmit={handleSubmit}
                        className="mt-8 space-y-5"
                    >
                        <div>
                            <label
                                htmlFor="email"
                                className="mb-2 block text-sm font-medium"
                            >
                                Email address
                            </label>

                            <input
                                id="email"
                                type="email"
                                autoComplete="email"
                                required
                                maxLength={254}
                                value={email}
                                disabled={loading}
                                onChange={(event) =>
                                    setEmail(event.target.value)
                                }
                                placeholder="you@example.com"
                                className="w-full rounded-lg border border-border bg-background px-4 py-3 text-sm placeholder:text-muted"
                            />
                        </div>

                        <div>
                            <label
                                htmlFor="password"
                                className="mb-2 block text-sm font-medium"
                            >
                                Password
                            </label>

                            <div className="relative">
                                <input
                                    id="password"
                                    type={
                                        showPassword
                                            ? "text"
                                            : "password"
                                    }
                                    autoComplete={
                                        isRegister
                                            ? "new-password"
                                            : "current-password"
                                    }
                                    required
                                    minLength={
                                        isRegister ? 12 : undefined
                                    }
                                    maxLength={128}
                                    value={password}
                                    disabled={loading}
                                    onChange={(event) =>
                                        setPassword(event.target.value)
                                    }
                                    placeholder="Enter your password"
                                    className="w-full rounded-lg border border-border bg-background px-4 py-3 pr-12 text-sm placeholder:text-muted"
                                />

                                <button
                                    type="button"
                                    aria-label={
                                        showPassword
                                            ? "Hide password"
                                            : "Show password"
                                    }
                                    onClick={() =>
                                        setShowPassword(
                                            !showPassword,
                                        )
                                    }
                                    className="absolute right-3 top-1/2 -translate-y-1/2 text-muted"
                                >
                                    {showPassword ? (
                                        <EyeOff size={18} />
                                    ) : (
                                        <Eye size={18} />
                                    )}
                                </button>
                            </div>

                            {isRegister && (
                                <p className="mt-2 text-xs text-muted">
                                    Use at least 12 characters.
                                </p>
                            )}
                        </div>

                        {error && (
                            <div
                                role="alert"
                                className="flex items-start gap-2 rounded-lg border border-danger/20 bg-danger/5 p-3 text-sm text-danger"
                            >
                                <AlertCircle
                                    size={18}
                                    className="shrink-0"
                                />
                                {error}
                            </div>
                        )}

                        <button
                            type="submit"
                            disabled={loading}
                            className="flex w-full items-center justify-center gap-2 rounded-lg bg-primary px-4 py-3 text-sm font-semibold text-background transition-colors hover:bg-primary-hover disabled:opacity-50"
                        >
                            {loading ? (
                                <LoaderCircle
                                    size={18}
                                    className="animate-spin"
                                />
                            ) : (
                                <>
                                    {isRegister
                                        ? "Create account"
                                        : "Sign in"}

                                    <ArrowRight size={16} />
                                </>
                            )}
                        </button>
                    </form>

                    <p className="mt-6 text-center text-sm text-muted">
                        {isRegister
                            ? "Already have an account?"
                            : "Don't have an account?"}{" "}

                        <Link
                            href={
                                isRegister
                                    ? "/login"
                                    : "/register"
                            }
                            className="font-medium text-primary hover:underline"
                        >
                            {isRegister
                                ? "Sign in"
                                : "Create account"}
                        </Link>
                    </p>
                </section>

                <p className="mt-6 text-center text-xs text-muted">
                    Your research is private to your account.
                </p>
            </div>
        </main>
    );
}