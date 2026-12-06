---
name: ledgerlens-audit
description: >-
  Implements the LedgerLens AI audit and reconciliation platform in this repository. Use when adding or changing
  extraction, validation, matching, exceptions, tax review, the LangGraph workflow, the PostgreSQL schema or
  migrations, the LLM layer, reports or the CLI, and when the user mentions LedgerLens, CLAUDE.md, the ADRs,
  the oracle, the cascade, the bounded retry, or the six agents.
---

# LedgerLens AI

## Which file to trust (highest first)

1. `CLAUDE.md` rules and `material/` (the assignment pack; the confirmed brief is `Client Requirements Document.pdf`).
2. `docs/`: `LLD.md` is canonical for the graph, database, matching rules and expected findings; then `HLD.md`,
   `System_Design.md`, `PRD.md`, `BRD.md`, `Final_Tech_Stack.md`. `adr/` holds the architecture decisions and
   `Project_Tree.md` (root) gives the structure.
3. `MEMORY.md` (durable decisions and honest status).

If documents conflict, report it and record an explicit decision; never pick one silently.

## Before coding

1. Name the requirement (`BR`/`FR`, `docs/PRD.md` section 12) and the tests (`T-nn`, `docs/LLD.md` section 15).
2. Confirm what it depends on already exists.
3. State the intended change briefly. Make the smallest complete change that fits the layers in `Project_Tree.md`.

## Fixed points

- Six agents (NEXUS, DOCUVISION, RECONEX, SENTRIX, TAXORA, AUDITRA); 14 nodes; two bounded cycles. Report generation
  is a service, not an agent.
- Cascade (one deterministic pass) and bounded retry (changed parameters, no-progress by `result_hash`) are separate.
  On the supplied data the retry runs once and exits `NO_PROGRESS`.
- Oracle: exactly eight exceptions (`docs/LLD.md` section 14). Discover them by logic; never hardcode ids; never edit seed
  data to make a test pass.
- PostgreSQL only; FastAPI API (Phase 11) and React frontend (Phase 12) per ADR-10, after the core system is proven; CLI optional; no RAG, embeddings, login system or extra agents.
- EURI is optional and mostly UNVERIFIED; it stays behind `LLMClient`. See `.claude/rules/llm.md`.
- `.claude/rules/finance.md` and `database.md` apply to every change.

## Done when

- Acceptance criteria pass; the relevant tests ran, and the exact command and result are reported.
- Docs, ADRs and `MEMORY.md` match the code. No hidden contradiction.
- The diff holds no `.env`, `data/`, `reports/`, dump, key or credential.
- Never write "passes", "migrated" or "integrated" before it ran. Never push or touch a pull request unless the owner asks.
