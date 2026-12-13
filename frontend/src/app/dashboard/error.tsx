"use client";

export default function DashboardError({
  reset,
}: {
  error: Error;
  reset: () => void;
}) {
  return (
    <main className="mx-auto max-w-xl px-6 py-16">
      <h1 className="text-2xl font-bold">
        Unable to load workspace
      </h1>

      <p className="mt-3 text-muted">
        The backend may be temporarily unavailable.
      </p>

      <button
        onClick={reset}
        className="mt-6 rounded-lg bg-primary px-4 py-3 font-medium text-background"
      >
        Try again
      </button>
    </main>
  );
}