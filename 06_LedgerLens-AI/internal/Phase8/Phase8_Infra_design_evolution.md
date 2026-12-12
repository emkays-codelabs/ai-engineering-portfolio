# Phase 8: Infrastructure Evolution

No new container. The checkpointer uses its own connection to the same PostgreSQL, scoped to the `langgraph` schema by `search_path`.

```mermaid
flowchart LR
  CLI["ledgerlens CLI / service call (process A)"] -->|"127.0.0.1:5433 app connection"| PG[(ledgerlens-postgres)]
  CLI -->|"checkpointer connection, search_path=langgraph"| PG
  PG --- B["public: business tables"]
  PG --- C["langgraph: checkpoints, writes, blobs"]
  CLI2["new process B after restart"] -->|"same thread_id = run_id"| C
```

Wiring: `open_checkpointer(dsn)` opens an autocommit psycopg connection with `-c search_path=langgraph`. Process A exits at the interrupt; process B opens a new connection and resumes the same `thread_id`. No Redis, queue or worker is added. In the opt-in `backend` Compose profile the same code runs inside the container with `DATABASE_URL` pointing at the `postgres` service.
