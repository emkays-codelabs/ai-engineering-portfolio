# Phase 1: Infrastructure Evolution (Docker, networking, wiring)

## Starting point: database container from Phase 0

```mermaid
flowchart LR
  Host -->|"127.0.0.1:5433"| PG[ledgerlens-postgres]
```

## Step 1: the schema inside the server

```mermaid
flowchart TB
  PG[ledgerlens-postgres] --> DB1[(ledgerlens)]
  PG --> DB2[(ledgerlens_test)]
  DB1 --> Pub[schema public: 17 tables]
  DB1 --> LG[schema langgraph: 4 checkpoint tables]
```

## Step 2: the backend image and its network path

The backend is an opt-in Compose profile (`docker compose --profile backend run --rm backend db upgrade`).

```mermaid
flowchart LR
  subgraph compose network
    BE["ledgerlens-backend (python:3.12-slim, uv, non-root uid 10001)"] -->|"postgres:5432"| PG[ledgerlens-postgres]
  end
  Host -->|"127.0.0.1:5433"| PG
  Data["./data and ./reports (bind mounts)"] --- BE
```

Inside the Compose network the database is `postgres:5432`. From the host it is `127.0.0.1:5433`. That is why `docker-compose.yml` overrides `DATABASE_URL` for the backend service. `depends_on: service_healthy` makes the backend wait for the database.

## Step 3: how a migration reaches the database

```mermaid
sequenceDiagram
  participant U as uv run ledgerlens db upgrade
  participant A as Alembic
  participant P as PostgreSQL
  U->>A: upgrade head
  A->>P: execute 0001_baseline.sql and 0002_append_only.sql
  U->>P: create langgraph checkpoint schema
```

## Step 4: the frontend container (unchanged wiring, moved Dockerfile)

```mermaid
flowchart LR
  Browser -->|"127.0.0.1:8080"| FE["ledgerlens-frontend: nginx 1.27, SPA fallback"]
```

The frontend Dockerfile now lives in `frontend/`. The build is two stages (Node 22 build, nginx runtime).
