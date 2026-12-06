# ADR-02: LangGraph owns workflow state, routing, checkpointing and interrupt/resume

**Status:** Accepted (owner approval, 06 December 2026) | **Date:** 06 December 2026

## Context
The assignment requires state, conditional routing, bounded cycles, checkpointing and a human interrupt that resumes later, including after a process restart.

## Decision
A 14-node LangGraph 1.x graph with two bounded cycles is the orchestrator. State holds identifiers, counters, hashes and statuses; PostgreSQL holds the records. Checkpoints use `langgraph-checkpoint-postgres` in the separate `langgraph` schema, with `thread_id = run_id`. Routing is decided only by deterministic edge functions.

## Consequences
- Resume after a restart was shown to work on Python 3.12.12: a graph with `PostgresSaver` interrupted in one process and resumed from the same `thread_id` in a new process, with the checkpoint tables created in the separate `langgraph` schema (selected through the connection `search_path` option). This was an ad hoc run on 06 December 2026, not yet a repository test.
- Every node that writes to PostgreSQL must be idempotent, because a node can be replayed.
- The topology is fixed by `docs/LLD.md` section 4; code, diagrams and docs must agree.

**Related:** `docs/LLD.md` sections 3, 4; `docs/Final_Tech_Stack.md` section 8.
