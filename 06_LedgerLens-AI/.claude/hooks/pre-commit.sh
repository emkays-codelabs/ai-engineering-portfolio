#!/bin/sh
# PreToolUse hook on the Bash tool: before Claude runs `git commit`, run the fast checks.
#
# Exit 0 lets the command through. Exit 2 blocks it and shows stderr to Claude.
# It fails open: a missing tool, project file or test folder never blocks a commit. Until the
# project has a pyproject.toml, ruff and tests (once the project is initialised) this hook does nothing.
#
# Checks, in order:
#   1. ruff check .
#   2. ruff format --check .
#   3. pytest on tests/unit plus any test file changed in this commit
#      (these need no database). FULL_TESTS=1 runs the whole suite instead; that needs
#      PostgreSQL from `docker compose up -d` and is mandatory before a phase is closed.
#
# The payload is JSON on stdin and jq may not be installed, so the command is matched on the raw
# text. The match is anchored: `git commit` must start the command or follow `&&`, `||`, `;` or `|`.
#
# `python -m` avoids the uv script trampoline, which fails on some Windows paths.
payload=$(cat)

if ! printf '%s' "$payload" | grep -Eq '"command"[[:space:]]*:[[:space:]]*"([^"]*(&&|\|\||;|\|)[[:space:]]*)?([A-Za-z_]+=[^[:space:]]+[[:space:]]+)*git[[:space:]]+commit'; then
    exit 0
fi

root="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}"
cd "$root" || exit 0

if [ ! -f pyproject.toml ]; then
    echo "pre-commit hook: no pyproject.toml yet, skipping lint and tests" >&2
    exit 0
fi

if ! command -v uv >/dev/null 2>&1; then
    echo "pre-commit hook: uv not found, skipping lint and tests" >&2
    exit 0
fi

if uv run --quiet python -m ruff --version >/dev/null 2>&1; then
    if ! out=$(uv run --quiet python -m ruff check . 2>&1); then
        echo "Commit blocked: ruff check failed." >&2
        echo "$out" | tail -25 >&2
        exit 2
    fi
    if ! out=$(uv run --quiet python -m ruff format --check . 2>&1); then
        echo "Commit blocked: ruff format --check failed (run: uv run python -m ruff format .)." >&2
        echo "$out" | tail -25 >&2
        exit 2
    fi
else
    echo "pre-commit hook: ruff not installed, skipping lint" >&2
fi

[ -d tests ] || exit 0

full=0
case "$FULL_TESTS" in 1|true) full=1 ;; esac
case "$payload" in *FULL_TESTS=1*) full=1 ;; esac

if [ "$full" = 1 ]; then
    targets=""
    scope="full suite"
else
    changed=$(git diff --name-only HEAD -- 'tests/*.py' 2>/dev/null | grep -E '^tests/.*test_[^/]*\.py$')
    targets="tests/unit"
    [ -d tests/unit ] || targets=""
    # shellcheck disable=SC2086
    for f in $changed; do [ -f "$f" ] && targets="$targets $f"; done
    scope="unit tests and changed tests"
    [ -n "$targets" ] || exit 0
fi

# shellcheck disable=SC2086
out=$(uv run --quiet python -m pytest -q -x $targets 2>&1)
rc=$?
# exit code 5 means no tests were collected: not a failure.
if [ "$rc" -ne 0 ] && [ "$rc" -ne 5 ]; then
    echo "Commit blocked: tests failed ($scope)." >&2
    echo "$out" | tail -25 >&2
    exit 2
fi

exit 0
