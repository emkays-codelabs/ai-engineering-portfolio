---
name: pr-review
description: Review a GitHub pull request by number for correctness and breaches of the LedgerLens AI rules. Read-only; never posts a comment. Needs a git remote, which this repository does not have yet.
context: fork
agent: code-reviewer
background: false
disable-model-invocation: true
argument-hint: "[pull request number]"
---

Review pull request $ARGUMENTS in this repository (`gh` uses the configured git remote; stop and say so if none exists).

Read it with `gh pr view $ARGUMENTS` and `gh pr diff $ARGUMENTS`. Do not post a comment, approve, or merge:
that is the owner's decision. Return the ranked findings list only.
