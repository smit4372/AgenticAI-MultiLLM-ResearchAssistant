"use client";

import {
    useState,
    type FormEvent,
} from "react";

import {
    Sparkles,
    LoaderCircle,
    AlertCircle,
    CheckCircle2,
} from "lucide-react";

import { ApiError } from "@/lib/api-client";

import {
    useCreateJob,
    useExecuteJob,
} from "@/lib/research-queries";

const examples = [
    "Explain the architecture of distributed databases.",
    "Compare transformer and recurrent neural networks.",
    "How do modern recommendation systems work?",
];

export function ResearchForm({
    userId,
    onSessionExpired,
}: {
    userId: string;
    onSessionExpired: () => void;
}) {
    const [question, setQuestion] = useState("");
    const [error, setError] = useState("");
    const [message, setMessage] = useState("");
    const [submitting, setSubmitting] = useState(false);

    const create = useCreateJob(userId);
    const execute = useExecuteJob(userId);

    async function handleSubmit(
        event: FormEvent<HTMLFormElement>,
    ) {
        event.preventDefault();

        if (
            submitting ||
            question.trim().length < 5
        ) {
            return;
        }

        setSubmitting(true);
        setError("");
        setMessage("");

        let jobId: string | undefined;

        try {
            const job = await create.mutateAsync(
                question.trim(),
            );

            jobId = job.id;
            setQuestion("");

            await execute.mutateAsync(jobId);

            setMessage(
                "Research submitted successfully. Track its status below.",
            );
        } catch (err) {
            if (
                err instanceof ApiError &&
                err.status === 401
            ) {
                onSessionExpired();
                return;
            }

            const detail =
                err instanceof Error
                    ? err.message
                    : "Unable to complete your request.";

            setError(
                jobId
                    ? `Your research job was created. ${detail} Check its status in Research History before submitting again.`
                    : `${detail} Check Research History before retrying if the request timed out.`,
            );
        } finally {
            setSubmitting(false);
        }
    }

    return (
        <section
            id="new-research"
            className="scroll-mt-6 rounded-2xl border border-border bg-surface p-5 sm:p-7"
        >
            <h2 className="text-lg font-semibold">
                Start new research
            </h2>

            <p className="mt-2 text-sm text-muted">
                Ask a detailed question and let our five
                research agents investigate it.
            </p>

            <form
                onSubmit={handleSubmit}
                className="mt-5"
            >
                <label
                    htmlFor="research-question"
                    className="sr-only"
                >
                    Research question
                </label>

                <textarea
                    id="research-question"
                    value={question}
                    onChange={(event) =>
                        setQuestion(event.target.value)
                    }
                    placeholder="What would you like to explore?"
                    rows={4}
                    minLength={5}
                    maxLength={2000}
                    required
                    disabled={submitting}
                    className="w-full resize-y rounded-xl border border-border bg-background p-4 text-sm leading-relaxed placeholder:text-muted"
                />

                <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
                    <span className="text-xs text-muted">
                        {question.length}/2000 characters
                    </span>

                    <button
                        type="submit"
                        disabled={
                            submitting ||
                            question.trim().length < 5
                        }
                        className="flex items-center gap-2 rounded-lg bg-primary px-5 py-3 text-sm font-semibold text-background hover:bg-primary-hover disabled:opacity-50"
                    >
                        {submitting ? (
                            <>
                                <LoaderCircle
                                    size={17}
                                    className="animate-spin"
                                />
                                Submitting...
                            </>
                        ) : (
                            <>
                                <Sparkles size={17} />
                                Start research
                            </>
                        )}
                    </button>
                </div>
            </form>

            {error && (
                <div
                    role="alert"
                    className="mt-4 flex items-start gap-2 rounded-lg border border-danger/20 bg-danger/5 p-3 text-sm text-danger"
                >
                    <AlertCircle
                        size={18}
                        className="shrink-0"
                    />
                    {error}
                </div>
            )}

            {message && (
                <div
                    role="status"
                    className="mt-4 flex items-start gap-2 rounded-lg border border-success/20 bg-success/5 p-3 text-sm text-success"
                >
                    <CheckCircle2
                        size={18}
                        className="shrink-0"
                    />
                    {message}
                </div>
            )}

            <div className="mt-6 border-t border-border pt-5">
                <p className="mb-3 text-xs font-medium text-muted">
                    TRY AN EXAMPLE
                </p>

                <div className="flex flex-wrap gap-2">
                    {examples.map((example) => (
                        <button
                            key={example}
                            type="button"
                            disabled={submitting}
                            onClick={() =>
                                setQuestion(example)
                            }
                            className="rounded-lg border border-border px-3 py-2 text-left text-xs text-muted hover:border-primary/40 hover:text-foreground"
                        >
                            {example}
                        </button>
                    ))}
                </div>
            </div>
        </section>
    );
}