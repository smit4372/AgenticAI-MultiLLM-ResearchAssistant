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
├── test_critic.py
├── test_llm.py
├── test_orchestrator.py
├── test_planner.py
├── test_retriever.py
├── test_schemas.py
├── test_summarizer.py
├── test_writer.py
├── requirements.txt
├── .env.example
├── .gitignore
├── WrittenAnalysys.pdf
└── readme.md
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

10. **Testing infrastructure** — Existing tests are standalone scripts.
    Some combine offline scenarios with live API calls, and some failure
    conditions do not produce a failing process exit code.

11. **Observability** — Execution traces are available, but systematic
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

## Testing

The existing application contains eight legacy test scripts covering
data contracts, JSON parsing, individual agents, and orchestration.

### Offline Smoke Tests

The following scripts have been inspected and can be executed without
intentionally calling external APIs:

```bash
python test_schemas.py
python test_orchestrator.py
```

### Test Baseline

| Component | Offline scenarios |
|---|---:|
| LLM wrapper | 4 |
| Schemas | 5 |
| Planner | 3 |
| Retriever | 2 |
| Summarizer | 4 |
| Critic | 5 |
| Writer | 3 |
| Orchestrator | 5 |
| Total | 31 |

All 31 existing offline scenarios were executed during the initial
engineering audit, with no reported failures.

The remaining six test scripts contain both offline and live scenarios.
Running them directly may generate external HTTP requests or incur
OpenAI API charges.

These are legacy script-based scenarios, not standardized pytest test
results or code coverage measurements.

Migration to pytest, separation of live integration tests, improved
assertions, and continuous integration are planned for Milestone 2.