import {
  BrainCircuit,
  Layers3,
  ShieldCheck,
  Workflow,
} from "lucide-react";
import Link from "next/link";

const features = [
  {
    title: "Multi-agent intelligence",
    description:
      "Five specialized agents collaborate to investigate complex research questions.",
    icon: BrainCircuit,
  },
  {
    title: "Background research",
    description:
      "Submit research and let independent workers process your requests.",
    icon: Workflow,
  },
  {
    title: "Private workspace",
    description:
      "Authenticated accounts and isolated research reports.",
    icon: ShieldCheck,
  },
];

export default function Home() {
  return (
    <main className="min-h-screen">
      <header className="border-b border-border">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-5">
          <div className="flex items-center gap-3">
            <div className="rounded-xl bg-primary/10 p-2 text-primary">
              <BrainCircuit size={24} />
            </div>

            <span className="text-lg font-semibold">
              AutoResearch
            </span>
          </div>

          <div className="flex items-center gap-3">
            <Link
              href="/login"
              className="text-sm font-medium text-muted hover:text-foreground"
            >
              Sign in
            </Link>

            <Link
              href="/register"
              className="rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-background hover:bg-primary-hover"
            >
              Get started
            </Link>
          </div>
        </div>
      </header>

      <section className="mx-auto max-w-6xl px-6 pb-20 pt-24 text-center sm:pt-32">
        <div className="mx-auto mb-6 inline-flex items-center gap-2 rounded-full border border-primary/20 bg-primary/5 px-4 py-2 text-sm text-primary">
          <Layers3 size={16} />
          Multi-agent research platform
        </div>

        <h1 className="mx-auto max-w-4xl text-4xl font-bold tracking-tight sm:text-6xl">
          Complex questions.
          <span className="mt-2 block text-primary">
            Comprehensive research.
          </span>
        </h1>

        <p className="mx-auto mt-6 max-w-2xl text-base leading-relaxed text-muted sm:text-lg">
          An intelligent research workspace powered by
          five specialized AI agents that plan, retrieve,
          analyze, critique, and synthesize information
          into structured reports.
        </p>

        <div className="mt-8 flex flex-wrap justify-center gap-3">
          <Link
            href="/register"
            className="rounded-lg bg-primary px-6 py-3 text-sm font-semibold text-background hover:bg-primary-hover"
          >
            Start researching
          </Link>

          <Link
            href="/dashboard"
            className="rounded-lg border border-border bg-surface px-6 py-3 text-sm font-medium hover:border-primary/40"
          >
            Open dashboard
          </Link>
        </div>

        <div className="mt-10 flex flex-wrap justify-center gap-3 text-sm text-muted">
          {[
            "FastAPI",
            "Next.js",
            "PostgreSQL",
            "Redis",
            "Celery",
          ].map((technology) => (
            <span
              key={technology}
              className="rounded-lg border border-border bg-surface px-4 py-2"
            >
              {technology}
            </span>
          ))}
        </div>

        <div className="mt-20 grid gap-5 text-left md:grid-cols-3">
          {features.map((feature) => (
            <article
              key={feature.title}
              className="rounded-2xl border border-border bg-surface p-6 transition-colors hover:border-primary/40"
            >
              <feature.icon
                size={26}
                className="mb-5 text-primary"
              />

              <h2 className="mb-3 text-lg font-semibold">
                {feature.title}
              </h2>

              <p className="text-sm leading-relaxed text-muted">
                {feature.description}
              </p>
            </article>
          ))}
        </div>
      </section>

      <footer className="border-t border-border py-6 text-center text-sm text-muted">
        AutoResearch · Built for deeper exploration
      </footer>
    </main>
  );
}