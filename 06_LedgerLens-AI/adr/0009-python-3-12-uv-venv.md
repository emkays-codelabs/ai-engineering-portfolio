# ADR-09: Python 3.12.x, managed with uv in a .venv

**Status:** Accepted (owner decision) | **Date:** 06 December 2026

## Context
`CLAUDE.md` originally named Python 3.14.4 as a provisional target, subject to compatibility tests. The owner chose Python 3.12.x as a conservative, mature baseline with broad compatibility across the AI and backend ecosystem.

## Decision
- Python 3.12.x, with `requires-python = ">=3.12,<3.13"`.
- `uv` is the only package and environment manager (`pyproject.toml`, committed `uv.lock`, `.python-version` pinned to 3.12). No `pip install` into the project environment.
- The virtual environment is `.venv`.
- PostgreSQL is the application database (ADR-04).

## Consequences
- Supersedes the earlier Python 3.14.4 target. The package versions recorded in `docs/Final_Tech_Stack.md` were observed on a machine whose default Python is 3.14.4, so they are not evidence for 3.12.x.
- The dependency compatibility smoke test ran ad hoc on 06 December 2026 on Python 3.12.12 and passed (see `docs/Final_Tech_Stack.md` section 8). It is not yet a repository test (T-26).
- The project was initialised with `uv`: `pyproject.toml` (name `ledgerlens`, `requires-python = ">=3.12,<3.13"`), `.python-version` (`3.12`), `uv.lock`, and the code package at `backend/app/` (`uv_build` with `module-root = "backend"`).
- `uv python install 3.12` provides the interpreter if it is missing.

**Related:** `CLAUDE.md` section 3; `docs/Final_Tech_Stack.md` sections 1, 3 and 8.
