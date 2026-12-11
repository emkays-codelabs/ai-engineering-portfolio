"""Phase 04: PDF -> PostgreSQL -> reconciliation, against the oracle (LLD 14.1, 14.3, 14.4).

T-07, T-08, T-09, T-13, T-14, T-22 and the retry/latest-attempt rules. The supplied PDFs are
extracted with DOCUVISION, loaded with `load_records_to_db`, and reconciled by RECONEX.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal as D
from pathlib import Path

import pytest
import supplied_data as sd
from sqlalchemy import func, select

from app import database
from app.agents.docuvision import DocType, extract_document
from app.agents.reconex import latest_decisions, positions_for_run, reconcile
from app.domain.idempotency import sha256_hex
from app.models import ReconciliationMatch, ReconciliationRun
from app.repositories import matches as match_repo
from app.repositories import runs as run_repo
from app.schemas.enums import InvoiceState, MatchType
from app.tools.database_loader import load_records_to_db

pytestmark = pytest.mark.integration

MATERIAL = Path(__file__).resolve().parents[2] / "material"
STATEMENT_PDF = MATERIAL / "02_Synthetic_Bank_Statement.pdf"
INVOICE_PDF = MATERIAL / "03_Synthetic_Vendor_Invoices.pdf"

ORACLE = {
    "TXN-001": (MatchType.EXACT_REF_AMOUNT, "INV-101"),
    "TXN-002": (MatchType.EXACT_REF_AMOUNT, "INV-102"),
    "TXN-003": (MatchType.REF_SURPLUS, "INV-102"),
    "TXN-004": (MatchType.NON_INVOICE, None),
    "TXN-005": (MatchType.PARTIAL_REF, "INV-103"),
    "TXN-006": (MatchType.NON_INVOICE, None),
    "TXN-007": (MatchType.EXACT_REF_AMOUNT, "INV-104"),
    "TXN-008": (MatchType.UNMATCHED, None),
    "TXN-009": (MatchType.NON_INVOICE, None),
    "TXN-010": (MatchType.REF_SURPLUS, "INV-101"),
    "TXN-011": (MatchType.EXACT_REF_AMOUNT, "INV-106"),
    "TXN-012": (MatchType.EXACT_REF_AMOUNT, "INV-105"),
}


@pytest.fixture(scope="module")
def loaded(engine):
    """Fresh DB loaded from the supplied PDFs plus the vendor master (as the seed provides it)."""
    statement = extract_document(STATEMENT_PDF, DocType.BANK_STATEMENT)
    invoices = extract_document(INVOICE_PDF, DocType.INVOICE)
    assert statement.header is not None
    with database.session_scope(engine) as s:
        # UNKNOWN CONSULTING is in the vendor master but has no invoice (LLD 14.2 #6 flag).
        result = load_records_to_db(
            s,
            header=statement.header,
            transactions=statement.transactions,
            invoices=invoices.invoices,
            accounting_entries=sd.ACCOUNTING,
            vendor_master=["UNKNOWN CONSULTING"],
        )
    return result


@pytest.fixture
def run_id(bare_session, loaded):
    run = run_repo.create_run(
        bare_session,
        period_start=date(2026, 4, 1),
        period_end=date(2026, 4, 30),
        input_fingerprint=sha256_hex(str(id(bare_session))),
        config_hash=sha256_hex("test"),
    )
    return run.run_id


def test_load_inserts_every_record_with_provenance(loaded, bare_session):
    assert (loaded.invoices_inserted, loaded.transactions_inserted) == (7, 12)
    assert loaded.accounting_inserted == 7 and loaded.conflicts == []
    assert loaded.categorized == 12
    cats = {t.transaction_id: t.txn_category for t in bare_session.execute(select_txns()).scalars()}
    assert cats["TXN-004"] == "CUSTOMER_RECEIPT" and cats["TXN-008"] == "VENDOR_PAYMENT"


def select_txns():
    from app.models import BankTransaction

    return select(BankTransaction)


def test_reloading_the_same_records_inserts_nothing(bare_session, loaded):
    s = extract_document(STATEMENT_PDF, DocType.BANK_STATEMENT)
    i = extract_document(INVOICE_PDF, DocType.INVOICE)
    assert s.header is not None
    again = load_records_to_db(
        bare_session, header=s.header, transactions=s.transactions, invoices=i.invoices
    )
    assert (again.invoices_inserted, again.transactions_inserted) == (0, 0)
    assert again.conflicts == []


def test_t07_attempt0_matches_the_oracle(bare_session, run_id):
    summary = reconcile(bare_session, run_id, max_retries=0)
    got = {d.transaction_id: (d.match_type, d.invoice_id) for d in summary.decisions}
    assert got == ORACLE
    counts = {t: sum(1 for m, _ in got.values() if m is t) for t in MatchType}
    assert counts[MatchType.EXACT_REF_AMOUNT] == 5 and counts[MatchType.REF_SURPLUS] == 2
    assert counts[MatchType.PARTIAL_REF] == 1 and counts[MatchType.NON_INVOICE] == 3
    assert counts[MatchType.UNMATCHED] == 1


def test_t14_txn008_and_txn004_never_match_on_amount(bare_session, run_id):
    by_txn = {d.transaction_id: d for d in reconcile(bare_session, run_id).decisions}
    assert by_txn["TXN-008"].invoice_id is None  # equal to INV-105 by amount only
    assert by_txn["TXN-008"].match_type is MatchType.UNMATCHED
    assert by_txn["TXN-004"].invoice_id is None  # a credit equal to INV-106
    assert by_txn["TXN-012"].invoice_id == "INV-105"


def test_positions_match_the_oracle_invoice_table(bare_session, run_id):
    pos = {p.invoice_id: p for p in reconcile(bare_session, run_id).positions}
    assert {k: v.paid for k, v in pos.items()} == {
        "INV-101": D("236000.00"), "INV-102": D("47200.00"), "INV-103": D("59000.00"),
        "INV-104": D("47200.00"), "INV-105": D("35400.00"), "INV-106": D("59000.00"),
        "INV-107": D("0.00"),
    }  # fmt: skip
    assert pos["INV-101"].state is InvoiceState.OVERPAID and pos["INV-101"].surplus == D(
        "118000.00"
    )
    assert pos["INV-102"].surplus == D("23600.00")
    assert pos["INV-103"].state is InvoiceState.PARTIAL and pos["INV-103"].outstanding == D(
        "59000.00"
    )
    assert pos["INV-107"].state is InvoiceState.UNPAID and pos["INV-107"].outstanding == D(
        "29500.00"
    )
    assert pos["INV-104"].state is InvoiceState.SETTLED


def test_t17_retry_stops_with_no_progress_after_one_retry(bare_session, run_id):
    summary = reconcile(bare_session, run_id)  # max_retries = 2
    assert [a.attempt_no for a in summary.attempts] == [0, 1]
    assert summary.attempts[0].result_hash == summary.attempts[1].result_hash
    assert [a.outcome for a in summary.attempts] == ["UNRESOLVED", "NO_PROGRESS"]
    rows = bare_session.execute(
        select(ReconciliationRun).where(ReconciliationRun.run_id == run_id)
        .order_by(ReconciliationRun.attempt_no)
    ).scalars().all()  # fmt: skip
    assert [(r.attempt_no, r.outcome) for r in rows] == [(0, "UNRESOLVED"), (1, "NO_PROGRESS")]
    assert [r.parameters["date_window_days"] for r in rows] == [5, 10]


def test_latest_attempt_wins_so_nothing_is_double_counted(bare_session, run_id):
    reconcile(bare_session, run_id)  # two attempts, 12 match rows each
    total = bare_session.execute(
        select(func.count()).select_from(ReconciliationMatch)
        .join(ReconciliationRun).where(ReconciliationRun.run_id == run_id)
    ).scalar_one()  # fmt: skip
    assert total == 24
    assert len(latest_decisions(bare_session, run_id)) == 12  # only attempt 1
    pos = {p.invoice_id: p for p in positions_for_run(bare_session, run_id)}
    assert pos["INV-101"].paid == D("236000.00")  # not 472,000


def test_t22_rematch_is_idempotent(bare_session, run_id):
    reconcile(bare_session, run_id)
    before = bare_session.execute(
        select(func.count()).select_from(ReconciliationMatch)
    ).scalar_one()
    again = reconcile(bare_session, run_id)
    after = bare_session.execute(select(func.count()).select_from(ReconciliationMatch)).scalar_one()
    assert before == after  # no duplicate matches
    assert again.final_outcome == "NO_PROGRESS"


def test_a_fuzzy_candidate_is_stored_pending_and_never_accepted(bare_session, run_id, loaded):
    from app.models import BankTransaction

    row = bare_session.get(BankTransaction, "TXN-001")
    assert row is not None
    bare_session.add(
        BankTransaction(
            transaction_id="TXN-T08", statement_id=row.statement_id, transaction_date=row.transaction_date,
            mode="NEFT", description=row.description, invoice_reference="INV101", direction="DR",
            amount=row.amount, bank_reference="NT08", source_file="x.pdf", source_page=1,
            source_record_key="BANK:TXN-T08:NT08",
        )
    )  # fmt: skip
    bare_session.flush()
    summary = reconcile(bare_session, run_id, max_retries=0)
    d = next(d for d in summary.decisions if d.transaction_id == "TXN-T08")
    assert d.match_type is MatchType.FUZZY_CANDIDATE and d.review_status.value == "PENDING"
    assert d.invoice_id == "INV-101"
    stored = match_repo.latest_matches(bare_session, run_id)
    assert all(m.review_status != "ACCEPTED" for m in stored)


def test_negative_retry_bound_is_rejected(bare_session, run_id):
    with pytest.raises(ValueError):
        reconcile(bare_session, run_id, max_retries=-1)


# --- review regressions (Phase 04) -----------------------------------------------------------------


def test_categories_are_rederived_when_the_vendor_master_grows(bare_session, loaded):
    """A category must never go stale: TXN-001 flips to OTHER when its vendor disappears from the
    master view, and back when the vendor returns."""
    from app.models import BankTransaction, Vendor
    from app.tools.database_loader import categorize_pending

    row = bare_session.get(BankTransaction, "TXN-008")
    assert row is not None and row.txn_category == "VENDOR_PAYMENT"
    vendor = bare_session.execute(
        select(Vendor).where(Vendor.vendor_name == "UNKNOWN CONSULTING")
    ).scalar_one()
    bare_session.delete(vendor)
    bare_session.flush()
    assert categorize_pending(bare_session) == 1
    bare_session.refresh(row)
    assert row.txn_category == "OTHER"  # not in the vendor master any more
    bare_session.add(Vendor(vendor_name="UNKNOWN CONSULTING", normalized_name="UNKNOWN CONSULTING"))
    bare_session.flush()
    assert categorize_pending(bare_session) == 1
    bare_session.refresh(row)
    assert row.txn_category == "VENDOR_PAYMENT"


def test_payee_outside_the_vendor_master_is_flagged_not_unmatched(bare_session, run_id):
    from app.models import BankTransaction, Vendor

    vendor = bare_session.execute(
        select(Vendor).where(Vendor.vendor_name == "UNKNOWN CONSULTING")
    ).scalar_one()
    bare_session.delete(vendor)
    bare_session.flush()
    summary = reconcile(bare_session, run_id)
    d = next(d for d in summary.decisions if d.transaction_id == "TXN-008")
    assert d.match_type is MatchType.NON_INVOICE  # category OTHER: raises UNKNOWN_VENDOR later
    assert summary.final_outcome == "RESOLVED"
    assert bare_session.get(BankTransaction, "TXN-008").txn_category == "OTHER"


def test_lowering_the_retry_bound_on_an_existing_run_is_rejected(bare_session, run_id):
    reconcile(bare_session, run_id, max_retries=2)  # stores attempts 0 and 1
    with pytest.raises(ValueError):
        reconcile(bare_session, run_id, max_retries=0)
    assert [r.outcome for r in _attempts(bare_session, run_id)] == ["UNRESOLVED", "NO_PROGRESS"]


def _attempts(session, run_id):
    return session.execute(
        select(ReconciliationRun)
        .where(ReconciliationRun.run_id == run_id)
        .order_by(ReconciliationRun.attempt_no)
    ).scalars().all()  # fmt: skip


def test_reviewed_match_keeps_its_status_and_content_on_replay(bare_session, run_id):
    reconcile(bare_session, run_id, max_retries=0)
    row = next(
        m for m in match_repo.latest_matches(bare_session, run_id) if m.transaction_id == "TXN-005"
    )
    row.review_status = "ACCEPTED"
    row.rationale = "reviewed wording"
    bare_session.flush()
    reconcile(bare_session, run_id, max_retries=0)
    bare_session.refresh(row)
    assert (row.review_status, row.rationale) == ("ACCEPTED", "reviewed wording")


def test_several_fitting_invoices_become_one_pending_row_each(bare_session, run_id):
    from app.models import BankTransaction, Invoice

    base = bare_session.get(Invoice, "INV-104")
    txn = bare_session.get(BankTransaction, "TXN-007")
    assert base is not None and txn is not None
    for suffix in ("B", "C"):  # two open invoices of the same vendor, amount and date
        bare_session.add(
            Invoice(
                invoice_id=f"INV-104{suffix}", vendor_id=base.vendor_id,
                invoice_date=base.invoice_date, taxable_value=base.taxable_value,
                cgst=base.cgst, sgst=base.sgst, total_amount=base.total_amount,
                source_file="x.pdf", source_page=1, source_record_key=f"INV:INV-104{suffix}",
            )
        )  # fmt: skip
    bare_session.add(
        BankTransaction(
            transaction_id="TXN-AMB", statement_id=txn.statement_id,
            transaction_date=txn.transaction_date, mode="NEFT", description=txn.description,
            invoice_reference=None, direction="DR", amount=txn.amount, bank_reference="NAMB",
            source_file="x.pdf", source_page=1, source_record_key="BANK:TXN-AMB:NAMB",
        )
    )  # fmt: skip
    bare_session.flush()
    summary = reconcile(bare_session, run_id, max_retries=0)
    rows = [d for d in summary.decisions if d.transaction_id == "TXN-AMB"]
    assert sorted(d.invoice_id for d in rows) == ["INV-104B", "INV-104C"]
    assert {d.review_status.value for d in rows} == {"PENDING"}
    assert {d.match_type for d in rows} == {MatchType.FUZZY_CANDIDATE}
