# Documentation sync

- At the end of every phase, check whether any document needs updating so code, app and docs stay in sync:
  README, `docs/README.md`, `docs/FRONTEND_DESIGN_SPEC.md`, ADRs, `PLAN.md`, `TASK_TRACKER.md`, `MEMORY.md`,
  `Project_Tree.md` and the portfolio copy `06_LedgerLens-AI/`.
- ADR-11: `docs/BRD.md` and `docs/PRD.md` are frozen (owner approval and an ADR to change). HLD, LLD,
  System_Design and Final_Tech_Stack are living: update them in the same change as the code. The oracle
  (`LLD.md` section 14) changes only through a documented owner review. No drift log: fix differences at once.
- The phase report states what was checked, what changed, and ends with a table of items not closed
  (item, description).
