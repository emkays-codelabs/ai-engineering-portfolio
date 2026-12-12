# Documentation sync

- At the end of every phase, check whether any document needs updating so code, app and docs stay in sync:
  README, `docs/README.md`, `docs/FRONTEND_DESIGN_SPEC.md`, ADRs, `PLAN.md`, `TASK_TRACKER.md`, `MEMORY.md`,
  `Project_Tree.md` and the portfolio copy `06_LedgerLens-AI/`.
- After EVERY phase check every folder and root file (owner rule, 12 Dec 2026): `.claude`, `adr`, `alembic`, `assets`,
  `backend`, `docs`, `frontend`, `internal`, `reports`, `tests`, `pyproject.toml`, `.env.example`, `.gitignore`,
  `alembic.ini`, `docker-compose.yml`, `MEMORY.md`, `PLAN.md`, `Project_Tree.md`, `README.md`, `TASK_TRACKER.md`.
  `CLAUDE.md` is owner-managed: report drift, do not edit. `material/` is source data and is never edited.
- After every phase write the four files of `internal/PhaseN/` (explainer, system-design evolution, infra evolution,
  interview Q&A): one folder per phase, only `.md` files, no subfolders.
- ADR-11: `docs/BRD.md` and `docs/PRD.md` are frozen (owner approval and an ADR to change). HLD, LLD,
  System_Design and Final_Tech_Stack are living: update them in the same change as the code. The oracle
  (`LLD.md` section 14) changes only through a documented owner review. No drift log: fix differences at once.
- The phase report states what was checked, what changed, and ends with a table of items not closed
  (item, description).
