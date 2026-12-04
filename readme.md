# AutoResearch
A modular, multi-agent research pipeline that decomposes research questions, retrieves information from external sources, evaluates findings, and generates source-attributed Markdown reports.

# Project Status
AutoResearch 1.0 is a functional Python command-line application. AutoResearch 2.0 is under active development, with the goal of transforming the existing research engine into a tested, reliable, and deployable research application.

Current development focuses on engineering foundations, reproducibility, automated testing, and reliability.

---

## Setup

### Prerequisites

- Python 3.14.7 (verified development environment)
- Git
- An OpenAI API key with available API credits

The current pinned dependencies have been verified on macOS ARM64.
Other Python versions and operating systems have not yet been validated.

### Installation

```bash
git clone https://github.com/smit4372/AgenticAI-MultiLLM-ResearchAssistant.git
cd AgenticAI-MultiLLM-ResearchAssistant

python3 -m venv .venv
source .venv/bin/activate

python -m pip install -r requirements.txt
python -m pip check
```

### Environment Configuration

Create a local environment configuration file:

```bash
cp -n .env.example .env
chmod 600 .env
```

Open `.env` and configure your OpenAI API key:

```dotenv
OPENAI_API_KEY=your_api_key_here
```

Never commit API credentials. The `.env` file is excluded from Git.

### Verify Installation

```bash
python main.py --help
```

The CLI help command does not require a live API request.

Running a research question requires internet access and may incur
OpenAI API charges.

## Usage

```bash
# Single question
python main.py "How does CRISPR work?"

# With verbose logs (see every agent's steps)
python main.py "How does CRISPR work?" --verbose

# Run all 3 sample questions from the assignment
python main.py --run-samples

# Select a model for the Writer agent
python main.py "How does CRISPR work?" --writer-model gpt-4o-mini
```

Output files are saved to the `outputs/` directory:
- `outputs/<question-slug>.md` — the research report
- `outputs/run_trace_<question-slug>.json` — full agent message log

---

## Architecture

```
User question (str)
      │
      ▼
┌─────────────┐
│  AGENT-01   │  Planner — decomposes question into 3-6 sub-questions
│  Planner    │  Output: { sub_questions[], keywords[], scope }
└──────┬──────┘
       │
       │  ┌─────────────────────────────────────────────┐
       │  │  Retrieval loop (max 2 iterations)          │
       ▼  │                                             │
┌─────────────┐                                         │
│  AGENT-02   │  Retriever — fetches Wikipedia + DDG    │
│  Retriever  │  Output: { snippets[{text,url,title}] } │
└──────┬──────┘                                         │
       │                                                │
       ▼                                                │
┌─────────────┐                                         │
│  AGENT-03   │  Summarizer — extracts 3-5 key facts    │
│  Summarizer │  Output: { facts[{claim,url,conf}] }    │
└──────┬──────┘                                         │
       │  (runs once per sub-question)                  │
       ▼                                                │
┌─────────────┐                                         │
│  AGENT-04   │  Critic — reviews ALL facts             │
│  Critic     │  Output: { gaps, contradictions,        │
└──────┬──────┘           requery_needed,               │
       │                  requery_questions }           │
       │  requery_needed=True ───────────────────────── ┘
       │  requery_needed=False (or max loops hit)
       ▼
┌─────────────┐
│  AGENT-05   │  Writer — writes final Markdown report
│  Writer     │  Output: Markdown string (saved to disk)
└─────────────┘
```

### Agent Communication Protocol

Structured inter-agent messages are represented using Python TypedDict
definitions in `core/schemas.py`.

The existing implementation uses a custom `validate()` function to check
required fields, alongside agent-specific validation logic.

TypedDict annotations do not provide automatic runtime type validation.
More comprehensive validation is planned for future development.

The Writer produces a plain Markdown string rather than a JSON object.

---

## Project Structure

