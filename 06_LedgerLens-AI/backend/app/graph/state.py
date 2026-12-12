"""Graph state: identifiers, counters, hashes and statuses (docs/LLD.md section 3).

PostgreSQL holds the financial records; this state is never the source of financial truth. The one
exception is `extracted`, the not-yet-loaded extraction output, kept as JSON so a run that waits
for a human correction can resume from the checkpoint without re-reading the files.
"""

from __future__ import annotations

from typing import Any, TypedDict


class RunState(TypedDict, total=False):
    run_id: str
    period_start: str  # ISO date
    period_end: str
    files: dict[str, str]  # {"statement": path, "invoices": path}
    status: str
    error: dict[str, str] | None

    # cycle 1: extraction repair
    extracted: dict[str, Any]
    repair_attempts: int
    extraction_strategy_log: list[dict[str, Any]]
    validation_errors: int
    issue_signature: list[list[str]]
    progress: bool  # the last validation differs from the one before
    corrected: bool  # a human supplied corrected records (no further automatic repair)

    # cycle 2: reconciliation retry
    reconciliation_attempts: int
    last_result_hash: str | None
    current_hash: str | None
    unresolved_count: int
    retry: bool
    retry_outcome: str
    retry_log: list[dict[str, Any]]
    reviewer_investigations: int

    # findings and review
    exception_ids: list[int]
    pending_review_items: list[dict[str, Any]]
    requires_gate: bool
    decisions_consumed: int
    review_outcome: str | None  # ABORT | CORRECT | INVESTIGATE | REPORT
    report_artifacts: list[int]
