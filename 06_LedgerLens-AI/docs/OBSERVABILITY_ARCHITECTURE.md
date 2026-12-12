# Observability architecture

Status: living document (ADR-11), reflects ADR-17.

```
PostgreSQL (runs, events, matches, findings, decisions, actions)
        |  repositories/metrics.py  (read-only aggregates, the only metric SQL)
        v
metrics/calculations.py (pure)  <-- llm/stats.py (in-process EURI counters)
        v
metrics/collector.py  -> Metric objects (status AVAILABLE | NOT_AVAILABLE | PROPOSED)
   |         |                |
   v         v                v
alerts.py   API /api/v1/metrics   reporting/data.py -> PDF section, XLSX "Run Metrics"
            /metrics/prometheus (off by default)
                  v
        Frontend: Metrics & Observability page
```

- **Failure isolation:** each metric group is collected separately; a failing group becomes
  NOT_AVAILABLE with the reason, and the others still return.
- **Logging:** `app.llm` logs method, outcome and milliseconds only (no prompts, outputs or keys).
- **Prometheus:** optional text endpoint, disabled unless `METRICS_PROMETHEUS_ENABLED=true`; bind
  stays on 127.0.0.1. No Prometheus or Grafana service is shipped yet (future scope).
- **Scope:** per run (`?run_id=`) or all runs. Exposure is per run only.
- **Limits:** model counters reset at restart and are per process; no metric history is kept.
