"""Typed source records. Every record keeps its source file, page and record key (evidence)."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import Money, NonNegativeMoney
from app.schemas.enums import Direction, TxnCategory


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class SourceRef(_Frozen):
    """Where a record came from: file, 1-based page and the idempotency key."""

    source_file: str = Field(min_length=1)
    source_page: int = Field(ge=1)
    record_key: str = Field(min_length=1)


class StatementHeader(_Frozen):
    account_ref: str = Field(min_length=1)
    period_start: date
    period_end: date
    opening_balance: Money  # signed: an overdrawn account is valid
    closing_balance: Money
    source: SourceRef


class BankTransaction(_Frozen):
    transaction_id: str = Field(min_length=1)
    transaction_date: date
    mode: str = Field(min_length=1)
    description: str = Field(min_length=1)
    invoice_reference: str | None = None
    direction: Direction
    amount: NonNegativeMoney
    bank_reference: str | None = None
    txn_category: TxnCategory | None = None
    source: SourceRef


class Invoice(_Frozen):
    invoice_id: str = Field(min_length=1)
    vendor_name: str = Field(min_length=1)
    invoice_date: date
    taxable_value: NonNegativeMoney
    cgst: NonNegativeMoney
    sgst: NonNegativeMoney
    total_amount: NonNegativeMoney
    currency: str = Field(default="INR", min_length=3, max_length=3)
    source: SourceRef


class AccountingEntry(_Frozen):
    entry_key: str = Field(min_length=1)
    invoice_id: str | None = None
    vendor_name: str = Field(min_length=1)
    booked_total: NonNegativeMoney
    booked_tax: NonNegativeMoney
    entry_date: date
