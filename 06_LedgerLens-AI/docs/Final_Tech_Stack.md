# LedgerLens AI

## Final Technology Stack

**Project:** LedgerLens AI — Autonomous Financial Intelligence & Audit Platform
**By:** Saffronyx.in — *Designing Intelligent Systems That Last.*
**Version:** 1.1 | **Status:** Living document (ADR-11, 07 December 2026; updated in the same change as the code) | **Date:** 06 December 2026
**Supersedes:** the technology sections of the v1.0 documents (removed from the repository). An earlier technology baseline (FastAPI, React, Python 3.11+) was also removed on the owner's instruction; this document follows `CLAUDE.md`.

---

## 1. Authoritative decisions

| Area | Decision | Status |
|---|---|---|
| Language / runtime | Python 3.12.x, constraint `>=3.12,<3.13` | Decided (owner); dependency compatibility confirmed by the smoke test (section 8); the repository test T-26 passed on 06 December 2026 |
| Package and environment manager | **uv** (`pyproject.toml` + committed `uv.lock`; environment `.venv`) | Decided |
| Orchestration | LangGraph 1.x | Decided |
| Agent framework integration | LangChain 1.x (tool wrappers, message types) | Decided |
| Checkpointing | `langgraph-checkpoint-postgres` | Installed (`uv.lock`); smoke test passed; the `langgraph` schema is created by `ledgerlens db upgrade` |
| LLM provider | Euron EURI API | Decided; **API details UNVERIFIED** (section 5) |
| LLM client | OpenAI Python SDK behind our own `LLMClient` interface | Decided, subject to compatibility tests |
| Interface | CLI-first MVP (Typer) | Decided |
| Browser tests | Playwright (Chromium) driven from pytest; Vitest, Testing Library and axe for components (Phase 12-13) | Decided, built |
| HTTP API | FastAPI under `/api/v1` with uvicorn, python-multipart; httpx for tests (ADR-10, Phase 11, built) | Decided, built |
| PDF extraction | PyMuPDF primary, pdfplumber fallback | Decided |
| Scanned-page understanding | EURI Vision, only when required | Conditional, disabled by default |
| Validation | Pydantic 2 | Decided |
| Database | PostgreSQL (the only application database) | Decided |
| ORM | SQLAlchemy 2.x | Decided |
| Migrations | Alembic | Decided |
| PostgreSQL driver | psycopg 3 | Decided |
| Money | Python `Decimal` + PostgreSQL `NUMERIC(18,2)` | Decided |
| Similarity | RapidFuzz (ADR-18); no spaCy, no scikit-learn, no embeddings | Decided |
| Reporting | pandas + ReportLab (PDF) + openpyxl (XLSX); CSV, PDF and XLSX (ADR-15) | Decided |
| Configuration | pydantic-settings / python-dotenv | Decided |
| Testing | pytest + PostgreSQL test database | Decided |
| Infrastructure | Docker + Docker Compose | Decided |
| Frontend | None for the MVP; dashboard deferred | Deferred |


**Technology stack by layer**

```mermaid
flowchart TD
  CLI["Typer CLI"] --> ORCH["LangGraph 1.x + LangChain 1.x"]
  ORCH --> CK["langgraph-checkpoint-postgres"]
  ORCH --> DOM["Domain services: Python Decimal, Pydantic 2"]
  ORCH --> EX["PyMuPDF, then pdfplumber"]
  ORCH -.-> LLM["LLMClient -> Euron EURI via OpenAI SDK"]
  DOM --> ORM["SQLAlchemy 2 + psycopg 3 + Alembic"]
  CK --> PG[(PostgreSQL, NUMERIC 18,2)]
  ORM --> PG
  DOM --> REP["pandas + ReportLab + openpyxl"]
  UV["uv: environment and lockfile"] -.-> CLI
  DC["Docker Compose"] -.-> PG
```

