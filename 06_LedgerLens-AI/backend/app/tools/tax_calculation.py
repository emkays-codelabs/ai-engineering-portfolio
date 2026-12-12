"""Tool `calculate_tax_difference` (docs/LLD.md sections 8 and 12): `Decimal` only, read-only."""

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal

from app.domain.tax import tax_difference, tax_differences
from app.domain.validators import validate_invoice_total
from app.schemas.findings import TaxDifference, ValidationIssue
from app.schemas.records import AccountingEntry, Invoice


def calculate_tax_difference(
    invoice: Invoice, entry: AccountingEntry, tolerance: Decimal = Decimal("0.01")
) -> TaxDifference:
    """Signed variance: invoice CGST + SGST minus booked tax (and total minus booked total)."""
    return tax_difference(invoice, entry, tolerance)


def calculate_all(
    invoices: Sequence[Invoice], entries: Sequence[AccountingEntry], tolerance: Decimal
) -> list[TaxDifference]:
    return tax_differences(invoices, entries, tolerance)


def check_tax_components(invoice: Invoice, tolerance: Decimal) -> list[ValidationIssue]:
    """Taxable + CGST + SGST must equal the total. An unequal CGST/SGST split is only a warning:
    the rates can legitimately differ, so it is a reason to look, never an error."""
    issues = validate_invoice_total(invoice, tolerance)
    if abs(invoice.cgst - invoice.sgst) > tolerance:
        issues.append(
            ValidationIssue(
                code="TAX_SPLIT_UNEQUAL",
                message=(
                    f"{invoice.invoice_id}: CGST {invoice.cgst} differs from SGST {invoice.sgst}"
                ),
                record_ref=invoice.invoice_id,
                severity="WARNING",
            )
        )
    return issues
