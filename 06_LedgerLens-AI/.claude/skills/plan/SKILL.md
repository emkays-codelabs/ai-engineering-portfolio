---
name: plan
description: Write an implementation plan for a feature request or a requirement. Use before changing code that touches more than one file or layer.
context: fork
agent: planner
background: false
argument-hint: "[requirement or topic, for example, matching cascade]"
---

Plan this: $ARGUMENTS

Write the plan to `docs/plans/<slug>.md` with a short lower-case slug (for example `matching-cascade.md`). Plans are working files: they are not committed (the folder is git-ignored apart from
`.gitkeep`) and are deleted once the task merges. Return only the file path.