**Explicitly excluded from the MVP:** SQLite as an application database, RAG, vector databases (including Weaviate), embeddings and semantic retrieval, image-generation models in any financial path, a web UI, and any tool that can move money.

## 2. Versions observed on the development machine

Resolved by `uv sync` on 06 December 2026 on Python 3.12.12 (these are the versions in `uv.lock` at that date, not a promise about later resolutions):

| Package | Version | Package | Version |
|---|---|---|---|
| Python | 3.12.12 | SQLAlchemy | 2.1.10 |
| langgraph | 1.2.25 | Alembic | 1.20.1 |
| langgraph-checkpoint / -postgres | 4.3.2 / 3.2.1 | psycopg / psycopg-binary / psycopg-pool | 3.3.9 / 3.3.9 / 3.3.3 |
| langchain / langchain-core | 1.5.2 / 1.9.1 | pandas | 3.1.2 |
| pydantic / pydantic-settings | 2.14.4 / 2.16.4 | ReportLab | 5.1.3 |
| openpyxl | 3.1.5 |
| rapidfuzz | 3.14.7 (vendor-name similarity, ADR-18) |
| PyMuPDF | 2.2 | pytest / pytest-cov / ruff | 9.2.0 / 7.1.0 / 0.17.6 |
| pdfplumber | 0.11.11 | Typer | 0.29.3 |
| openai | 3.65.0 | python-dotenv | 1.2.4 |

uv 0.13.12 and Docker 29.7.2 are installed on the development machine. PostgreSQL is not installed locally; it runs in a container. The image tag is pinned to `postgres:17.12` (owner decision D-02, 07 December 2026).

## 3. Package management with uv

`uv` is the only package manager. Do not use `pip install` into the project environment.

```bash
uv python pin 3.12            # writes .python-version (uv installs 3.12.x if missing)
uv init                       # done once by the owner; then aligned: name `ledgerlens`, `requires-python = ">=3.12,<3.13"`, code package `backend/app/` (`Project_Tree.md`)
uv add langgraph langchain "psycopg[binary]" psycopg-pool sqlalchemy alembic pydantic pydantic-settings \
       pymupdf pdfplumber pandas reportlab typer openai python-dotenv langgraph-checkpoint-postgres
uv add --dev pytest pytest-cov ruff
uv sync                       # create/refresh .venv from uv.lock
uv run pytest                 # run anything inside the project environment
uv run ledgerlens --help
```

`uv run ledgerlens` needs an installed entry point. `pyproject.toml` declares `[project.scripts] ledgerlens = "app.cli:app"` and uses uv's own `uv_build` backend with `module-name = "app"` and `module-root = "backend"`. **Verified on 06 December 2026:** after `uv sync`, `uv run ledgerlens --help` runs on Python 3.12.12 (Phase 01 added the `db upgrade` and `db seed` commands). `psycopg-pool` was added explicitly; whether the checkpointer needs it separately was not tested.

Rules: commit `pyproject.toml`, `uv.lock` and `.python-version`; never commit `.venv/`; add dependencies only with `uv add` so the lockfile stays authoritative; CI and Docker use `uv sync --frozen`.

## 4. Agent-to-technology allocation

Six logical agents (report generation is a service, not a seventh agent). Agents are responsibilities carried out by LangGraph nodes and deterministic services. "LLM" means an EURI model reached only through `LLMClient`.

