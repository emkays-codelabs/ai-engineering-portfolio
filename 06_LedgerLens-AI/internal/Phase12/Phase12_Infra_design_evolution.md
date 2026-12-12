# Phase 12: infrastructure evolution

New: a Node toolchain (Node 24, npm 11) for the Vite dev server (`127.0.0.1:5173`) and the production build in `frontend/dist`. No new container yet; the frontend Dockerfile and the compose wiring are Phase 13.

```mermaid
flowchart LR
  B["Browser"] -->|"5173 dev / 8080 built"| V["Vite dev server or static files"]
  B -->|"fetch, CORS allow-list"| API["uvicorn 127.0.0.1:8000"]
  API --> PG[(PostgreSQL 127.0.0.1:5433)]
```

Wiring: the API allows only the configured origins (`API_CORS_ORIGINS`), refuses a foreign `Origin` on POST and a foreign `Host`. The browser needs `VITE_API_URL` only when the API is not at `http://127.0.0.1:8000`. Python is managed by uv with `.venv` and `pyproject.toml` at the project root.