```text
AutoResearch/
├── agents/
│   ├── __init__.py
│   ├── planner.py
│   ├── retriever.py
│   ├── summarizer.py
│   ├── critic.py
│   └── writer.py
├── core/
│   ├── __init__.py
│   ├── llm.py
│   ├── schemas.py
│   └── orchestrator.py
├── main.py
├── requirements.txt
├── .env.example
├── .gitignore
├── WrittenAnalysys.pdf
├── readme.md
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── schemas.py
│   ├── db/
│   │   ├── models.py
│   │   └── session.py
│   ├── routers/
│   │   └── jobs.py
│   └── services/
│       ├── jobs.py
│       └── research.py
├── alembic/
│   ├── versions/
│   └── env.py
├── alembic.ini
├── compose.yaml
└── tests/
    ├── unit/
    ├── integration/
    │   ├── test_api.py
    │   ├── test_orchestrator.py
    │   └── test_postgres.py
    └── conftest.py
```

Generated reports and execution traces are stored in `outputs/`.
Local credentials, virtual environments, and generated outputs are
excluded from Git.


## Agent Design Decisions

### Why TypedDict instead of dataclasses or Pydantic?

TypedDict provides lightweight type annotations for dictionary-based
message contracts. These dictionaries can be serialized directly to JSON.

The current implementation supplements these annotations with custom
runtime validation. Pydantic may provide stronger validation as the
application evolves toward a REST API.

### Why is the Retriever the only agent with no LLM call?

The Retriever executes keyword-based searches using external retrieval
services. The Planner is responsible for generating search keywords.

Avoiding additional LLM calls during retrieval reduces model usage and
keeps retrieval logic separate from research planning.

External search results are not guaranteed to remain consistent over time.

### Why does the Critic not enforce the 2-loop limit itself?
Separation of concerns. The Critic answers: *"is more research needed?"*
The Orchestrator answers: *"are we allowed to do more?"* Mixing those
decisions would make both harder to test independently.

### Why `temperature=0.1` for the Summarizer?
The Summarizer's job is faithful extraction — it must report what the
source says, not what it "thinks" the source means. Low temperature
minimises the chance of the LLM paraphrasing facts into inaccuracies.

### safe_parse() retry strategy

The JSON parser attempts to remove Markdown code fences before parsing
the model response.

When parsing fails, a supplied retry function can request a fresh
response once. The chat_json() wrapper uses a lower temperature and an
explicit JSON-only instruction for this retry.

The current implementation does not guarantee recovery from every
malformed response or enforce the complete expected JSON structure.

---

## Known Limitations

1. **Wikipedia + DuckDuckGo only** — Sources are limited to free APIs.
   Paywalled or niche academic sources are not accessible.

2. **DuckDuckGo Instant Answers are sparse** — The DDG API only returns
   an abstract for well-known topics. Many queries return nothing from DDG
   and rely entirely on Wikipedia.

3. **Facts not attributed to sub-questions** — The Critic receives all
   facts as a flat list, without labels indicating which sub-question each
   fact came from. This can make gap detection less precise.

4. **No cross-run memory** — Each run is fully independent. The system
   cannot build on previous research runs.

5. **Token limits on snippets** — Wikipedia extracts are capped at 2000
   characters to stay within model context limits. Long articles are
   truncated and nuanced details may be lost.

6. **Max 2 retrieval loops** — Cost control limits depth. Complex topics
   may need more iterations than the hard cap allows.

7. **Citation correctness** — Generated citations are not independently
   verified for relevance, factual support, or valid Markdown formatting.

8. **Runtime validation** — Existing validation does not comprehensively
   enforce nested data types and structured response constraints.

9. **Execution model** — Research runs synchronously through a CLI.
   There is no REST API, background job queue, authentication, or database
   persistence.

10. **Observability** — Execution traces are available, but systematic
    token consumption, API cost, and per-agent latency measurements are
    not yet implemented.

---

## Engineering Baseline

### Development Environment

| Component | Verified configuration |
|---|---|
| Platform | macOS ARM64 |
| Python | 3.14.7 |
| OpenAI SDK | 3.60.0 |
| Dependency management | 19 pinned packages |
| Default LLM | gpt-4o-mini |
| Baseline commit | 6d99778 |

### Initial Execution Results

Research question:

> Explain the architecture and key innovations of the Transformer model.

| Metric | Observed result |
|---|---|
| Execution date | November 27, 2026 |
| End-to-end elapsed time | 79.15 seconds |
| User CPU time | 1.27 seconds |
| System CPU time | 0.20 seconds |
| Generated Markdown report | 4,047 bytes |
| Generated JSON trace | 69,798 bytes |
| Execution status | Successful |

These measurements represent one live execution, not a statistical
performance benchmark.

Initial report inspection identified limitations in citation formatting,
source relevance, technical depth, and factual precision.

Actual token consumption, API cost, research quality scores, and
concurrent workload performance have not yet been measured.

### Reproducibility

The pinned dependencies were installed in a separate Python virtual
environment on the same development machine. Dependency checks, CLI
startup, and representative offline tests completed successfully,
as reported during local verification.

Cross-platform reproducibility remains unverified.

---

## Backend API

AutoResearch provides a FastAPI REST API backed by PostgreSQL,
with SQLAlchemy ORM and Alembic database migrations.

### Start the Backend

1. Install application dependencies:

   ```bash
   python -m pip install -r requirements.txt
   ```

2. Copy `.env.example` to `.env` and configure the OpenAI API
   key, PostgreSQL credentials, and database URL.

3. Start PostgreSQL:

   ```bash
   docker compose up -d
   ```

4. Apply database migrations:

   ```bash
   python -m alembic upgrade head
   ```

5. Start the API:

   ```bash
   python -m uvicorn app.main:app --reload
   ```

Interactive API documentation is available at
http://127.0.0.1:8000/docs.

### REST Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Application liveness |
| POST | `/api/v1/jobs` | Create a research job |
| GET | `/api/v1/jobs` | List research jobs |
| GET | `/api/v1/jobs/{id}` | Retrieve job status |
| POST | `/api/v1/jobs/{id}/execute` | Execute research |
| GET | `/api/v1/jobs/{id}/report` | Retrieve completed report |

### Job Lifecycle

Pending → Running → Completed / Failed

Jobs and generated reports are persisted in PostgreSQL.
Conditional database updates prevent multiple execution requests
from successfully claiming the same pending job.

Each job uses an isolated output directory identified by its UUID
to prevent collisions between reports and execution traces.

### Current Limitations

- Research execution is synchronous.
- Interrupted executions may leave jobs in the running state.
- Durable background processing and automated retries are not
  implemented yet.
- Authentication and user-level authorization are not implemented.
- The application is intended for local development, not public access.
- Research sources and report quality remain areas for improvement.

---
## Testing and Code Quality

Install development dependencies:

```bash
python -m pip install -r requirements-dev.txt
```

Run offline automated tests:

```bash
python -m pytest tests/ -q -m "not postgres"
```

To run PostgreSQL integration tests, create a dedicated
`autoresearch_test` database, configure `TEST_DATABASE_URL`,
and apply Alembic migrations to that database.

Run the complete test suite:

```bash
RUN_POSTGRES_TESTS=1 python -m pytest tests/ -q \
    --cov=agents \
    --cov=core \
    --cov=app \
    --cov-report=term-missing \
    --cov-fail-under=80
```

### Verified Local Results

| Metric | Result |
|---|---:|
| Automated tests | 122 |
| Passing tests | 122 |
| Combined statement and branch coverage | 97.62% |
| Minimum coverage threshold | 80% |
| Observed test runtime | 0.84 seconds |
| Ruff violations in checked modules | 0 |

Results measured on macOS ARM64 using Python 3.14.7.

The test suite includes mocked agent execution, HTTP retrieval
failure handling, API validation, database persistence,
job lifecycle transitions, PostgreSQL constraints, competing
execution requests, and job-specific output isolation.

GitHub Actions provisions PostgreSQL, applies database migrations,
runs lint and formatting checks, and enforces the coverage threshold.

Automated tests require no paid LLM API requests.

### Continuous Integration

GitHub Actions runs linting, formatting checks, automated tests,
and coverage enforcement on pushes and pull requests targeting main.

The workflow uses a Linux runner and does not require API credentials.