# LedgerLens AI — REST API contract (Phase 11)

Base path `/api/v1`; liveness at `/health`. OpenAPI is served at `/openapi.json` and `/docs`. The API binds to `127.0.0.1` (`API_HOST`, `API_PORT`) and has **no login** (ADR-10); the reviewer name is a required, recorded field. CORS allows only `API_CORS_ORIGINS` (default `http://127.0.0.1:8080`, `http://127.0.0.1:5173`).

**Rules.** The API calls services only and calculates nothing. Money is a **decimal string** (`"118000.00"`), never a JSON number. Dates are ISO 8601. Run ids are UUIDs.

**Errors.** Every error is `{"error": {"code": "...", "message": "..."}}`.

| HTTP | code | When |
|---|---|---|
| 403 | `FORBIDDEN` | foreign `Origin` on a POST, or a `Host` other than loopback |
| 404 | `NOT_FOUND` | unknown run, report or route (`HTTP_ERROR` for an unknown route). Only the domain error `NotFound` maps here |
| 409 | `RULE_VIOLATION` | a business rule refuses the call (already decided, run not waiting for review, wrong gate, resume already in progress). Only the domain error `RuleViolation` maps here; any other `ValueError` is a bug and answers 500 |
| 413 | `FILE_TOO_LARGE` | a file over `MAX_UPLOAD_MB` (default 10), or a request body over 2 x that plus 1 MiB; the second is refused while it streams, before it is spooled |
| 415 | `FILE_INVALID` | not a `.pdf`, wrong MIME type (`application/pdf` and `application/x-pdf` are accepted) or a Windows device name such as `CON.pdf` |
| 422 | `VALIDATION_ERROR`, `FILE_INVALID`, `PDF_PARSE_FAILED` | bad body, bad period, blank reviewer, not a PDF, unreadable PDF |
| 500 | `INTERNAL_ERROR` | unexpected; details are logged, never returned |

## Endpoints

| Method and path | Purpose |
|---|---|
| `GET /health` | `{status, database}` |
| `GET /api/v1/settings` | read-only thresholds and flags (no secrets). `reference_loaded` is false when no vendor master or accounting entries were loaded: then no booked tax exists and `TAX_MISMATCH` cannot appear |
| `GET /api/v1/metrics` | every catalogue metric plus alerts, computed from PostgreSQL now; optional `run_id` scopes it to one run (`404` if unknown). Values are decimal strings or `null` (NOT_AVAILABLE, never zero). Exposure metrics need a run (ADR-17) |
| `GET /api/v1/metrics/prometheus` | Prometheus text; `404` unless `METRICS_PROMETHEUS_ENABLED=true` (off by default) |
| `POST /api/v1/runs` | multipart: `statement`, `invoices` (PDF), `period_start`, `period_end`, `force_new`. `202` with `{run_id, reused, status}`; the workflow runs as a background task. The same inputs return the finished run (`reused: true`) unless `force_new` |
| `GET /api/v1/runs`, `GET /api/v1/runs/{id}` | list; one run with counts and events |
| `POST /api/v1/runs/{id}/resume` | continue a run in `WAITING_FOR_REVIEW` (`409` otherwise). The run is claimed with one atomic database update (`WAITING_FOR_REVIEW` to `RUNNING`), so a second call, from this or another API process, gets `409`. It re-enters the checkpointed graph; undecided gates keep the run waiting. If the background resume hits a fault outside the graph and the checkpoint is still paused, the run goes back to `WAITING_FOR_REVIEW` so Resume can be pressed again; otherwise it is `FAILED` |
| `GET /api/v1/runs/{id}/documents` | source documents and pages |
| `GET /api/v1/runs/{id}/transactions` | bank transactions with their matches |
| `GET /api/v1/runs/{id}/tax-differences` | invoice tax against booked tax |
| `GET /api/v1/runs/{id}/findings` | exceptions; filters `severity`, `exception_type`, `status` |
| `GET /api/v1/runs/{id}/review-items` | items awaiting a human (`EXCEPTION:<id>`, `MATCH_CANDIDATE:<id>`, `EXTRACTION_FAILURE`). `EXTRACTION_FAILURE` is listed while the run waits at the extraction gate and no decision has answered it; the reasons are the `validation_issues` of `GET …/documents` |
| `GET /api/v1/runs/{id}/review-decisions` | append-only decision history |
| `POST /api/v1/runs/{id}/review-decisions` | `{item, decision, reviewer, comment, payload}`. `201`. A blank reviewer is `422`; a second decision on a closed item is `409`; any decision while the run is not `WAITING_FOR_REVIEW` is `409`. Ids are plain ASCII digits up to 9 characters. `CORRECT` on `EXTRACTION_FAILURE` carries `payload: {statement?, invoices?}`; every record must pass the extraction schema or nothing is stored |
| `GET /api/v1/runs/{id}/reports`, `POST …/reports` | list; generate `{formats: ["csv","pdf"]}` |
| `GET /api/v1/reports/{artifact_id}/download` | file download; the stored path must lie inside the reports folder, otherwise `404` |

**Scope of reads and of the engine.** A run owns the documents attached to it (`audit_run_documents`), and every loaded record carries the `source_document_id` of its document. `documents`, `transactions` and `tax-differences` return only the records of the run in the URL, and so do reconciliation, SENTRIX and TAXORA when they run, so a run uploaded next to different data cannot raise findings about it, and two files with the same name stay apart. A run with no attached documents (direct service use, seed data) is not narrowed. Migration `0003` links rows loaded before this change to their document when exactly one registered document carries the file name.

**LLM text.** A validated model narrative is cached per client for the life of the process, so `GET …/findings` and repeated `POST …/reports` call the model once per distinct finding. A failed or refused call is not cached; the deterministic template is used.

Only a stored human decision closes a finding; the API never resolves one itself. No endpoint moves money.

Tests: `tests/integration/test_api.py` (T-28 OpenAPI and money strings, T-29 upload rejection, T-30 full run and review).


## Reporting v2 and finding actions (ADR-15, Phase 14)

- `POST /runs/{run_id}/reports` accepts `formats` of `csv`, `pdf` and `xlsx` (default `csv` and `pdf`). `GET /reports/{artifact_id}/download` serves `text/csv`, `application/pdf` or the XLSX media type. Generating a report never changes a run or a finding.
- `GET /runs/{run_id}/actions` lists the follow-up actions of the run's findings.
- `POST /findings/{exception_id}/actions` (201) records an action: `description`, `recorded_by` (required); `owner`, `owner_role`, `required_evidence`, `due_date` (optional; blank means not recorded). 404 for an unknown finding, 409 for a blank description or name.
- `PATCH /actions/{action_id}` changes `status` (`NOT_STARTED`, `IN_PROGRESS`, `WAITING_FOR_EVIDENCE`, `AWAITING_APPROVAL`, `BLOCKED`, `COMPLETED`, `CANCELLED`, `NOT_APPLICABLE`) and or fields; every change appends an event. An action's status never changes the finding's status.
