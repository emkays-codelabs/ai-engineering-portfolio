# ADR-03: Six agents (one supervisor, five specialists); report generation is a service

**Status:** Accepted (owner approval, 06 December 2026) | **Date:** 06 December 2026

## Context
The project defines six logical agents. Agents are responsibilities, not a requirement that each calls an LLM.

## Decision
Exactly NEXUS (supervisor), DOCUVISION, RECONEX, SENTRIX, TAXORA and AUDITRA. `database_load_node` and `report_generation_node` are services owned by no agent; report generation is not a seventh agent.

## Consequences
- No extra agents in the MVP.
- Each agent owns specific nodes (`docs/HLD.md` section 3) and calls only approved tools; there is no payment, refund or ledger-mutation tool.

**Related:** `CLAUDE.md` section 3; `docs/HLD.md` section 3; `docs/Final_Tech_Stack.md` section 4.
