# ADR-17: Metrics, alerts and observability

Status: Accepted (owner approval "proceed to Part B", 12 Dec 2026)

## Context
Owners need to see how reliable the audit workflow is and how much is at stake, without inventing
numbers. The system records run status, workflow events, reconciliation attempts, matches,
findings, decisions and actions in PostgreSQL. It does not record tool calls, extraction method,
tokens, or any labelled ground truth.

## Decision
- Metrics are computed on request from PostgreSQL by `backend/app/metrics/` (catalogue in
  `definitions.py`, pure arithmetic in `calculations.py`, SQL only in `repositories/metrics.py`).
  Nothing is stored or scheduled, so a metric can never disagree with its source rows.
- A metric without data, or with a zero denominator, is `NOT_AVAILABLE` (null value). It is never
  shown as zero or as healthy. Alerts over a missing metric are `UNKNOWN`.
- Exposure metrics reuse the ADR-15 model once, per run, and are never sums of finding amounts.
- Model counters are in-process (`llm/stats.py`) and reset at restart. Tokens appear only if the
  EURI gateway returns usage. No cost is computed (no verified pricing). Only EURI is measured.
- Not built, and shown as such: tool-invocation counts, extraction-method mix, field accuracy and
  false-match rate (need new capture or labelled data). Node durations are approximate (events
  store completion time only; human waits are excluded).
- API: `GET /api/v1/metrics[?run_id=]` (metrics and alerts); `GET /api/v1/metrics/prometheus`
  (hand-formatted text, 404 unless `METRICS_PROMETHEUS_ENABLED=true`, no new dependency).
- Frontend: a Metrics & Observability page whose cards explain each metric from the API fields.
- Reports: a "Run Metrics" XLSX sheet and an "Audit run metrics" PDF section, limited to metrics
  that depend only on stored records so the report bytes stay reproducible.
- Alert thresholds live in `config.py` and `.env.example`; defaults are uncalibrated.

## Not done (future scope, owner decision needed)
Grafana and a Prometheus compose profile; persisting metric history; tool/extraction event
capture; labelled evaluation data; ML/NLP metrics (Part C).

## Consequences
Metrics cost a few aggregate queries per request; fine for this scale. Related: ADR-15, ADR-16.
