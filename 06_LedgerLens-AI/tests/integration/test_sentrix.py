"""Phase 05 on PostgreSQL: PDFs -> load -> reconcile -> SENTRIX; fingerprints and idempotency."""

from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy import func, select
from supplied_load import load_supplied_pdfs

from app.agents.reconex import reconcile
from app.agents.sentrix import analyze
from app.domain.idempotency import sha256_hex
from app.models import AuditException, ExceptionHistory, ExceptionSource
from app.repositories import runs as run_repo

pytestmark = pytest.mark.integration

PERIOD = (date(2026, 4, 1), date(2026, 4, 30))


@pytest.fixture(scope="module")
def loaded(engine):
    return load_supplied_pdfs(engine)


def new_run(session, label: str):
    return run_repo.create_run(
        session,
        period_start=PERIOD[0],
        period_end=PERIOD[1],
        input_fingerprint=sha256_hex(label),
        config_hash=sha256_hex("test"),
    ).run_id


def count(session, model) -> int:
    return session.execute(select(func.count()).select_from(model)).scalar_one()


def test_sentrix_persists_the_seven_exceptions_with_sources(bare_session, loaded):
    run_id = new_run(bare_session, "a")
    reconcile(bare_session, run_id)
    result = analyze(bare_session, run_id, *PERIOD)
    assert result.created == 7 and count(bare_session, AuditException) == 7
    types = sorted(e.exception_type for e in bare_session.execute(select(AuditException)).scalars())
    assert types == sorted(
        ["OVERPAYMENT"] * 2 + ["DUPLICATE_PAYMENT_CANDIDATE"] * 2
        + ["PARTIAL_PAYMENT", "UNMATCHED_BANK_DEBIT", "UNPAID_INVOICE"]
    )  # fmt: skip
    # overpayments 3+3, duplicates 2+2, partial 2 (TXN-005, INV-103), unmatched 1, unpaid 1
    assert count(bare_session, ExceptionSource) == 14
    sources = {
        (e.exception_type, e.related_invoice_id or e.related_transaction_id): sorted(
            s.source_id for s in bare_session.execute(
                select(ExceptionSource).where(ExceptionSource.exception_id == e.exception_id)
            ).scalars()
        )
        for e in bare_session.execute(select(AuditException)).scalars()
    }  # fmt: skip
    assert sources[("OVERPAYMENT", "INV-101")] == ["INV-101", "TXN-001", "TXN-010"]
    assert sources[("UNMATCHED_BANK_DEBIT", "TXN-008")] == ["TXN-008"]
    assert sources[("UNPAID_INVOICE", "INV-107")] == ["INV-107"]


def test_rerun_in_the_same_run_creates_nothing(bare_session, loaded):
    run_id = new_run(bare_session, "b")
    reconcile(bare_session, run_id)
    analyze(bare_session, run_id, *PERIOD)
    again = analyze(bare_session, run_id, *PERIOD)
    assert again.created == 0 and count(bare_session, AuditException) == 7
    assert count(bare_session, ExceptionHistory) == 7  # one DETECTED each, no duplicates


def test_a_new_run_updates_the_same_seven_rows_not_new_ones(bare_session, loaded):
    first = new_run(bare_session, "c1")
    reconcile(bare_session, first)
    analyze(bare_session, first, *PERIOD)
    second = new_run(bare_session, "c2")
    reconcile(bare_session, second)
    again = analyze(bare_session, second, *PERIOD)
    assert again.created == 0 and count(bare_session, AuditException) == 7
    assert {e.last_seen_run_id for e in bare_session.execute(select(AuditException)).scalars()} == {
        second
    }


def test_a_resolved_exception_is_not_reopened_by_a_later_run(bare_session, loaded):
    first = new_run(bare_session, "d1")
    reconcile(bare_session, first)
    analyze(bare_session, first, *PERIOD)
    row = bare_session.execute(
        select(AuditException).where(AuditException.exception_type == "UNPAID_INVOICE")
    ).scalar_one()
    row.status = "RESOLVED"
    bare_session.flush()
    second = new_run(bare_session, "d2")
    reconcile(bare_session, second)
    analyze(bare_session, second, *PERIOD)
    bare_session.refresh(row)
    assert row.status == "RESOLVED"
    events = [
        h.event_type
        for h in bare_session.execute(
            select(ExceptionHistory).where(ExceptionHistory.exception_id == row.exception_id)
        ).scalars()
    ]
    assert "RECURRENCE_FLAGGED" in events


