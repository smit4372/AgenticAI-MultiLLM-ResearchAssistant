# AutoResearch 2.0

**An asynchronous, multi-agent AI research platform with a secure REST API and a fault-aware background execution pipeline.**

AutoResearch decomposes a research question into smaller questions, retrieves external evidence, extracts facts, critiques the findings, and generates a source-attributed Markdown report. Originally a Python CLI, the project now includes a FastAPI backend, persistent research jobs, asynchronous workers, authentication, and usage controls.

[![CI](https://github.com/smit4372/AgenticAI-MultiLLM-ResearchAssistant/actions/workflows/ci.yml/badge.svg)](https://github.com/smit4372/AgenticAI-MultiLLM-ResearchAssistant/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.14.7-3776AB)
![FastAPI](https://img.shields.io/badge/FastAPI-REST_API-009688)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-4169E1)
![Redis](https://img.shields.io/badge/Redis-7.4-DC382D)
![Celery](https://img.shields.io/badge/Celery-Workers-37814A)

> **Status:** M1–M5 complete. M6 in progress: the full stack runs locally with Docker Compose and is smoke-tested in CI; public deployment is not yet done. Formal benchmarking (M7) is upcoming.

## Contents

- [Research Workspace](#research-workspace)
- [Features](#features)
- [Architecture](#architecture)
- [Quick start](#quick-start)
- [API usage](#api-usage)
- [CLI usage](#cli-usage)
- [Reliability and security](#reliability-and-security)
- [Testing and continuous integration](#testing-and-continuous-integration)
- [Verified results](#verified-results)
- [Project structure](#project-structure)
- [Limitations and roadmap](#limitations-and-roadmap)

## Research Workspace

AutoResearch provides a responsive web interface for submitting
research questions, monitoring asynchronous execution, and reading
structured AI-generated reports.

### Frontend Features

- Next.js App Router with React and TypeScript.
- Responsive interface built with Tailwind CSS.
- Account registration, login, logout and protected routes.
- HTTP-only session cookies and origin-based CSRF protection.
- Server-side backend-for-frontend (BFF) architecture.
- Research submission, history, search and status filtering.
- Automatic job-status polling with TanStack Query.
- Database-derived research statistics.
- Markdown report rendering with source hyperlinks.
- Clipboard copying and Markdown file downloads.
- Loading, empty, error and expired-session states.
- Responsive desktop navigation and mobile layouts.

### Frontend Architecture

```mermaid
flowchart TD
    A[Browser - React UI] --> B[Next.js Route Handlers]
    B --> C[FastAPI REST API]
    C --> D[(PostgreSQL)]
    C --> E[(Redis)]
    E --> F[Celery Research Worker]
    E --> G[Celery Maintenance Worker]
    H[Celery Beat] --> E
    F --> I[Multi-Agent Research Engine]
    F --> D
    G --> D
```

The browser communicates with same-origin Next.js endpoints.
Next.js stores authentication tokens in HTTP-only cookies and
forwards authenticated requests to FastAPI.

FastAPI remains responsible for authentication, authorization,
job ownership, rate limits and research quotas.

### Running the Frontend

Requires Node.js 24 and npm. The exact Node.js version is
recorded in `.nvmrc`.

From the repository root:

```bash
nvm use
cd frontend
npm ci
cp .env.example .env.local
npm run dev
```

Configure the frontend environment:

```dotenv
BACKEND_URL=http://127.0.0.1:8000
APP_ORIGIN=http://localhost:3000
```

Start PostgreSQL, Redis, FastAPI and the research worker using
the backend setup instructions.

Open http://localhost:3000 to access AutoResearch.

### Frontend Testing

```bash
cd frontend
npm ci
npx playwright install chromium

npx eslint .
npm run typecheck
npm run test:e2e
npm run build
```

Playwright starts an isolated mock backend and Next.js test server.
The tests do not require OpenAI credentials or execute paid research.

Browser tests cover:

- Landing page navigation.
- Protected route redirection.
- Registration, login and session persistence.
- Invalid credential handling.
- Logout and session removal.
- Research submission, polling and report downloads.
- Cross-origin mutation rejection.
- Mobile navigation and horizontal overflow.

## Latest Verified Engineering Results

| Metric | Result |
|---|---:|
| Backend automated tests (M4 Linux CI) | 180 passed |
| Frontend browser tests (local) | 8 passed |
| Total verified automated test cases | 188 |
| Backend statement and branch coverage | 96.13% |
| Backend minimum coverage requirement | 80% |
| Frontend production build | Passed |
| Observed frontend submission response | 50 ms |
| Live frontend-initiated research execution | 88.47 seconds |
| Generated report length | 4,110 characters |
| Duplicate task handling time | 3.47 ms |

The live duplicate-delivery verification submitted two task
messages for the same research job. One executed the research
pipeline successfully, while the duplicate was skipped.

Latency figures represent individual observed executions,
not statistically aggregated performance benchmarks.

## Features

- Five specialized research agents with a bounded critique and retrieval loop.
- Wikipedia and DuckDuckGo Instant Answer retrieval, structured agent messages, and Markdown reports with source references.
- Versioned REST API with Pydantic validation and interactive OpenAPI documentation.
- PostgreSQL-backed research jobs, user accounts, execution attempts, and reports; Alembic schema migrations.
- Asynchronous Celery execution through Redis, with database-backed recovery and periodic maintenance.
- Atomic job claims, execution-token fencing, and attempt-specific artifact directories.
- Argon2id password hashing, signed JWT access tokens, and owner-scoped job access.
- Redis-backed request throttling and persistent per-user daily research quotas.
- Offline unit and API tests, real PostgreSQL integration tests, Redis verification, and automated CI quality gates.

## Architecture

```mermaid
flowchart LR
    C[API client] --> A[FastAPI / Pydantic]
    A --> P[(PostgreSQL)]
    A --> R[(Redis)]
    B[Celery Beat] --> R
    R --> W[Research worker]
    R --> M[Maintenance worker]
    W --> E[Multi-agent research engine]
    E --> O[OpenAI API]
    E --> S[Wikipedia / DuckDuckGo]
    W --> P
    W --> F[Markdown reports / JSON traces]
    M --> P
    M --> R
```

PostgreSQL is the authoritative store for job state and report content. Redis acts as the Celery message broker and rate-limit counter store; Celery result storage is disabled. The API, research worker, maintenance worker, and scheduler share a modular Python codebase rather than independent microservices.

### Research engine

```mermaid
flowchart TD
    Q[Research question] --> PL[Planner]
    PL --> R[Retriever]
    R --> S[Summarizer]
    S --> C[Critic]
    C --> D{More research needed and loop budget remains?}
    D -->|Yes| R
    D -->|No| W[Writer]
    W --> O[Source-attributed Markdown report]
```

| Agent | Responsibility |
|---|---|
| Planner | Decomposes the question into sub-questions, keywords, and scope. |
| Retriever | Fetches external search evidence without an LLM call. |
| Summarizer | Extracts source-attributed facts from retrieved snippets. |
| Critic | Identifies gaps and contradictions and recommends follow-up research. |
| Writer | Synthesizes findings into a Markdown report. |

The orchestrator controls the bounded retrieval loop (maximum two iterations). Internal message contracts use `TypedDict` plus custom runtime checks; API contracts use Pydantic. The JSON wrapper strips common Markdown fences and can request one fresh response after a parse failure. The Writer returns Markdown rather than JSON. These mechanisms improve structure and testability, but do not guarantee factual correctness or complete schema compliance.

## Quick start

### Run everything with Docker Compose

Requires Docker with Compose v2. Copy `.env.example` to `.env` and set
`POSTGRES_PASSWORD`, `JWT_SECRET_KEY` and `OPENAI_API_KEY`.

```bash
docker compose up -d --build --wait
```

| Service | URL / role |
|---|---|
| Frontend | http://localhost:3001 |
| API (Swagger) | http://127.0.0.1:8001/docs |
| migrate | One-off `alembic upgrade head`; must exit 0 |
| research-worker / maintenance-worker / beat | Celery processes from the same backend image |

Stop your locally running Celery workers and Beat first: two sets of workers on
the same Redis queue can execute jobs twice. Stop with `docker compose stop`;
`docker compose down -v` **deletes the database volume**.

### Prerequisites

- Python 3.14.7 (verified local version)
- Git and Docker with Docker Compose
- An OpenAI API key with available credits **only for live research**

Local development has been verified on macOS ARM64. Earlier backend CI passed on Linux; the current M4 CI run is pending a dependency fix.

### 1. Install dependencies

```bash
git clone https://github.com/smit4372/AgenticAI-MultiLLM-ResearchAssistant.git
cd AgenticAI-MultiLLM-ResearchAssistant
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
```

### 2. Configure local environment

```bash
cp -n .env.example .env
chmod 600 .env
```

Edit `.env` using the following example. Replace placeholders with your own values; use a URL-safe database password or percent-encode it inside the connection URLs.

```dotenv
OPENAI_API_KEY=
POSTGRES_USER=autoresearch
POSTGRES_PASSWORD=replace_with_local_password
POSTGRES_DB=autoresearch
DATABASE_URL=postgresql+psycopg://autoresearch:replace_with_local_password@127.0.0.1:5433/autoresearch
TEST_DATABASE_URL=postgresql+psycopg://autoresearch:replace_with_local_password@127.0.0.1:5433/autoresearch_test
REDIS_URL=redis://127.0.0.1:6379/0
JWT_SECRET_KEY=
JWT_ACCESS_TOKEN_MINUTES=30
```

Generate a random JWT signing secret locally and paste it into `.env`:

```bash
python -c 'import secrets; print(secrets.token_hex(32))'
```

Set `OPENAI_API_KEY` before running live research. Never commit `.env`, real tokens, API keys, or generated private reports. The Compose services are bound to localhost; the example Redis instance is not configured for public access.

### 3. Start PostgreSQL and Redis

```bash
docker compose up -d --wait
docker compose ps
python -m alembic upgrade head
```

PostgreSQL is published on local port `5433` and Redis on `6379`. Named Docker volumes preserve data between normal restarts.

### 4. Start the API and workers

Run each process from the repository root in a separate terminal with the virtual environment activated.

**API**

```bash
python -m uvicorn app.main:app --reload
```

**Research worker**

```bash
python -m celery -A app.workers.celery_app:celery_app \
    worker --loglevel=INFO --pool=prefork --concurrency=1 \
    --queues=research --hostname=research@%h
```

**Maintenance worker (for automatic recovery)**

```bash
python -m celery -A app.workers.celery_app:celery_app \
    worker --loglevel=INFO --pool=solo --concurrency=1 \
    --queues=maintenance --hostname=maintenance@%h
```

**Scheduler (optional for basic API use; required for automatic recovery)**

```bash
python -m celery -A app.workers.celery_app:celery_app beat --loglevel=INFO
```

Run only one Beat scheduler. Inspect previously submitted pending and running jobs before starting workers or the scheduler: queued or recovered jobs can initiate paid LLM requests. Use prefork for research tasks requiring process-level time limits; the solo pool does not provide equivalent enforcement.

Open [Swagger UI](http://127.0.0.1:8000/docs) or [ReDoc](http://127.0.0.1:8000/redoc). The liveness endpoint is `http://127.0.0.1:8000/health`; it does not certify database or broker health.

To shut down, stop Beat, stop the workers gracefully after active jobs finish, stop Uvicorn, and run `docker compose stop`. Do not remove volumes unless you intentionally want to delete stored data.

## API usage

| Method | Endpoint | Purpose | Success |
|---|---|---|---|
| GET | `/` | Application information | 200 |
| GET | `/health` | Application liveness | 200 |
| POST | `/api/v1/auth/register` | Register an account | 201 |
| POST | `/api/v1/auth/login` | Obtain access token (form data) | 200 |
| GET | `/api/v1/auth/me` | Current authenticated user | 200 |
| POST | `/api/v1/jobs` | Create a pending job | 201 |
| GET | `/api/v1/jobs` | List owned jobs | 200 |
| GET | `/api/v1/jobs/{id}` | Retrieve job status | 200 |
| POST | `/api/v1/jobs/{id}/execute` | Submit background execution | 202 |
| GET | `/api/v1/jobs/{id}/report` | Retrieve completed report | 200 |

All research endpoints and `/auth/me` require `Authorization: Bearer <token>`.

### Example workflow

In Swagger UI, register a disposable local account, click **Authorize**, enter the account email as the username and its password, and use the jobs endpoints. Alternatively, use `curl` (the examples below use dummy local credentials; do not reuse them elsewhere).

```bash
BASE=http://127.0.0.1:8000/api/v1

curl -sS -X POST "$BASE/auth/register" \
    -H 'Content-Type: application/json' \
    -d '{"email":"demo@example.com","password":"LocalDemoPassword123!"}'

TOKEN=$(curl -fsS -X POST "$BASE/auth/login" \
    --data-urlencode 'username=demo@example.com' \
    --data-urlencode 'password=LocalDemoPassword123!' \
    | python -c 'import json,sys; print(json.load(sys.stdin)["access_token"])')

JOB_ID=$(curl -fsS -X POST "$BASE/jobs" \
    -H "Authorization: Bearer $TOKEN" \
    -H 'Content-Type: application/json' \
    -d '{"question":"How do Redis and PostgreSQL complement each other?"}' \
    | python -c 'import json,sys; print(json.load(sys.stdin)["id"])')
```

Submit once (requires the research worker and may incur OpenAI charges):

```bash
curl -i -X POST "$BASE/jobs/$JOB_ID/execute" \
    -H "Authorization: Bearer $TOKEN"
```

Poll job status, then retrieve the report once the status is `completed`:

```bash
curl -sS "$BASE/jobs/$JOB_ID" \
    -H "Authorization: Bearer $TOKEN"

curl -sS "$BASE/jobs/$JOB_ID/report" \
    -H "Authorization: Bearer $TOKEN"
```

The API acknowledges task publication with HTTP 202; the returned status may still be `pending`. Creating a job alone does not trigger research. The usual lifecycle is `pending → running → completed/failed`; recovery may return a stale running job to pending for another attempt.

| Error | Meaning |
|---|---|
| 401 | Missing, invalid, or expired credentials |
| 404 | Missing job, inaccessible job, or missing report |
| 409 | Invalid job state, report not ready, or duplicate account |
| 422 | Request validation failed |
| 429 | Request rate limit or daily quota exceeded |
| 503 | Rate limiter or task broker unavailable |

If task publication returns 503 with `execution request saved`, the job remains eligible for automatic redispatch. Do not assume the execution was canceled.

### Artifacts

Background executions save artifacts under `outputs/<job-uuid>/<execution-token>/`, including a Markdown report and a JSON execution trace. The report is also persisted in PostgreSQL and is available through the authenticated API. Legacy ownerless jobs are retained but hidden from user endpoints and excluded from scheduled recovery.

## CLI usage

The original standalone CLI remains available; it does not require PostgreSQL, Redis, or a user account. Live CLI runs still require an OpenAI API key and internet access. The API's user quotas do not apply to direct CLI use.

```bash
python main.py --help
python main.py "How does CRISPR work?"
python main.py "How does CRISPR work?" --verbose
python main.py "How does CRISPR work?" --writer-model gpt-4o-mini
python main.py --run-samples
```

CLI outputs use `outputs/<question-slug>.md` and `outputs/run_trace_<question-slug>.json`. Running the sample batch may make multiple paid API requests.

## Reliability and security

### Execution safeguards

| Policy | Initial value |
|---|---:|
| OpenAI SDK request timeout | 30 seconds |
| Maximum SDK retries per logical request | 2 |
| Worker soft / hard limits | 240 / 300 seconds |
| Redis visibility timeout | 600 seconds |
| Stale running-job threshold | 360 seconds |
| Pending-job redispatch interval | 120 seconds |
| Recovery scan interval | 30 seconds |
| Maximum execution attempts per job | 2 |

These are development policy defaults, not measured optimal settings. SDK request timeout is not a whole-job wall-clock guarantee; JSON repair can issue another logical request.

- **Atomic claiming:** A conditional database UPDATE allows a pending job to be claimed only once per attempt.
- **Fencing:** Final status and report updates require the current execution token, preventing obsolete workers from overwriting a newer attempt's database outcome.
- **Persistent dispatch:** Execution intent is committed before publishing to Redis. Maintenance scans redispatch eligible pending jobs if needed. This is a simplified database-backed recovery mechanism, not a full transactional outbox.
- **Crash recovery:** Stale running jobs with remaining attempts become pending; exhausted jobs become failed. PostgreSQL row locking and `SKIP LOCKED` coordinate pending-job dispatch scans.
- **Acknowledgment:** Research tasks use late acknowledgment. Duplicate messages remain possible; database claims and fencing protect the stored outcome, not exactly-once external API calls.

### Authentication and usage protection

| Operation | Limit |
|---|---|
| Registration | 5 requests/hour/IP |
| Login | 10 requests/minute/IP |
| Job creation | 20 requests/hour/user |
| New research submissions | 5 jobs/UTC calendar day/user |
| JWT access token | 30 minutes by default |

Passwords are hashed using Argon2id; JWT verification checks the signing algorithm, issuer, audience, expiration, and subject. Owner-scoped database queries prevent cross-user job and report access. Rate limits use atomic Redis Lua scripts and fail closed when Redis is unavailable. Daily quota checks serialize competing requests with PostgreSQL user-row locks; repeated submissions of the same job do not consume another allocation.

## Testing and continuous integration

Install development dependencies:

```bash
python -m pip install -r requirements-dev.txt
```

Run lint and formatting checks, then the offline test suite:

```bash
ruff check agents core app main.py tests scripts
ruff format --check agents core app main.py tests scripts
python -m pytest tests/ -q -m 'not postgres'
```

### Real PostgreSQL tests

Start Docker Compose and create the dedicated test database once if it does not exist:

```bash
docker compose up -d --wait
docker compose exec postgres psql -U autoresearch -d postgres \
    -c 'CREATE DATABASE autoresearch_test;'
```

If PostgreSQL reports that the database already exists, continue. Set `TEST_DATABASE_URL` in `.env` to the dedicated local test database, then migrate that database:

```bash
DATABASE_URL="$(python -c 'from dotenv import dotenv_values; print(dotenv_values(".env")["TEST_DATABASE_URL"])')" \
    python -m alembic upgrade head
```

Run the full automated suite:

```bash
RUN_POSTGRES_TESTS=1 python -m pytest tests/ -q \
    --cov=agents --cov=core --cov=app \
    --cov-report=term-missing --cov-fail-under=80
```

Run the separate real Redis verification script:

```bash
python -m scripts.verify_rate_limit
```

The script checks allowed and blocked requests, counter values, and key expiration, and removes its temporary key afterward. Automated tests mock external research calls and do not require paid LLM requests. Ordinary Python network access is guarded during tests; native database connections are not a general network sandbox.

GitHub Actions is configured to provision PostgreSQL and Redis, install pinned dependencies, lint and format-check the code, apply migrations, verify Redis rate limiting, and run pytest with an 80% combined coverage gate. See the [workflow history](https://github.com/smit4372/AgenticAI-MultiLLM-ResearchAssistant/actions) for actual run status.

## Verified results
| Metric | Verified result |
|---|---:|
| Automated tests passed | 180 |
| Linux CI statement and branch coverage | 96.13% |
| Minimum coverage threshold | 80% |
| CI test execution time | 3.64 seconds |
| Complete CI workflow duration | 54 seconds |
| Live asynchronous research execution | 81.00 seconds |
| Ruff violations | 0 |

### Automated testing

| Milestone / check | Observed result |
|---|---|
| M2: agent and engine tests | 88 passed; 99.80% combined coverage |
| M3: API and database tests | 122 passed; 97.62% combined coverage |
| M4: latest complete local suite | 178 passed; 96.67% combined coverage; 1.93 s |
| Subsequent PostgreSQL quota test | 1 passed; 0.16 s |
| Real Redis verification | 3 allowed, fourth blocked; counter and TTL verified |
| Prefork timeout probe | Soft limit at 3 s, hard limit at 5 s; child killed and replaced |

Coverage scope expanded from `agents` and `core` in M2 to `agents`, `core`, and `app` in later milestones. Counts and coverage are local observations, not estimates. The final recovery test and complete M4 Linux CI result are pending confirmation; the 180-test target is not represented as an achieved result.

### Live research observations

| Metric | CLI baseline | Asynchronous worker |
|---|---:|---:|
| Research topic | Transformer architecture | Redis and PostgreSQL |
| Observed elapsed time | 79.15 s | 80.996 s |
| Outcome | Report and trace generated | Job completed; report and trace generated |
| Report size | 4,047 bytes | Not measured |
| Trace size | 69,798 bytes | Not measured |

The CLI baseline was recorded on November 27, 2026; the live asynchronous run was recorded on December 12, 2026. These are individual executions on different questions, not a controlled performance comparison. Asynchronous execution removes the need to hold the HTTP request open during research; HTTP submission latency, research quality, token usage, and cost improvements have not yet been quantified.

## Project structure

```text
AutoResearch/
├── agents/                 # Planner, retriever, summarizer, critic, writer
├── core/
│   ├── llm.py              # OpenAI wrapper and JSON repair
│   ├── schemas.py          # Internal agent contracts
│   └── orchestrator.py     # Research pipeline
├── app/
│   ├── main.py             # FastAPI application
│   ├── schemas.py          # API request and response models
│   ├── db/
│   │   ├── models.py       # SQLAlchemy models
│   │   └── session.py      # Engine and session management
│   ├── routers/
│   │   ├── auth.py
│   │   └── jobs.py
│   ├── security/
│   │   ├── dependencies.py
│   │   ├── passwords.py
│   │   ├── tokens.py
│   │   └── rate_limit.py
│   ├── services/
│   │   ├── auth.py
│   │   ├── jobs.py
│   │   ├── research.py
│   │   └── recovery.py
│   └── workers/
│       ├── celery_app.py
│       └── tasks.py
├── alembic/                # Schema migrations
├── scripts/
│   └── verify_rate_limit.py
├── tests/
│   ├── unit/
│   ├── integration/
│   └── conftest.py
├── .github/workflows/ci.yml
├── main.py                 # Standalone CLI
├── compose.yaml
├── alembic.ini
├── pyproject.toml
├── requirements.txt
├── requirements-dev.txt
├── .env.example
└── readme.md
```

Package initializers and generated files are omitted for clarity. The `outputs/` directory, local credentials, and virtual environments are excluded from Git.

## Limitations and roadmap

### Current limitations

- Retrieval is limited to Wikipedia and DuckDuckGo Instant Answers; results can be sparse, and long extracts are truncated.
- Generated citations and claims are not independently verified. Internal runtime validation is not exhaustive; the critic receives a flat fact list rather than explicit sub-question attribution.
- Research runs are independent; there is no cross-run memory, formal quality evaluation, or comprehensive token/cost observability yet.
- Duplicate task publication is possible. Recovery does not guarantee exactly-once delivery or exactly-once paid API calls. Actual worker termination has been verified separately from database recovery; unattended crash-to-recovery through Beat and Redis still needs deployment verification.
- Per-user quotas are not a global spending cap. Public registration, proxy trust, repeated execution submission throttling, and deployment-wide abuse controls need further hardening.
- Access tokens are short-lived; refresh tokens, password reset, email verification, and token revocation are not implemented.
- The API and workers currently run as local processes; production HTTPS, deployment configuration, and production monitoring are not yet provided.
- A job can complete with zero retrieved facts and isn't flagged yet (tracked for M7).

### Roadmap

| Milestone | Scope | Status |
|---|---|---|
| M1 | Reproducibility and credential hygiene | Complete |
| M2 | Automated testing and CI | Complete |
| M3 | FastAPI and PostgreSQL persistence | Complete |
| M4 | Background workers, recovery, authentication, quotas | Complete |
| M5 | Next.js / TypeScript dashboard | Complete |
| M6 | Containerization and deployment | In progress — local Compose and CI smoke test done; deployment pending |
| M7 | Quality, latency, cost, concurrency and recovery benchmarks | Planned |
| M8 | Demo, portfolio and quantified engineering evidence | Planned |

The next phase will provide a browser interface for submitting research, polling progress, and viewing reports. Formal benchmarking will compare research quality, latency, cost, and failure recovery using a reproducible workload before making performance or quality claims.