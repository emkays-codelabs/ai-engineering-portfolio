# Phase 15: infrastructure evolution

- No new service, table or migration. Metrics are aggregate reads on existing tables.
- New settings (all in `.env.example`, commented): `METRICS_PROMETHEUS_ENABLED=false` and five
  `ALERT_*` thresholds (uncalibrated defaults).
- `GET /api/v1/metrics/prometheus` returns hand-formatted text only when enabled; no client library.
- Not shipped: a Prometheus or Grafana compose profile, metric history. Future scope (owner decision).
- EURI: the OpenAI SDK (already a dependency) is used for chat when `LLM_ENABLED=true` and
  `EURI_API_KEY` are set; otherwise the adapter refuses and reports use templates.
- Docker Compose images were not rebuilt in this phase.
