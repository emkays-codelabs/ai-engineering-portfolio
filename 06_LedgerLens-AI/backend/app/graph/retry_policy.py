"""Bounds and progress rules for the two cycles. Pure functions: no database, no graph.

Cycle 1 (repair) and cycle 2 (reconciliation retry) are separate. The matching cascade is not a
retry, and human review is a routing outcome, not a retry (docs/LLD.md section 5).
"""

from __future__ import annotations

from collections.abc import Sequence

from app.domain.matching import RetryDecision, decide_retry
from app.extraction import pdfplumber_extractor, pymupdf_extractor

STRATEGIES = (pymupdf_extractor.NAME, pdfplumber_extractor.NAME)


def extraction_strategy(repair_attempts: int) -> str:
    """Attempt 0 reads with PyMuPDF; each repair uses the next strategy (never the same one)."""
    return STRATEGIES[min(repair_attempts, len(STRATEGIES) - 1)]


def can_repair(*, repair_attempts: int, max_repairs: int, progress: bool, corrected: bool) -> bool:
    """A repair needs budget, an untried strategy, progress since the last attempt, and no
    human correction in place (a correction must not be overwritten by a re-read)."""
    return (
        not corrected
        and progress
        and repair_attempts < max_repairs
        and repair_attempts + 1 < len(STRATEGIES)
    )


def has_progress(
    current: Sequence[Sequence[str]], previous: Sequence[Sequence[str]] | None
) -> bool:
    return previous is None or [list(r) for r in current] != [list(r) for r in previous]


def retry_verdict(
    *,
    attempt_no: int,
    unresolved_count: int,
    max_retries: int,
    current_hash: str,
    previous_hash: str | None,
) -> RetryDecision:
    return decide_retry(
        attempt_no=attempt_no,
        unresolved_count=unresolved_count,
        max_retries=max_retries,
        result_hash=current_hash,
        previous_hash=previous_hash,
    )
