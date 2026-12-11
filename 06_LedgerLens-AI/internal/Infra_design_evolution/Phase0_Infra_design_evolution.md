# Phase 0: Infrastructure Evolution

## Starting point: nothing running

## Step 1: PostgreSQL in Docker Compose

```mermaid
flowchart LR
  Host["Host (Windows)"] -->|"127.0.0.1:5433"| PG["ledgerlens-postgres (postgres:17.12)"]
  PG --- Vol[("volume ledgerlens_pgdata")]
```

- The port is bound to `127.0.0.1` only: not reachable from other machines.
- 5433 on the host maps to 5432 in the container, avoiding a clash with other local databases.
- A health check (`pg_isready`) marks the container healthy before anything depends on it.
- The password comes from `.env` and has no default in `docker-compose.yml`.

## Step 2: two databases in one server

```mermaid
flowchart LR
  PG[Server] --> D1[(ledgerlens: development)]
  PG --> D2[(ledgerlens_test: tests only)]
```

Test fixtures refuse to run unless the database name ends in `_test`.

## Step 3: the demo frontend container

```mermaid
flowchart LR
  Browser -->|"127.0.0.1:8080"| Nginx["ledgerlens-frontend (nginx)"]
```
