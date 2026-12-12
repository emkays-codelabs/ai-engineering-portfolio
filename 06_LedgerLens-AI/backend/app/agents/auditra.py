"""AUDITRA: evidence completeness, ranking and the review queue (docs/LLD.md section 4).

Deterministic. It never changes a finding's facts, never resolves a finding and never moves money.
The only status change it makes is the system action OPEN -> UNDER_REVIEW (queue).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import AuditException
from app.repositories import exceptions as exception_repo
from app.repositories import invoices as invoice_repo
from app.repositories import matches as match_repo
from app.tools.evidence import EvidenceGap, check_evidence, rank

__all__ = ["AuditReview", "EvidenceGap", "check_evidence", "rank", "review"]


@dataclass
class AuditReview:
    findings: list[AuditException] = field(default_factory=list)  # ranked, most important first
    gaps: list[EvidenceGap] = field(default_factory=list)
    queued: list[int] = field(default_factory=list)  # exception ids moved to UNDER_REVIEW
    pending_match_ids: list[int] = field(default_factory=list)
    requires_gate: bool = False  # True when the human-review gate must run


def review(session: Session, run_id: uuid.UUID) -> AuditReview:
    """Rank the run's findings, check evidence, queue open ones and decide if the gate is needed.

    A finding with an evidence gap is still queued (a human must see it) but the gap is returned
    so the caller can show it; it is also the reason `requires_gate` turns true.
    """
    result = AuditReview()
    result.findings = rank(exception_repo.list_exceptions_for_run(session, run_id))
    keys = {e.source_record_key for e in invoice_repo.list_accounting_entries(session)}
    for exc in result.findings:
        result.gaps.extend(check_evidence(session, exc, keys))
        if exception_repo.queue_for_review(session, exc.exception_id, run_id):
            result.queued.append(exc.exception_id)
    result.pending_match_ids = [m.match_id for m in match_repo.pending_matches(session, run_id)]
    high_risk = set(get_settings().high_risk_severities)
    result.requires_gate = (
        bool(result.pending_match_ids)
        or bool(result.gaps)
        or any(
            e.severity in high_risk and e.status in {"OPEN", "UNDER_REVIEW"}
            for e in result.findings
        )
    )
    return result
