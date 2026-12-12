# Phase 8: System Design Evolution

New: `graph/{state,nodes,edges,retry_policy,builder}.py`, `services/audit_run.py`, CLI commands `run`, `status`, `resume`, `review list|submit`, `report`.

```mermaid
flowchart TD
  S([Start]) --> intake_node --> extraction_node --> validation_node
  validation_node -->|valid| database_load_node
  validation_node -->|"errors, budget, progress"| repair_node --> extraction_node
  validation_node -->|"exhausted or no progress"| human_review_node
  database_load_node --> reconciliation_node --> retry_decision_node
  retry_decision_node -->|"unresolved, budget, hash changed"| investigation_node --> reconciliation_node
  retry_decision_node -->|"resolved, exhausted, no progress"| tax_analysis_node
  tax_analysis_node --> anomaly_analysis_node --> audit_review_node
  audit_review_node -->|"HIGH, gap or pending match"| human_review_node
  audit_review_node -->|none| report_generation_node
  human_review_node -->|"approved or rejected"| report_generation_node
  human_review_node -->|corrected| validation_node
  human_review_node -->|"more evidence, bounded"| investigation_node
  human_review_node -->|abort| completion_node
  report_generation_node --> completion_node --> E([End])
```
Any node that fails sets `error` in the state; every router then sends the run to `completion_node` with status FAILED (the terminal-error edge, omitted above for readability).

## Decisions
- **State** carries ids, counters, hashes and statuses. The one exception is `extracted` (JSON of the not-yet-loaded records) so a correction can resume from the checkpoint.
- **Nodes** are thin: they call the Phase 03-07 agents and tools and open one short transaction each.
- **Human review** writes its idempotent state before `interrupt()`. Decisions are recorded by `services/review` in an append-only table; the node reads the new ones after resume (`decisions_consumed`) and loops back to `interrupt()` until every gated item is decided or an abort/correction arrives.
- **Retry policy** wraps `domain.matching.decide_retry`; repair policy wraps strategy order, budget and signature progress.
- **Run reuse**: same file hashes, period and bounds return the finished run unless `--force-new`.
- **Reference data** (accounting entries, vendor master) enters through `GraphContext`, not through state (open decision D-10).
