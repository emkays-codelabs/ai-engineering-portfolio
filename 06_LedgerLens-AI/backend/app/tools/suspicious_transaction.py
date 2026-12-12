"""Tool `flag_suspicious_transaction` (docs/LLD.md section 12): read-only suspicion flags."""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from app.domain.anomalies import suspicion_flags
from app.schemas.records import BankTransaction, Invoice


def flag_suspicious_transaction(
    transaction: BankTransaction,
    *,
    transactions: Sequence[BankTransaction],
    invoices: Sequence[Invoice],
    vendor_names: Iterable[str],
    unusual_multiple: int = 5,
) -> list[str]:
    """Return the flags (`MISSING_REFERENCE`, `REPEATED_PAYMENT`, ...). A flag never convicts."""
    return suspicion_flags(
        transaction,
        transactions=transactions,
        invoices=invoices,
        vendor_names=vendor_names,
        unusual_multiple=unusual_multiple,
    )
