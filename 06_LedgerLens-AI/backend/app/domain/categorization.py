"""Transaction categorization (docs/LLD.md section 5.2). Runs before the matching cascade."""

from __future__ import annotations

from collections.abc import Iterable

from app.domain.normalization import normalize_name, normalize_reference
from app.schemas.enums import Direction, TxnCategory


def categorize(
    *,
    direction: Direction,
    mode: str,
    description: str,
    reference: str | None,
    vendor_names: Iterable[str],
) -> TxnCategory:
    """Apply the ordered rules; the first match wins.

    1. a credit is a customer receipt; 2. bank charges; 3. GST/statutory payments;
    4. a debit whose normalized payee equals a normalized vendor name is a vendor payment;
    5. anything else is OTHER (a debit here raises UNKNOWN_VENDOR_OR_REFERENCE).
    """
    ref = normalize_reference(reference)
    desc = description.upper()
    if direction is Direction.CR:
        return TxnCategory.CUSTOMER_RECEIPT
    if (
        mode.upper().strip() == "BANK CHG"
        or ref.startswith("CHG-")
        or "BANK SERVICE CHARGE" in desc
    ):
        return TxnCategory.BANK_CHARGE
    if "GST PAYMENT" in desc or ref.startswith("GST-"):
        return TxnCategory.GST_STATUTORY_PAYMENT
    if normalize_name(description) in {normalize_name(v) for v in vendor_names}:
        return TxnCategory.VENDOR_PAYMENT
    return TxnCategory.OTHER