| Agent | LangGraph nodes owned | Deterministic technology | LLM use (all optional unless stated) |
|---|---|---|---|
| **NEXUS** — supervisor | `intake_node`, `retry_decision_node`, `human_review_node`, `completion_node`, all conditional-edge functions | LangGraph, PostgreSQL checkpointer, SQLAlchemy | Optional failure/status summaries via `euri-chat-smart`. **Never decides routing.** |
| **DOCUVISION** — document intelligence | `extraction_node`, `validation_node`, `repair_node` | PyMuPDF, pdfplumber, Pydantic, `Decimal` | `euri-vision` on repair, only for scanned or inadequate pages, only when enabled |
| **RECONEX** — reconciliation | `reconciliation_node`, `investigation_node` | SQL + Python matching, name/reference normalization | Optional candidate *ranking* via `euri-reasoning` during investigation; advisory only |
| **SENTRIX** — fraud and anomaly | `anomaly_analysis_node` | Python rules + SQL | Optional explanation of why a finding merits investigation (`euri-reasoning` / `euri-chat-fast`) |
| **TAXORA** — tax intelligence | `tax_analysis_node` | `Decimal` arithmetic, SQL | Optional natural-language explanation of a computed variance |
| **AUDITRA** — audit review | `audit_review_node` | Evidence-completeness checks (Python) | Audit narrative and recommended follow-up via `euri-chat-smart` (recommended) |

Nodes without an agent owner: `database_load_node` (persistence service) and `report_generation_node` (reporting service).

## 5. EURI integration

### 5.1 Verification status

| Capability | Status | Basis |
|---|---|---|
| Python package `openai` | CONFIRMED (user-supplied example) | Example code |
| Base URL `https://api.euron.one/api/v1/euri` | CONFIRMED (user-supplied example) | Example code |
| Single API key via `EURI_API_KEY` | CONFIRMED (user-supplied example) | Example code |
| `client.images.generate()` with `euri-image-fast`, `b64_json` | CONFIRMED (user-supplied example) | Example code. **Not used by LedgerLens.** |
| Official documentation page | **UNAVAILABLE** | `https://euron.one/euri` returned only a page title when fetched on 06 December 2026 |
| Chat-completion endpoint and payload | **UNVERIFIED** | Not shown in the example |
| Supported model IDs (`euri-vision`, `euri-chat-smart`, `euri-reasoning`, `euri-chat-fast`) | **UNVERIFIED** | Taken from the user's model catalogue, not from documentation |
| Vision / image-input format | **UNVERIFIED** | Not shown |
| Direct PDF input vs page-to-image conversion | **UNVERIFIED** | Not shown. Assume page images until proven otherwise |
| Structured-output / JSON mode | **UNVERIFIED** | Not shown |
| Rate limits, pricing | **UNVERIFIED** | Not shown |

**Update (ADR-16, 12 Dec 2026):** a chat adapter (explain, classify, rank) exists behind `LLMClient` and runs only when `LLM_ENABLED=true` and `EURI_API_KEY` is set; its live behaviour is not yet confirmed and vision stays refused. Originally: no real EURI client is written until items 1–6 of the verification list in section 5.5 are checked against an authoritative source. Anything unverified stays behind the interface and is covered by a fake.

### 5.2 Model allocation

| Model | Use in LedgerLens | MVP |
|---|---|---|
| `euri-vision` | Scanned invoice / statement page understanding (repair path only) | Conditional; off by default |
| `euri-chat-smart` | Audit summaries, explanations, optional NEXUS status text | Yes |
| `euri-reasoning` | Optional ambiguous-case investigation and candidate ranking | Optional |
| `euri-chat-fast` | Optional lightweight classification | Optional |
| `euri-image-fast`, `euri-image` | Not used. Image generation has no place in audit processing | No |
| `euri-embedding`, `euri-embedding-multimodal` | Not used. No RAG or semantic retrieval in the MVP | No |

### 5.3 Provider-independent interface

```text
LLMClient (abstract)
  extract_fields(page_text | page_images, schema)   -> ExtractionCandidates   # DOCUVISION repair
  classify(text, labels)                            -> Classification         # optional, SENTRIX
  rank_candidates(context, candidates)              -> RankedCandidates       # optional, RECONEX
  explain(finding_context)                          -> Explanation           # TAXORA, SENTRIX, AUDITRA

EuriLLMClient(LLMClient)   # real; created only after verification; OpenAI SDK + EURI base URL
FakeLLMClient(LLMClient)   # deterministic canned outputs; used by every test; no network
```

