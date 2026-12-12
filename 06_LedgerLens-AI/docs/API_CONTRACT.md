# LedgerLens AI — REST API contract (Phase 11)

Base path `/api/v1`; liveness at `/health`. OpenAPI is served at `/openapi.json` and `/docs`. The API binds to `127.0.0.1` (`API_HOST`, `API_PORT`) and has **no login** (ADR-10); the reviewer name is a required, recorded field. CORS allows only `API_CORS_ORIGINS` (default `http://127.0.0.1:8080`, `http://127.0.0.1:5173`).

**Rules.** The API calls services only and calculates nothing. Money is a **decimal string** (`"118000.00"`), never a JSON number. Dates are ISO 8601. Run ids are UUIDs.

**Errors.** Every error is `{"error": {"code": "...", "message": "..."}}`.

| HTTP | code | When |
|---|---|---|
| 403 | `FORBIDDEN` | foreign `Origin` on a POST, or a `Host` other than loopback |
| 404 | `NOT_FOUND` | unknown run, report or route (`HTTP_ERROR` for an unknown route) |
| 409 | `RULE_VIOLATION` | a business rule refuses the call (already decided, wrong run state, wrong gate) |
| 413 | `FILE_TOO_LARGE` | upload over `MAX_UPLOAD_MB` (default 10) |
| 415 | `FILE_INVALID` | not a `.pdf` or wrong MIME type |
| 422 | `VALIDATION_ERROR`, `FILE_INVALID`, `PDF_PARSE_FAILED` | bad body, bad period, blank reviewer, not a PDF, unreadable PDF |
| 500 | `INTERNAL_ERROR` | unexpected; details are logged, never returned |

## Endpoints

| Method and path | Purpose |
|---|---|
| `GET /health` | `{status, database}` |
| `GET /api/v1/settings` | read-only thresholds and flags (no secrets) |
| `POST /api/v1/runs` | multipart: `statement`, `invoices` (PDF), `period_start`, `period_end`, `force_new`. `202` with `{run_id, reused, status}`; the workflow runs as a background task. The same inputs return the finished run (`reused: true`) unless `force_new` |
| `GET /api/v1/runs`, `GET /api/v1/runs/{id}` | list; one run with counts and events |
| `POST /api/v1/runs/{id}/resume` | continue a run in `WAITING_FOR_REVIEW` (`409` otherwise). It re-enters the checkpointed graph; undecided gates keep the run waiting |
| `GET /api/v1/runs/{id}/documents` | source documents and pages |
| `GET /api/v1/runs/{id}/transactions` | bank transactions with their matches |
| `GET /api/v1/runs/{id}/tax-differences` | invoice tax against booked tax |
| `GET /api/v1/runs/{id}/findings` | exceptions; filters `severity`, `exception_type`, `status` |
| `GET /api/v1/runs/{id}/review-items` | items awaiting a human (`EXCEPTION:<id>`, `MATCH_CANDIDATE:<id>`, `EXTRACTION_FAILURE`) |
| `GET /api/v1/runs/{id}/review-decisions` | append-only decision history |
| `POST /api/v1/runs/{id}/review-decisions` | `{item, decision, reviewer, comment, payload}`. `201`. A blank reviewer is `422`; a second decision on a closed item is `409` |
| `GET /api/v1/runs/{id}/reports`, `POST …/reports` | list; generate `{formats: ["csv","pdf"]}` |
| `GET /api/v1/reports/{artifact_id}/download` | file download; the stored path must lie inside the reports folder, otherwise `404` |

**Scope of reads.** `documents`, `transactions` and `tax-differences` return the rows loaded from the documents attached to the run in the URL, matched by the file name each record carries as its source. Two limits are recorded, not hidden: (1) reconciliation, anomaly and tax analysis still run over every record in the database, so a run uploaded next to different data can raise findings about the other data; (2) two different files with the same name would be taken for each other. Both are harmless for the supplied dataset and are listed in `TASK_TRACKER.md`.

Only a stored human decision closes a finding; the API never resolves one itself. No endpoint moves money.

Tests: `tests/integration/test_api.py` (T-28 OpenAPI and money strings, T-29 upload rejection, T-30 full run and review).
