# Phase 11: infrastructure evolution

New process: `uvicorn` serving the FastAPI app (`ledgerlens serve`). Bound to `127.0.0.1:8000`. No new container is required to run it; the `backend` compose profile (Dockerfile runs the CLI until now) will start it in Phase 13.

```mermaid
flowchart LR
  B["Browser :5173 / :8080"] -->|"CORS allow-list only"| API["uvicorn :8000 (127.0.0.1)"]
  API -->|"psycopg, 127.0.0.1:5433"| PG[(PostgreSQL 17)]
  API -->|"uploads/"| FS1["data/uploads (private)"]
  API -->|"reports/"| FS2["reports folder"]
```

Wiring: the settings object (`config.py`) is the only reader of the environment: `API_HOST`, `API_PORT`, `API_CORS_ORIGINS`, `REFERENCE_FILE`. Each background task opens its own checkpointer connection (`open_checkpointer(dsn)`), so no connection is shared between requests. Responses carry `X-Content-Type-Options: nosniff` and `Cache-Control: no-store`. Inside Docker the host would have to be `0.0.0.0` with the published port restricted to loopback; that is a Phase 13 decision.