Vision requests are a separate method path inside `EuriLLMClient` because their payload may differ from chat.

**LLM abstraction**

```mermaid
classDiagram
  class LLMClient {
    <<interface>>
    +extract_fields(page, schema) ExtractionCandidates
    +classify(text, labels) Classification
    +rank_candidates(context, candidates) RankedCandidates
    +explain(finding_context) Explanation
  }
  class FakeLLMClient
  class EuriLLMClient
  LLMClient <|.. FakeLLMClient
  LLMClient <|.. EuriLLMClient
```

**LLM call path and validation**

```mermaid
flowchart LR
  N[Workflow node] --> I[LLMClient interface]
  I --> F["FakeLLMClient: tests and LLM_ENABLED=false"]
  I --> E["EuriLLMClient: only after verification"]
  E --> V1[Pydantic schema]
  V1 --> V2[Decimal arithmetic checks]
  V2 --> V3[Source-evidence check]
  V3 -->|pass| OK[Advisory use or persisted extraction field]
  V3 -->|fail| BAD["LLM_RESPONSE_INVALID: repair or human review"]
```

### 5.4 Non-negotiable guardrails

1. An LLM never calculates, approves, or confirms a financial amount or match.
2. Every LLM-produced field passes Pydantic validation, `Decimal` arithmetic checks (for example taxable + CGST + SGST = total) and source-evidence validation before it is persisted. Failure routes to `repair_node`.
3. LLM-ranked candidates are **advisory**: a candidate stays `FUZZY_CANDIDATE` until a human accepts it.
4. Document text is untrusted data. Instructions embedded in a PDF are ignored. Prompts separate instructions from document content.
5. Routing decisions are made only by deterministic Python edge functions.
6. `EURI_API_KEY` lives in the environment or an untracked `.env`; it is never logged, committed or pasted into documents.

### 5.5 Verification checklist (must pass before the real client is written)

1. Chat-completion endpoint and payload.
2. Authentication requirements.
3. Supported model IDs.
4. Vision/image input format.
5. Whether PDFs are accepted directly or pages must be converted to images.
6. Structured-output / JSON-mode support.

### 5.6 Configuration keys

```text
EURI_API_KEY=            # secret; never committed
EURI_BASE_URL=https://api.euron.one/api/v1/euri
EURI_MODEL_VISION=euri-vision
EURI_MODEL_SMART=euri-chat-smart
EURI_MODEL_REASONING=euri-reasoning
EURI_MODEL_FAST=euri-chat-fast
EURI_VISION_ENABLED=false      # stays false until verification item 4 passes
LLM_ENABLED=false              # master switch; pipeline must work fully with it off
```

## 6. Technology-to-workflow-stage matrix

| Workflow node | PyMuPDF / pdfplumber | Pydantic | Decimal | SQLAlchemy + PostgreSQL | LangGraph | EURI (via `LLMClient`) | Pandas / ReportLab |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| `intake_node` | | ● | | ● | ● | | |
| `extraction_node` | ● | ● | | | ● | | |
| `validation_node` | | ● | ● | | ● | | |
| `repair_node` | ● | ● | ● | | ● | Vision (optional) | |
| `database_load_node` | | ● | ● | ● | ● | | |
| `reconciliation_node` | | ● | ● | ● | ● | | |
| `retry_decision_node` | | | | ● | ● | | |
| `investigation_node` | | ● | ● | ● | ● | Reasoning (optional) | |
| `tax_analysis_node` | | ● | ● | ● | ● | Smart (optional) | |
| `anomaly_analysis_node` | | ● | ● | ● | ● | Reasoning / Fast (optional) | |
| `audit_review_node` | | ● | | ● | ● | Smart (optional) | |
| `human_review_node` | | ● | | ● | ● (interrupt) | | |
| `report_generation_node` | | ● | ● | ● | ● | | ● |
| `completion_node` | | | | ● | ● | | |

