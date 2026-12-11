"""Bank statements and bank transactions."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import BankStatement, BankTransaction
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


def list_transactions(session: Session) -> list[BankTransaction]:
    stmt = select(BankTransaction).order_by(
        BankTransaction.transaction_date, BankTransaction.transaction_id
    )
    return list(session.execute(stmt).scalars())


def set_category(session: Session, transaction_id: str, category: str) -> None:
    """Categorization is derived data; amounts and other source fields are never touched."""
    session.execute(
        update(BankTransaction)
        .where(BankTransaction.transaction_id == transaction_id)
        .values(txn_category=category)
    )
