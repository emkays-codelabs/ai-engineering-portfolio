"""Bank statements and bank transactions."""

from __future__ import annotations

import uuid
from collections.abc import Mapping, Sequence
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import BankStatement, BankTransaction
from app.repositories import documents as doc_repo
from app.repositories._common import InsertResult, insert_idempotent


def get_or_create_statement(session: Session, **fields: Any) -> BankStatement:
    """One statement per (account, period); a rerun returns the existing row."""
    found = session.execute(
        select(BankStatement).where(
            BankStatement.account_ref == fields["account_ref"],
            BankStatement.period_start == fields["period_start"],
            BankStatement.period_end == fields["period_end"],
        )
    ).scalar_one_or_none()
    if found is not None:
        for name in ("opening_balance", "closing_balance"):
            if getattr(found, name) != fields[name]:
                raise ValueError(f"statement already stored with a different {name}")
        return found
    statement = BankStatement(**fields)
    session.add(statement)
    session.flush()
    return statement


def insert_transactions(session: Session, rows: Sequence[Mapping[str, Any]]) -> InsertResult:
    return insert_idempotent(
        session,
        BankTransaction,
        rows,
        required=("source_file", "source_page", "source_record_key"),
    )


def get_transaction(session: Session, transaction_id: str) -> BankTransaction | None:
    return session.get(BankTransaction, transaction_id)


def list_transactions(session: Session, run_id: uuid.UUID | None = None) -> list[BankTransaction]:
    """All transactions, or those loaded from the documents attached to `run_id`.

    A run with no attached documents (direct service use, seed data) is not narrowed.
    """
    stmt = select(BankTransaction).order_by(
        BankTransaction.transaction_date, BankTransaction.transaction_id
    )
    if run_id is not None:
        ids = doc_repo.run_document_ids(session, run_id)
        if ids:
            stmt = stmt.where(BankTransaction.source_document_id.in_(ids))
    return list(session.execute(stmt).scalars())


def link_to_document(session: Session, keys: Sequence[str], document_id: int) -> int:
    """Record which document a stored row came from. Only fills a missing link; no source field
    is touched, so a rerun of the same file repairs rows loaded before the link existed."""
    if not keys:
        return 0
    result = session.execute(
        update(BankTransaction)
        .where(
            BankTransaction.source_record_key.in_(keys),
            BankTransaction.source_document_id.is_(None),
        )
        .values(source_document_id=document_id)
    )
    return result.rowcount


def set_category(session: Session, transaction_id: str, category: str) -> None:
    """Categorization is derived data; amounts and other source fields are never touched."""
    session.execute(
        update(BankTransaction)
        .where(BankTransaction.transaction_id == transaction_id)
        .values(txn_category=category)
    )
