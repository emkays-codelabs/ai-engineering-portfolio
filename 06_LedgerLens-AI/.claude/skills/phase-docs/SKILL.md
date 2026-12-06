---
name: phase-docs
description: "Write the record for a finished stage of LedgerLens AI work: what was built, design and infrastructure changes, tests actually run, known gaps. Use when a stage of work passes its acceptance criteria."
context: fork
agent: general-purpose
background: false
disable-model-invocation: true
argument-hint: "[stage name, for example extraction]"
---

Write the stage record for: $ARGUMENTS

1. Read `MEMORY.md`, the relevant `docs/` sections and the requirements (`docs/PRD.md` section 12) and tests
   (`docs/LLD.md` section 15) the stage covers. If those tests have not run and passed, stop and report which have not.
2. Read the code and tests the stage added. Document only what exists; mark each item implemented, partial,
   planned or future scope. Cite file paths in backticks and check that each exists.
3. Write one file, `docs/phases/<short-name>.md` (Markdown only; `docs/` holds no other format), with:
   what was built; design changes against `docs/LLD.md` and `docs/HLD.md`; infrastructure changes
   (Docker Compose, migrations); the tests run, with the exact commands and actual results; known gaps and
   unresolved decisions; and any Mermaid diagrams drawn from the actual code.
4. Claim a test passed only if you ran it now: run `uv run python -m pytest -q` and `uv run python -m ruff check .`
   and quote the results. Say Mermaid diagrams were not rendered unless they were.
5. Never write a secret. Never edit `CLAUDE.md`, `MEMORY.md` or any test: report what should change instead.

Return the path of the file, the test results, and any document that is now out of date.
