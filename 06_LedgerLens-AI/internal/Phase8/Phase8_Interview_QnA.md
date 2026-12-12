# Phase 8 Interview Q&A: NEXUS (orchestration)

**Q1. How do you prove the graph matches the design?**
`CANONICAL_NODES` and `CANONICAL_EDGES` are constants; a test compiles the graph and asserts the node set equals the 14 and the edge set is a subset of the allowed edges.

**Q2. Cascade versus retry?**
The cascade is one deterministic pass inside `reconciliation_node`. The retry is a separate loop that re-runs it with changed parameters (date window 10, then 15 with lower similarity), bounded by `MAX_RECONCILIATION_RETRIES` and stopped early when the `result_hash` of the unresolved set is unchanged. On the supplied data: attempt 0 UNRESOLVED, attempt 1 NO_PROGRESS.

**Q3. How does resume after a restart work?**
State is checkpointed in PostgreSQL under `thread_id = run_id`. Everything before `interrupt()` is idempotent because the node re-executes on resume. A test starts a run in one process, records decisions, and resumes in another.

**Q4. What if a reviewer decides only some items?**
The node loops back to `interrupt()` until all gated items have a decision, or an abort or correction arrives. A test shows the run stays waiting.

**Q5. How is a runaway loop prevented?**
Repair: budget, an untried strategy, and a changed error signature are all required. Retry: budget and a changed hash. Reviewer investigation: `MAX_REVIEWER_INVESTIGATIONS = 1`. Human review is a routing outcome, not a retry.

**Q6. What happens on an unexpected error?**
`instrument` records a FAILED event and writes `error` to the state; every router then goes to `completion_node`, which sets FAILED. A graph interrupt is not treated as an error.

**Q7. Why is `extracted` in the state if state is not the source of truth?**
It is transient, pre-load data kept so a human correction can resume without re-reading files. Once loaded, PostgreSQL is the truth.

**Q8. Mutation checks?**
Dropping the previous hash in the retry decision, treating partial decisions as complete, and routing ABORT to the report each turned a test red; originals were restored byte for byte.