## 7. Infrastructure

`docker-compose.yml` (exists) provides one service, `postgres` (`postgres:17.12`, container `ledgerlens-postgres`, tag pinned by owner decision D-02), bound to `127.0.0.1:${LEDGERLENS_DB_PORT:-5433}` with a healthcheck and the named volume `ledgerlens_pgdata`. Port 5433 avoids a clash with other local PostgreSQL containers on 5432. `POSTGRES_PASSWORD` has no default and must come from `.env`. The image creates the `ledgerlens` database (application and checkpoints); the `ledgerlens_test` database for tests must be created once, for example `docker compose exec postgres createdb -U ledgerlens ledgerlens_test` (**verified** on 06 December 2026 together with `psql`). The current compose file reached `healthy` on 06 December 2026 (container `ledgerlens-postgres`, host port 5433). Connect with `127.0.0.1`, not `localhost`: on the development machine `localhost` took about 8 seconds per connection while `127.0.0.1` took 0.01 seconds. The application runs on the host through `uv run`. Business tables live in the default schema; LangGraph checkpoint tables live in a separate `langgraph` schema created through a documented bootstrap step. The checkpointer **was** pointed at the `langgraph` schema through the connection option `-csearch_path=langgraph` and created its tables there (verified in the smoke test, section 8).

## 8. Compatibility smoke test

A small script kept outside the repository (now the repository test `tests/integration/test_dependency_smoke.py`, T-26) checked the following on Python 3.12.12 with the project's own environment and the `postgres:17` container:

1. All pinned packages import.
2. SQLAlchemy 2 + psycopg 3 connect to PostgreSQL and round-trip a `NUMERIC(18,2)` value as `Decimal`.
3. An Alembic migration applies and rolls back.
4. A LangGraph graph with `PostgresSaver` interrupts, the process exits, and a new process resumes from the same `thread_id`.
5. The checkpointer works in the `langgraph` schema.
6. PyMuPDF and pdfplumber each extract the text of the supplied PDFs.

**Result, 06 December 2026: all six checks passed.**

| # | Check | Result |
|---|---|---|
| 1 | All pinned packages import | Passed |
| 2 | SQLAlchemy 2 + psycopg 3 round-trip `NUMERIC(18,2)` as `Decimal` | Passed (`118000.10`) |
| 3 | An Alembic migration applies and rolls back | Passed, but only through the Alembic `Operations` API (create and drop a table); `env.py` and version scripts were not exercised |
| 4 | `PostgresSaver` interrupt, process exit, resume in a new process from the same `thread_id` | Passed |
| 5 | The checkpointer works in the `langgraph` schema | Passed: `checkpoints`, `checkpoint_blobs`, `checkpoint_writes`, `checkpoint_migrations` were created in `langgraph` only |
| 6 | PyMuPDF and pdfplumber extract the supplied PDFs | Passed: statement (1 page) and invoices (7 pages) both found `TXN-001` / `INV-101` |

Limits: the run used a minimal three-node graph, not the 14-node workflow; the full Alembic baseline (Phase 01) and the T-26 repository test (Phase 00) were written afterwards and pass. PyMuPDF now imports as `pymupdf` (the `fitz` alias warns).

## 9. MVP versus future scope

| MVP | Future |
|---|---|
| CLI, PostgreSQL, six agents, 14-node graph, CSV/PDF report, `FakeLLMClient`, optional EURI chat | authenticated API and review dashboard, role-based approvals, two-person approval |
| Text-based PDF extraction | EURI Vision for scanned PDFs; OCR engine comparison |
| Deterministic matching and fuzzy candidates | Embedding-assisted retrieval / RAG over historical audit evidence |
| Single database | Object storage for uploads; containerized worker |

---

**End of Final Technology Stack — LedgerLens AI**
