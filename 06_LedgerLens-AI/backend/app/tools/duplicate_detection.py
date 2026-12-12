"""Tool `detect_duplicate_payments` (docs/LLD.md section 12): read-only, returns candidates."""

from __future__ import annotations

from collections.abc import Sequence

from app.domain.duplicates import DuplicateParams, find_duplicate_candidates
from app.schemas.findings import DuplicateCandidate
from app.schemas.records import BankTransaction


def detect_duplicate_payments(
    transactions: Sequence[BankTransaction], params: DuplicateParams | None = None
) -> list[DuplicateCandidate]:
    """Candidates only: nothing is deleted, reversed or labelled as fraud."""
    return find_duplicate_candidates(transactions, params or DuplicateParams())
