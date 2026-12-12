# LedgerLens AI — frontend (Phase 12)

React 19, Vite, TypeScript, Tailwind CSS, Lucide icons and Recharts. Light theme per `docs/FRONTEND_DESIGN_SPEC.md`. The app screens read the REST API (`docs/API_CONTRACT.md`); the landing page is static marketing content built from the supplied synthetic dataset (`src/data/`).

```powershell
# terminal 1, from the project root
uv run ledgerlens serve              # http://127.0.0.1:8000
# terminal 2
cd frontend
npm install --legacy-peer-deps       # see "Known limits" below
npm run dev                          # http://127.0.0.1:5173
npm run check                        # type check, lint, tests, build
```

The API address defaults to `http://127.0.0.1:8000`; override it at build time with `VITE_API_URL` in `frontend/.env`.

## Rules the code follows

- **Server values only.** Money is a decimal string from the API. `src/lib/format.ts` formats it for display; no screen adds, compares or parses it. `tests/no-money-math.test.ts` scans the sources for arithmetic on money.
- **Only real endpoints.** `src/api/client.ts` is the single place that calls the API. `tests/contract.test.ts` calls every client function and checks method and path against `tests/openapi.json`, a snapshot of the backend's OpenAPI document. A backend test (`test_frontend_contract_snapshot_matches_the_live_api`) fails when the API changes without the snapshot: regenerate with `uv run python tests/integration/openapi_snapshot.py`.
- **No login (ADR-10).** The first screen asks for a reviewer name, kept in `sessionStorage` and sent with each decision. It proves nothing about who is typing.
- **A person decides.** Human Review sends `APPROVE`, `REJECT` or `REQUEST_MORE_EVIDENCE` to `POST /runs/{id}/review-decisions`; the server records it append-only. LLM text is shown only when the server marks it `LLM`, in a box labelled generated and unverified.

## Screens

Landing (`/`), reviewer name (`/login`), Dashboard, Audit Runs (upload two PDFs, run, continue after review), Documents, Reconciliation, Anomalies, Tax Intelligence, Audit Findings, Human Review, Reports (generate and download PDF, XLSX and CSV; follow-up actions are recorded from an Audit Findings evidence dialog), Settings (read-only thresholds).

## Tests

`npm run test` runs 130 Vitest tests (including the Metrics & Observability page): contract, mapping, no money arithmetic, empty and data states per screen, the review decision flow (typed reviewer, blank reviewer blocked, server error shown) and axe checks (no serious violations). The browser journey (`e2e/journey.spec.ts`, Playwright) is driven by `tests/integration/test_browser_journey.py`, which starts the API and a build of this app; run `npx playwright install chromium` once.

## Known limits

- `typescript-eslint` does not support TypeScript 7, so TypeScript is pinned to `^6` and `npm install` needs `--legacy-peer-deps` for the peer range.
- The API has no run-events endpoint, so the old workflow-progress view was removed; Audit Runs shows status and counts.
- The Reconciliation screen no longer has an invoice-position tab: the API exposes transactions, matches and tax differences, not invoice totals.
- Logos are copied from `assets/branding/`; the vector logo (F-05) has not been supplied.
