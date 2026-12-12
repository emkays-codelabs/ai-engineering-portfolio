"""Phase 01 persistence tests on the PostgreSQL test database (T-19 persistence part).

The module resets the `public` and `langgraph` schemas of the *_test database, applies the Alembic
baseline from empty, and exercises the schema, seed, repositories and checkpoint lifecycle.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError

from app import database, models
from app.domain.idempotency import exception_fingerprint
from app.graph import checkpointing
from app.repositories import (
    documents,
    events,
    exceptions,
    matches,
    report_artifacts,
    reviews,
    runs,
    seed,
    validation_issues,
)
from app.repositories import invoices as invoice_repo
from app.repositories import transactions as txn_repo

pytestmark = pytest.mark.integration

EXPECTED_TABLES = {
    "audit_runs", "source_documents", "audit_run_documents", "vendors", "invoices",
    "bank_statements", "bank_transactions", "accounting_entries", "reconciliation_runs",
    "reconciliation_matches", "audit_exceptions", "exception_sources", "exception_history",
    "review_decisions", "validation_issues", "report_artifacts", "workflow_events",
    "finding_actions", "finding_action_events",
}  # fmt: skip


def _seeded(engine):
    with database.session_scope(engine) as s:
        return seed.load_seed(s)


# ------------------------------------------------------------------ schema


def test_baseline_creates_every_table(engine):
    tables = set(inspect(engine).get_table_names()) - {"alembic_version"}
    assert tables == EXPECTED_TABLES


def test_models_match_the_migrated_schema(engine):
    insp = inspect(engine)
    for table in models.Base.metadata.sorted_tables:
        db_cols = {c["name"] for c in insp.get_columns(table.name)}
        assert {c.name for c in table.columns} == db_cols, table.name
        nullable = {c["name"]: c["nullable"] for c in insp.get_columns(table.name)}
        for column in table.columns:
            if column.primary_key:
                continue
            assert column.nullable == nullable[column.name], f"{table.name}.{column.name}"


def test_every_money_column_is_numeric_18_2(engine):
    money = {
        "invoices": ["taxable_value", "cgst", "sgst", "total_amount"],
        "bank_statements": ["opening_balance", "closing_balance"],
        "bank_transactions": ["amount"],
        "accounting_entries": ["booked_total", "booked_tax"],
        "reconciliation_matches": ["matched_amount"],
        "audit_exceptions": ["amount"],
    }
    insp = inspect(engine)
    for table, cols in money.items():
        by_name = {c["name"]: c["type"] for c in insp.get_columns(table)}
        for col in cols:
            t = by_name[col]
            assert (t.precision, t.scale) == (18, 2), f"{table}.{col}"


def test_constraints_reject_negative_amount_and_bad_direction(engine):
    _seeded(engine)
    base = (
        "INSERT INTO bank_transactions (transaction_id, statement_id, transaction_date, mode, "
        "description, direction, amount, source_record_key) VALUES "
        "('T-X', 1, '2026-04-01', 'NEFT', 'x', :d, :a, 'BANK:T-X')"
    )
    for direction, amount in (("DR", Decimal("-1.00")), ("XX", Decimal("1.00"))):
        with pytest.raises(IntegrityError), engine.begin() as conn:
            conn.execute(text(base), {"d": direction, "a": amount})


def test_downgrade_then_upgrade_round_trips(url, engine):
    database.downgrade(url)
    assert set(inspect(engine).get_table_names()) - {"alembic_version"} == set()
    database.upgrade(url)
    assert set(inspect(engine).get_table_names()) - {"alembic_version"} == EXPECTED_TABLES


# -------------------------------------------------------------------- seed


def test_seed_matches_verification_queries(engine):
    counts = _seeded(engine)
    assert counts == {
        "vendors": 8, "invoices": 7, "bank_statements": 1,
        "bank_transactions": 12, "accounting_entries": 7,
    }  # fmt: skip
    with engine.connect() as conn:
        q1 = conn.execute(
            text(
                "SELECT invoice_reference, COUNT(*), SUM(amount) FROM bank_transactions "
                "WHERE direction='DR' AND invoice_reference LIKE 'INV-%' "
                "GROUP BY invoice_reference HAVING COUNT(*) > 1 ORDER BY 1"
            )
        ).all()
        q2 = conn.execute(
            text(
                "SELECT i.invoice_id, (i.cgst + i.sgst - a.booked_tax) FROM invoices i "
                "JOIN accounting_entries a ON a.invoice_id = i.invoice_id "
                "WHERE ABS((i.cgst + i.sgst) - a.booked_tax) > 0.01"
            )
        ).all()
        q3 = conn.execute(
            text(
                "SELECT s.opening_balance + SUM(CASE WHEN t.direction='CR' THEN t.amount ELSE -t.amount END), "
                "s.closing_balance FROM bank_statements s JOIN bank_transactions t USING (statement_id) "
                "GROUP BY s.statement_id, s.opening_balance, s.closing_balance"
            )
        ).all()
    assert q1 == [("INV-101", 2, Decimal("236000.00")), ("INV-102", 2, Decimal("47200.00"))]
    assert q2 == [("INV-106", Decimal("1000.00"))]
    assert q3 == [(Decimal("21210.00"), Decimal("21210.00"))]


def test_seed_rerun_changes_no_row_counts(engine):
    first = _seeded(engine)
    second = _seeded(engine)
    assert first == second


# ------------------------------------------------------------ repositories


def _run(session):
    return runs.create_run(
        session,
        period_start=date(2026, 4, 1),
        period_end=date(2026, 4, 30),
        input_fingerprint="f" * 64,
        config_hash="c" * 64,
    )


def test_document_registered_once_per_hash(session):
    a = documents.register_document(
        session, sha256="a" * 64, doc_type="BANK_STATEMENT", file_name="s.pdf", page_count=1
    )
    b = documents.register_document(
        session, sha256="a" * 64, doc_type="BANK_STATEMENT", file_name="s.pdf", page_count=1
    )
    assert a.source_document_id == b.source_document_id


def test_source_records_insert_once_and_report_conflicts(session):
    vendor = invoice_repo.get_or_create_vendor(session, "ACME", "ACME")
    row = {
        "invoice_id": "INV-900", "vendor_id": vendor.vendor_id, "invoice_date": date(2026, 4, 1),
        "taxable_value": Decimal("100.00"), "cgst": Decimal("9.00"), "sgst": Decimal("9.00"),
        "total_amount": Decimal("118.00"), "source_file": "03_Synthetic_Vendor_Invoices.pdf", "source_page": 1, "source_record_key": "INV:INV-900", "record_hash": "a" * 64,
    }  # fmt: skip
    assert invoice_repo.insert_invoices(session, [row]).inserted == 1
    again = invoice_repo.insert_invoices(session, [row])
    assert again.inserted == 0 and again.conflicts == []
    # Same key, different content (a valid invoice, so the DB totals CHECK does not interfere).
    changed = invoice_repo.insert_invoices(
        session, [{**row, "invoice_date": date(2026, 4, 9), "record_hash": "b" * 64}]
    )
    assert changed.inserted == 0 and changed.conflicts == ["INV:INV-900"]
    stored = invoice_repo.get_invoice(session, "INV-900")
    assert stored.invoice_date == date(2026, 4, 1)  # the existing row was not overwritten


def test_match_replay_does_not_duplicate_and_latest_attempt_wins(session, engine):
    run = _run(session)
    # Attempt 0 holds two matches (TXN-001, TXN-010 -> INV-101); attempt 1 holds one (TXN-001).
    plan = {0: ["TXN-001", "TXN-010"], 1: ["TXN-001"]}
    attempt_ids = {}
    for attempt, txns in plan.items():
        rid = attempt_ids[attempt] = matches.upsert_attempt(
            session, run_id=run.run_id, attempt_no=attempt, strategy="INITIAL", parameters={},
            result_hash="0" * 64, unresolved_count=0, outcome="RESOLVED",
        )  # fmt: skip
        for txn in txns:
            for _ in range(2):  # replay of the same attempt must not duplicate
                matches.upsert_match(
                    session, reconciliation_run_id=rid, transaction_id=txn, invoice_id="INV-101",
                    matched_amount=Decimal("118000.00"), match_type="EXACT_REF_AMOUNT",
                    confidence=Decimal("1.000"), rationale="test",
                )  # fmt: skip
    assert matches.latest_attempt_no(session, run.run_id) == 1
    latest = matches.latest_matches(session, run.run_id)
    # Only attempt 1's single row: not attempt 0's two, and not all three summed.
    assert [(m.reconciliation_run_id, m.transaction_id) for m in latest] == [
        (attempt_ids[1], "TXN-001")
    ]
    total = session.execute(text("SELECT count(*) FROM reconciliation_matches")).scalar_one()
    assert total == 3  # replays created no extra rows


def test_non_invoice_match_needs_no_invoice_but_vendor_match_does(session):
    run = _run(session)
    rid = matches.upsert_attempt(
        session, run_id=run.run_id, attempt_no=0, strategy="INITIAL", parameters={},
        result_hash="0" * 64, unresolved_count=0, outcome="RESOLVED",
    )  # fmt: skip
    matches.upsert_match(
        session, reconciliation_run_id=rid, transaction_id="TXN-004", invoice_id=None,
        matched_amount=Decimal("0.00"), match_type="NON_INVOICE", confidence=Decimal("1.000"),
        rationale="customer receipt",
    )  # fmt: skip
    with pytest.raises(IntegrityError), session.begin_nested():
        matches.upsert_match(
            session, reconciliation_run_id=rid, transaction_id="TXN-005", invoice_id=None,
            matched_amount=Decimal("1.00"), match_type="EXACT_REF_AMOUNT",
            confidence=Decimal("1.000"), rationale="no invoice must be rejected",
        )  # fmt: skip


def test_exception_upsert_is_idempotent_and_never_reopens(session):
    run1, run2 = _run(session), _run(session)
    fp = exception_fingerprint(
        "OVERPAYMENT", ["TXN-001", "TXN-010", "INV-101"], date(2026, 4, 1), date(2026, 4, 30)
    )
    sources = [
        ("BANK_TRANSACTION", "TXN-001", "ORIGINAL"),
        ("BANK_TRANSACTION", "TXN-010", "SURPLUS"),
        ("INVOICE", "INV-101", "EVIDENCE"),
    ]
    kwargs = dict(
        fingerprint=fp,
        exception_type="OVERPAYMENT",
        severity="HIGH",
        explanation="x",
        sources=sources,
        amount=Decimal("118000.00"),
        related_invoice_id="INV-101",
    )
    first, created1 = exceptions.upsert_exception(session, run_id=run1.run_id, **kwargs)
    first.status = "RESOLVED"  # a human resolved it
    again, created2 = exceptions.upsert_exception(session, run_id=run2.run_id, **kwargs)
    assert (created1, created2) == (True, False)
    assert again.exception_id == first.exception_id
    assert again.status == "RESOLVED"  # not reopened
    assert again.last_seen_run_id == run2.run_id and again.first_seen_run_id == run1.run_id
    assert len(exceptions.list_sources(session, first.exception_id)) == 3
    events_ = (
        session.execute(text("SELECT event_type FROM exception_history ORDER BY history_id"))
        .scalars()
        .all()
    )
    assert events_ == ["DETECTED", "RECURRENCE_FLAGGED"]
    assert session.execute(text("SELECT count(*) FROM audit_exceptions")).scalar_one() == 1


def _exception(session, run, fingerprint="e" * 64, evidence=None):
    return exceptions.upsert_exception(
        session, run_id=run.run_id, fingerprint=fingerprint, exception_type="OVERPAYMENT",
        severity="HIGH", explanation="x", evidence=evidence or {"v": 1},
        sources=[("INVOICE", "INV-101", "EVIDENCE")], related_invoice_id="INV-101",
    )[0]  # fmt: skip


def test_review_decision_rules_and_history(session):
    run = _run(session)
    exc = _exception(session, run)
    kw = dict(run_id=run.run_id, review_item_type="EXCEPTION", exception_id=exc.exception_id)
    for bad in ("", "   "):
        with pytest.raises(ValueError):
            reviews.append_decision(session, decision="APPROVE", reviewer=bad, **kw)
    with pytest.raises(ValueError):
        reviews.append_decision(session, decision="PAY", reviewer="Asha", **kw)
    with pytest.raises(ValueError):  # an EXCEPTION decision needs an exception
        reviews.append_decision(session, run_id=run.run_id, review_item_type="EXCEPTION", decision="APPROVE", reviewer="Asha")  # fmt: skip
    row = reviews.append_decision(
        session, decision="APPROVE", reviewer=" Asha ", comment="ok", **kw
    )
    assert row.reviewer == "Asha"
    assert [d.decision for d in reviews.list_decisions(session, run.run_id)] == ["APPROVE"]
    kinds = (
        session.execute(text("SELECT event_type FROM exception_history ORDER BY history_id"))
        .scalars()
        .all()
    )
    assert kinds == ["DETECTED", "DECISION_RECORDED"]
    assert session.get(models.AuditException, exc.exception_id).status == "OPEN"  # no status change


def test_review_and_history_rows_cannot_be_updated_or_deleted(session):
    run = _run(session)
    exc = _exception(session, run, fingerprint="d" * 64)
    reviews.append_decision(
        session, run_id=run.run_id, review_item_type="EXCEPTION",
        exception_id=exc.exception_id, decision="APPROVE", reviewer="Asha",
    )  # fmt: skip
    for sql in (
        "UPDATE review_decisions SET reviewer = 'X'",
        "DELETE FROM review_decisions",
        "UPDATE exception_history SET actor = 'X'",
        "DELETE FROM exception_history",
    ):
        with pytest.raises(IntegrityError), session.begin_nested():
            session.execute(text(sql))


def test_replay_never_resets_a_reviewed_match(session):
    run = _run(session)
    rid = matches.upsert_attempt(session, run_id=run.run_id, attempt_no=0, strategy="INITIAL", parameters={}, result_hash="0" * 64, unresolved_count=0, outcome="RESOLVED")  # fmt: skip
    kw = dict(reconciliation_run_id=rid, transaction_id="TXN-005", invoice_id="INV-103", matched_amount=Decimal("59000.00"), match_type="FUZZY_CANDIDATE", confidence=Decimal("0.600"), rationale="r")  # fmt: skip
    matches.upsert_match(session, review_status="PENDING", **kw)
    session.execute(
        text("UPDATE reconciliation_matches SET review_status = 'ACCEPTED'")
    )  # a reviewer accepted it
    matches.upsert_match(session, review_status="PENDING", **kw)  # replay after a resume
    assert (
        session.execute(text("SELECT review_status FROM reconciliation_matches")).scalar_one()
        == "ACCEPTED"
    )


def test_attempt_replay_is_confirmed_but_a_different_result_is_rejected(session):
    run = _run(session)
    kw = dict(run_id=run.run_id, attempt_no=1, strategy="WIDEN_DATE_WINDOW", parameters={"d": 10}, unresolved_count=1)  # fmt: skip
    first = matches.upsert_attempt(session, result_hash="a" * 64, outcome="UNRESOLVED", **kw)
    again = matches.upsert_attempt(session, result_hash="a" * 64, outcome="NO_PROGRESS", **kw)
    assert first == again
    with pytest.raises(ValueError):
        matches.upsert_attempt(session, result_hash="b" * 64, outcome="UNRESOLVED", **kw)


def test_closed_exception_keeps_its_evidence_and_same_run_replay_adds_no_history(session):
    run1, run2 = _run(session), _run(session)
    exc = _exception(session, run1, evidence={"v": 1})
    _exception(session, run1, evidence={"v": 99})  # replay inside the same run
    history = text("SELECT count(*) FROM exception_history WHERE exception_id = :e")
    assert session.execute(history, {"e": exc.exception_id}).scalar_one() == 1
    assert exc.evidence == {"v": 1}
    exc.status = "RESOLVED"
    again = _exception(session, run2, evidence={"v": 2})
    assert again.evidence == {"v": 1}  # the evidence a human decided on is frozen
    assert again.last_seen_run_id == run2.run_id


def test_changed_source_content_is_reported_even_without_a_stored_hash(session):
    # The seeded INV-101 has no record_hash; a re-extraction with another total must not pass silently.
    base = dict(invoice_id="INV-101", vendor_id=1, invoice_date=date(2026, 4, 1), taxable_value=Decimal("100000.00"), cgst=Decimal("9000.00"), sgst=Decimal("9000.00"), total_amount=Decimal("118000.00"), source_file="03_Synthetic_Vendor_Invoices.pdf", source_page=1, source_record_key="INV:INV-101")  # fmt: skip
    same = invoice_repo.insert_invoices(session, [base])
    assert (same.inserted, same.conflicts) == (0, [])
    other = invoice_repo.insert_invoices(session, [{**base, "invoice_date": date(2026, 4, 3)}])
    assert (other.inserted, other.conflicts) == (0, ["INV:INV-101"])
    clash = invoice_repo.insert_invoices(session, [{**base, "source_record_key": "INV:OTHER"}])
    assert clash.conflicts == ["INV:OTHER"]  # same primary key under another key


def test_records_without_provenance_are_rejected(session):
    row = dict(invoice_id="INV-950", vendor_id=1, invoice_date=date(2026, 4, 1), taxable_value=Decimal("1.00"), cgst=Decimal("0.00"), sgst=Decimal("0.00"), total_amount=Decimal("1.00"), source_record_key="INV:INV-950", source_file="f.pdf")  # fmt: skip
    with pytest.raises(ValueError, match="source_page"):
        invoice_repo.insert_invoices(session, [row])
    with pytest.raises(ValueError, match="source_file"):
        invoice_repo.insert_invoices(session, [{**row, "source_page": 1, "source_file": ""}])


def test_statement_with_different_balances_is_a_conflict(session):
    kw = dict(account_ref="XXXX-TRAINING-0042", period_start=date(2026, 4, 1), period_end=date(2026, 4, 30), opening_balance=Decimal("500000.00"), closing_balance=Decimal("21210.00"))  # fmt: skip
    assert txn_repo.get_or_create_statement(session, **kw).statement_id == 1
    with pytest.raises(ValueError, match="closing_balance"):
        txn_repo.get_or_create_statement(session, **{**kw, "closing_balance": Decimal("1.00")})


def test_finished_run_cannot_change_status(session):
    run = _run(session)
    runs.set_status(session, run.run_id, "RUNNING")
    runs.set_status(session, run.run_id, "FAILED")
    runs.set_status(session, run.run_id, "FAILED")  # same status is a harmless repeat
    with pytest.raises(ValueError):
        runs.set_status(session, run.run_id, "RUNNING")


def test_validation_issue_and_report_artifact_are_idempotent(session):
    run = _run(session)
    kw = dict(run_id=run.run_id, code="DATA_CONFLICT", severity="ERROR", message="m", source_page=1, record_ref="INV:INV-101")  # fmt: skip
    _, first = validation_issues.record_issue(session, **kw)
    _, second = validation_issues.record_issue(session, **kw)
    assert (first, second) == (True, False)
    assert len(validation_issues.list_issues(session, run.run_id)) == 1
    with pytest.raises(ValueError):
        validation_issues.record_issue(session, **{**kw, "severity": "FATAL"})
    a = report_artifacts.register_artifact(session, run_id=run.run_id, format="CSV", file_path="r.csv", sha256="c" * 64)  # fmt: skip
    b = report_artifacts.register_artifact(session, run_id=run.run_id, format="CSV", file_path="r.csv", sha256="c" * 64)  # fmt: skip
    assert a.artifact_id == b.artifact_id


def test_seed_refuses_a_database_whose_ids_do_not_line_up(engine, seeded):
    with database.session_scope(engine) as s:
        s.execute(text("UPDATE vendors SET vendor_name = 'RENAMED' WHERE vendor_id = 1"))
        with pytest.raises(seed.SeedError):
            seed.load_seed(s)
        s.rollback()


def test_checkpoint_drop_needs_explicit_confirmation(test_dsn):
    with pytest.raises(ValueError, match="confirm"):
        checkpointing.drop_checkpoint_schema(test_dsn)


def test_run_lookup_and_workflow_events(session):
    run = _run(session)
    assert runs.find_completed_run(session, "f" * 64) is None
    runs.set_status(session, run.run_id, "COMPLETED")
    assert runs.find_completed_run(session, "f" * 64).run_id == run.run_id
    events.record_event(session, run_id=run.run_id, node="intake_node", status="STARTED")
    events.record_event(
        session, run_id=run.run_id, node="intake_node", status="SUCCEEDED", detail={"files": 2}
    )
    assert [e.status for e in events.list_events(session, run.run_id)] == ["STARTED", "SUCCEEDED"]
    with pytest.raises(ValueError):
        events.record_event(session, run_id=run.run_id, node="intake_node", status="BOGUS")


def test_transaction_category_update_leaves_amount_untouched(session):
    before = txn_repo.get_transaction(session, "TXN-004").amount
    txn_repo.set_category(session, "TXN-004", "CUSTOMER_RECEIPT")
    session.expire_all()
    t = txn_repo.get_transaction(session, "TXN-004")
    assert t.txn_category == "CUSTOMER_RECEIPT" and t.amount == before == Decimal("59000.00")
    assert len(txn_repo.list_transactions(session)) == 12


# --------------------------------------------------------------- checkpoints


def test_checkpoint_lifecycle_is_separate_from_business_tables(test_dsn, engine):
    checkpointing.drop_checkpoint_schema(test_dsn, confirm=True)
    assert checkpointing.checkpoint_tables(test_dsn) == []
    checkpointing.setup_checkpoint_schema(test_dsn)
    checkpointing.setup_checkpoint_schema(test_dsn)  # idempotent
    tables = set(checkpointing.checkpoint_tables(test_dsn))
    assert {"checkpoints", "checkpoint_blobs", "checkpoint_writes"} <= tables
    assert tables.isdisjoint(EXPECTED_TABLES)
    assert "checkpoints" not in inspect(engine).get_table_names()  # not in public


def _migration_0003():
    import importlib.util
    from pathlib import Path

    path = Path(__file__).resolve().parents[2] / "alembic" / "versions"
    spec = importlib.util.spec_from_file_location("m0003", next(path.glob("0003_*.py")))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_backfill_links_old_rows_to_their_unique_document_only(session):
    """Migration 0003 links by file name only when exactly one document carries the name."""
    mig = _migration_0003()
    session.execute(text("UPDATE bank_transactions SET source_document_id = NULL"))
    session.execute(text("UPDATE invoices SET source_document_id = NULL"))
    stmt = documents.register_document(
        session, sha256="a" * 64, doc_type="BANK_STATEMENT",
        file_name="02_Synthetic_Bank_Statement.pdf", page_count=1,
    )  # fmt: skip
    for n, sha in enumerate(("b" * 64, "c" * 64)):  # the same invoice file name twice: ambiguous
        documents.register_document(
            session, sha256=sha, doc_type="VENDOR_INVOICES",
            file_name="03_Synthetic_Vendor_Invoices.pdf", page_count=n + 1,
        )  # fmt: skip
    session.flush()
    for sql in (
        mig._LINK.format(table="bank_transactions", doc_type="BANK_STATEMENT"),
        mig._LINK.format(table="invoices", doc_type="VENDOR_INVOICES"),
    ):
        session.execute(text(sql))
    linked = session.execute(
        text("SELECT DISTINCT source_document_id FROM bank_transactions")
    ).scalars().all()  # fmt: skip
    assert linked == [stmt.source_document_id]
    unlinked = session.execute(
        text("SELECT count(*) FROM invoices WHERE source_document_id IS NOT NULL")
    ).scalar_one()
    assert unlinked == 0
