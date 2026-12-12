# Phase 14 system design evolution

Before: `ReportData` held findings only; two writers. After: one richer `ReportData` feeds three writers; `domain/exposure.py` (pure) sits under reporting; two new tables (migration 0004) for actions. No change to agents, graph, matching or detection. See `docs/plans/PART_A_DESIGN.md`.
