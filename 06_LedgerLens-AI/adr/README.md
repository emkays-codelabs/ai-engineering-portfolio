# Architecture Decision Records

Decisions for LedgerLens AI. ADR-10 supersedes ADR-08; ADR-11 changes the documentation freeze policy; ADR-12 refines the exception fingerprint (12 December 2026); all others are accepted (owner approval, 06 December 2026); `CLAUDE.md` wins on conflict. The same decisions appear in summary form in `docs/HLD.md` section 10.

| ADR | Decision | Status |
|---|---|---|
| [ADR-01](0001-deterministic-computation-separate-from-llm.md) | Deterministic financial computation is separated from LLM reasoning | Accepted |
| [ADR-02](0002-langgraph-owns-workflow-state.md) | LangGraph owns workflow state, routing, checkpointing and interrupt/resume | Accepted |
| [ADR-03](0003-six-agents.md) | Six agents; report generation is a service | Accepted |
| [ADR-04](0004-postgresql-only-database.md) | PostgreSQL only; `NUMERIC(18,2)` and `Decimal` | Accepted |
| [ADR-05](0005-cascade-and-bounded-retry-separate.md) | Matching cascade and bounded retry are separate | Accepted |
| [ADR-06](0006-non-invoice-items-are-categories.md) | Non-invoice bank items are categories, not exceptions | Accepted |
| [ADR-07](0007-euri-behind-llmclient.md) | EURI behind `LLMClient`; unverified capabilities not integrated | Accepted |
| [ADR-08](0008-cli-first-mvp.md) | CLI-first MVP; FastAPI and dashboard deferred | Superseded by ADR-10 |
| [ADR-09](0009-python-3-12-uv-venv.md) | Python 3.12.x, managed with uv in a `.venv` | Accepted |
| [ADR-10](0010-full-stack-product.md) | Full-stack product: React, FastAPI, authentication and RBAC; supersedes ADR-08 | Accepted |
| [ADR-11](0011-living-design-docs.md) | BRD and PRD stay frozen; HLD, LLD, System Design and Final Tech Stack are living | Accepted |
| [ADR-12](0012-stable-exception-fingerprints.md) | Exception fingerprints name the subject; open findings refresh, closed findings freeze | Accepted |
| [ADR-13](0013-transient-extracted-records-in-graph-state.md) | Not-yet-loaded extraction output is kept in graph state | Accepted |
| [ADR-14](0014-euri-capabilities-unverified-adapter-refuses.md) | EURI capabilities stay unverified; the adapter refuses and templates are used | Accepted |
| [ADR-15](0015-reporting-v2-exposure-and-action-tracker.md) | Reporting v2: de-duplicated exposure model, XLSX, AI interpretation, finding-action tracker | Accepted |
| [ADR-16](0016-euri-chat-adapter.md) | EURI chat adapter (explain, classify, rank) behind LLMClient; vision still refused; supersedes the refusal in ADR-14 | Accepted |
| [ADR-17](0017-metrics-and-observability.md) | Metrics, alerts and observability computed from PostgreSQL; NOT_AVAILABLE instead of zero; optional Prometheus text | Accepted |
| [ADR-18](0018-similarity-and-evaluation.md) | RapidFuzz similarity with provenance and confidence band; evaluation harness (synthetic set, INSUFFICIENT_DATA rule); Isolation Forest deferred by the owner (scikit-learn not installed) | Accepted |

Format: Status, Context, Decision, Consequences, Related. Change a decision by adding a new ADR that supersedes the old one; do not rewrite history.
