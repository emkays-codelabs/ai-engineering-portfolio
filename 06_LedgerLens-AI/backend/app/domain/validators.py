"""Deterministic validators (docs/LLD.md section 9): invoice totals and statement balance."""

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal

from app.domain.money import ZERO, sum_money, within
from app.schemas.enums import Direction
from app.schemas.findings import ValidationIssue
from app.schemas.records import BankTransaction, Invoice, StatementHeader


def validate_invoice_total(invoice: Invoice, tolerance: Decimal) -> list[ValidationIssue]:
    """`taxable + CGST + SGST` must equal the stated total within the tolerance."""
    computed = sum_money([invoice.taxable_value, invoice.cgst, invoice.sgst])
    if within(computed, invoice.total_amount, tolerance):
        return []
    return [
        ValidationIssue(
            code="INVOICE_TOTAL_MISMATCH",
            record_ref=invoice.invoice_id,
            message=(
                f"taxable + CGST + SGST = {computed} but the stated total is {invoice.total_amount}"
            ),
        )
    ]


def computed_closing_balance(
    header: StatementHeader, transactions: Sequence[BankTransaction]
) -> Decimal:
    """`opening + sum(credits) - sum(debits)`; direction is never interchangeable."""
    credits_ = sum_money(t.amount for t in transactions if t.direction is Direction.CR)
    debits = sum_money(t.amount for t in transactions if t.direction is Direction.DR)
    return sum_money([header.opening_balance, credits_, -debits])


def validate_statement_balance(
    header: StatementHeader, transactions: Sequence[BankTransaction], tolerance: Decimal = ZERO
) -> list[ValidationIssue]:
    computed = computed_closing_balance(header, transactions)
    if within(computed, header.closing_balance, tolerance):
        return []
    return [
        ValidationIssue(
            code="STATEMENT_BALANCE_MISMATCH",
            record_ref=header.account_ref,
            message=(
                f"opening + credits - debits = {computed} but the stated closing balance is "
                f"{header.closing_balance}"
            ),
        )
    ]