def test_source_records_are_untouched(bare_session, loaded):
    from app.models import BankTransaction, Invoice

    def snapshot():
        t = [
            (x.transaction_id, x.amount, x.direction)
            for x in bare_session.execute(select(BankTransaction)).scalars()
        ]
        i = [
            (x.invoice_id, x.total_amount) for x in bare_session.execute(select(Invoice)).scalars()
        ]
        return sorted(t), sorted(i)

    before = snapshot()
    run_id = new_run(bare_session, "e")
    reconcile(bare_session, run_id)
    analyze(bare_session, run_id, *PERIOD)
    assert snapshot() == before  # nothing deleted, reversed or edited


def test_taxora_adds_the_eighth_exception_and_reruns_are_idempotent(bare_session, loaded):
    from app.agents import taxora

    run_id = new_run(bare_session, "tax")
    reconcile(bare_session, run_id)
    analyze(bare_session, run_id, *PERIOD)
    result = taxora.analyze(bare_session, run_id, *PERIOD)
    assert result.created == 1 and count(bare_session, AuditException) == 8
    row = bare_session.execute(
        select(AuditException).where(AuditException.exception_type == "TAX_MISMATCH")
    ).scalar_one()
    assert (row.related_invoice_id, str(row.amount), row.severity) == (
        "INV-106",
        "1000.00",
        "MEDIUM",
    )
    again = taxora.analyze(bare_session, run_id, *PERIOD)
    assert again.created == 0 and count(bare_session, AuditException) == 8
    sources = {
        (s.source_type, s.source_id)
        for s in bare_session.execute(
            select(ExceptionSource).where(ExceptionSource.exception_id == row.exception_id)
        ).scalars()
    }
    assert sources == {("INVOICE", "INV-106"), ("ACCOUNTING_ENTRY", "ACC:INV-106:2026-04-20")}


def test_a_later_run_refreshes_an_open_finding_but_not_a_resolved_one(bare_session, loaded):
    from app.agents.sentrix import finding_fingerprint, persist_findings
    from app.repositories import exceptions as exception_repo
    from app.schemas.enums import ExceptionType, Severity
    from app.schemas.findings import ExceptionFinding

    first = new_run(bare_session, "r1")
    reconcile(bare_session, first)
    analyze(bare_session, first, *PERIOD)
    dup = bare_session.execute(
        select(AuditException).where(
            AuditException.exception_type == "DUPLICATE_PAYMENT_CANDIDATE",
            AuditException.related_transaction_id == "TXN-003",
        )
    ).scalar_one()
    assert dup.severity == "HIGH"
    second = new_run(bare_session, "r2")
    changed = ExceptionFinding(
        exception_type=ExceptionType(dup.exception_type), severity=Severity.LOW, amount=dup.amount,
        explanation="a reversal now exists", sources=(), evidence={"reversal_found": True},
        subject_ids=("TXN-002", "TXN-003"),
    )  # fmt: skip
    assert finding_fingerprint(changed, *PERIOD) == dup.fingerprint
    persist_findings(bare_session, second, *PERIOD, [changed])
    bare_session.refresh(dup)
    assert (dup.severity, dup.explanation) == ("LOW", "a reversal now exists")
    dup.status = "RESOLVED"
    bare_session.flush()
    third = new_run(bare_session, "r3")
    persist_findings(
        bare_session, third, *PERIOD, [changed.model_copy(update={"severity": Severity.HIGH})]
    )
    bare_session.refresh(dup)
    assert dup.severity == "LOW" and dup.status == "RESOLVED"  # a closed finding is frozen
    assert exception_repo.get_by_fingerprint(bare_session, dup.fingerprint) is not None
