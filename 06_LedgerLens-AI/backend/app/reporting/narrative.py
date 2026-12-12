"""Templated narratives and follow-up text. Built from structured fields only: no LLM needed.

Wording is deliberately cautious: duplicates are "candidates", nothing is called fraud, and every
sentence is derived from stored values (docs/LLD.md sections 7 and 11).
"""

from __future__ import annotations

_FOLLOW_UP = {
    "OVERPAYMENT": "Ask the vendor about a refund or credit note. The system does not initiate it.",
    "DUPLICATE_PAYMENT_CANDIDATE": "Confirm with the vendor whether both payments were intended.",
    "PARTIAL_PAYMENT": "Confirm the payment schedule and follow up on the outstanding balance.",
    "UNPAID_INVOICE": "Confirm the due date and whether payment is scheduled.",
    "UNMATCHED_BANK_DEBIT": "Identify the payee and obtain the supporting invoice or approval.",
    "TAX_MISMATCH": "Ask accounting to correct the booked tax or explain the difference.",
    "AMOUNT_MISMATCH": "Compare the payment with the invoice and confirm the intended amount.",
    "AMBIGUOUS_MATCH_CANDIDATE": "Decide which invoice, if any, the payment settles.",
    "UNKNOWN_VENDOR": "Verify the payee against the approved vendor list.",
    "SUSPICIOUS_TRANSACTION": "Review the transaction against its supporting documents.",
}
_DEFAULT_FOLLOW_UP = "Review the cited source records and record a decision."


def follow_up(exception_type: str) -> str:
    return _FOLLOW_UP.get(exception_type, _DEFAULT_FOLLOW_UP)


def narrative(
    *,
    exception_type: str,
    severity: str,
    amount: str | None,
    explanation: str,
    source_ids: list[str],
) -> str:
    """One deterministic paragraph for a finding."""
    label = exception_type.replace("_", " ").lower()
    money = f" involving INR {amount}" if amount is not None else ""
    refs = ", ".join(source_ids) if source_ids else "no source records"
    return (
        f"{severity.title()}-severity {label}{money}. {explanation} "
        f"Source records: {refs}. This is a finding for human review, not a conclusion."
    )
