# Phase 13: infrastructure evolution

Compose now runs four services plus a volume. Every published port is bound to 127.0.0.1 (a test enforces it).

```mermaid
flowchart LR
  B["Browser"] -->|"127.0.0.1:8080"| FE["frontend (nginx, static build)"]
  B -->|"127.0.0.1:8001 (CORS allow-list)"| BE["backend (ledgerlens serve, 0.0.0.0:8000 in container)"]
  M["migrate (one-shot: db upgrade)"] --> PG[(postgres 17.12)]
  BE --> PG
  M -. "service_completed_successfully" .-> BE
  BE --> V1["./data (uploads)"]
  BE --> V2["./reports"]
  PG --- V3[("ledgerlens_pgdata")]
```

Wiring: `migrate` runs Alembic and creates the checkpoint tables, then `backend` starts (non-root user, health check on `/health`). The web build bakes in `VITE_API_URL` (`http://127.0.0.1:${LEDGERLENS_API_PORT:-8001}`). Host port 8001 is used because 8000 is taken by other containers on the development machine. `REFERENCE_FILE` points at the vendor master and booked entries inside the image. A root `.dockerignore` keeps `.env`, data and `node_modules` out of the build context, and the nginx config adds `nosniff`, frame and referrer headers. The compose password has no default.


## Closing round (12 Dec 2026)

No new services or ports. Migration `0003` runs in the existing one-shot `migrate` container. The web bundle is split per screen (main chunk 349 kB). The API refuses request bodies over twice the file limit plus 1 MiB before spooling them.
