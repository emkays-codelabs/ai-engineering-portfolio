"""Names, colours and remedies shared by the PDF, the workbook and the CSV (ADR-15).

One place so the three outputs speak the same language. Colours are paired with a text label
everywhere they are used, so meaning never depends on colour alone. Remedies are recommendations
only: the system executes none of them.
"""

from __future__ import annotations

NAVY, BLUE, TEAL, PAPER = "0B1F3A", "123B63", "00A88F", "F5F8FC"

TYPE_LABEL = {
    "DUPLICATE_PAYMENT_CANDIDATE": "Duplicate payment candidate",
    "OVERPAYMENT": "Overpayment",
    "PARTIAL_PAYMENT": "Partial payment",
    "UNMATCHED_BANK_DEBIT": "Unmatched bank debit",
    "UNPAID_INVOICE": "Unpaid invoice",
    "AMOUNT_MISMATCH": "Amount mismatch",
    "TAX_MISMATCH": "Tax mismatch",
    "UNKNOWN_VENDOR_OR_REFERENCE": "Unknown vendor or reference",
    "SUSPICIOUS_TRANSACTION": "Suspicious transaction",
    "AMBIGUOUS_MATCH_CANDIDATE": "Ambiguous match candidate",
}
STATUS_LABEL = {
    "OPEN": "Open", "UNDER_REVIEW": "Under review", "RESOLVED": "Resolved",
    "DISMISSED": "Dismissed",
}  # fmt: skip
ACTION_LABEL = {
    "NOT_STARTED": "Not started", "IN_PROGRESS": "In progress",
    "WAITING_FOR_EVIDENCE": "Waiting for evidence", "AWAITING_APPROVAL": "Awaiting approval",
    "BLOCKED": "Blocked", "COMPLETED": "Completed", "CANCELLED": "Cancelled",
    "NOT_APPLICABLE": "Not applicable",
}  # fmt: skip

# (text colour, fill colour) as hex without '#'.
SEVERITY_COLOR = {
    "CRITICAL": ("FFFFFF", "7F1D1D"), "HIGH": ("FFFFFF", "DC2626"),
    "MEDIUM": ("422006", "FBBF24"), "LOW": ("FFFFFF", "2563EB"),
    "INFORMATIONAL": ("1F2937", "D1D5DB"),
}  # fmt: skip
STATUS_COLOR = {
    "OPEN": ("FFFFFF", "DC2626"), "UNDER_REVIEW": ("422006", "FBBF24"),
    "RESOLVED": ("FFFFFF", "15803D"), "DISMISSED": ("1F2937", "D1D5DB"),
}  # fmt: skip
ACTION_COLOR = {
    "COMPLETED": ("FFFFFF", "15803D"), "CANCELLED": ("1F2937", "D1D5DB"),
    "NOT_APPLICABLE": ("1F2937", "D1D5DB"),
}  # fmt: skip
PENDING_COLOR = ("422006", "FDE68A")  # any open action
AI_FILL, EVIDENCE_FILL = "DBEAFE", "F1F5F9"

NOT_ASSIGNED, NOT_RECORDED = "Not assigned", "Not recorded"

# type -> (what happened template parts are built from the stored explanation; these are the
# remedy, the evidence to obtain, the decision needed, the group and the role that usually acts)
REMEDY = {
    "DUPLICATE_PAYMENT_CANDIDATE": (
        "Verify both bank debits with the vendor and obtain payment confirmation. If the payment "
        "was genuinely duplicated, follow the authorised refund or credit-note process outside "
        "this system.",
        "Vendor payment confirmation; remittance advice for both debits",
        "Is the second payment a duplicate?",
        "Immediate investigation",
        "Accounts payable",
    ),
    "OVERPAYMENT": (
        "Verify the invoice and the payment allocation. Request a vendor credit note or refund "
        "where the surplus is confirmed.",
        "Invoice, bank debits, vendor statement of account",
        "Is the surplus confirmed and recoverable?",
        "Vendor confirmation required",
        "Accounts payable",
    ),
    "UNMATCHED_BANK_DEBIT": (
        "Identify the payee and obtain the supporting invoice, contract or payment approval.",
        "Payee identity; invoice, contract or approval for the debit",
        "Is the debit authorised and what does it pay for?",
        "Awaiting supporting evidence",
        "Finance controller",
    ),
    "PARTIAL_PAYMENT": (
        "Verify the payment schedule and the outstanding balance with the vendor.",
        "Payment schedule or agreement; vendor statement",
        "Is the remaining balance still due?",
        "Payment follow-up required",
        "Accounts payable",
    ),
    "UNPAID_INVOICE": (
        "Confirm the due date, the payment schedule and the approval status of the invoice.",
        "Invoice approval; due date; purchase order",
        "Should the invoice be paid, and when?",
        "Payment follow-up required",
        "Accounts payable",
    ),
    "TAX_MISMATCH": (
        "Reconcile the invoice tax with the accounting entry and request an authorised "
        "correction where necessary.",
        "Tax invoice; accounting entry; tax computation",
        "Which tax amount is correct?",
        "Tax review required",
        "Tax accountant",
    ),
}
_DEFAULT_REMEDY = (
    "Review the cited source records and record a decision.",
    "The cited source records",
    "What does the evidence show?",
    "Immediate investigation",
    "Reviewer",
)


def remedy(exception_type: str) -> tuple[str, str, str, str, str]:
    """(remedy, evidence to obtain, decision needed, management group, usual role)."""
    return REMEDY.get(exception_type, _DEFAULT_REMEDY)


def type_label(exception_type: str) -> str:
    return TYPE_LABEL.get(exception_type, exception_type.replace("_", " ").capitalize())


def status_label(status: str) -> str:
    return STATUS_LABEL.get(status, status.replace("_", " ").capitalize())


GROUP_ORDER = (
    "Immediate investigation",
    "Vendor confirmation required",
    "Accounting correction required",
    "Tax review required",
    "Payment follow-up required",
    "Awaiting supporting evidence",
    "No further action recommended",
)


def inr(value: str) -> str:
    """Display a decimal string as `INR 118,000.00`; an empty value stays empty."""
    if not value:
        return ""
    whole, _, frac = value.partition(".")
    sign = "-" if whole.startswith("-") else ""
    digits = whole.lstrip("-")
    return f"INR {sign}{int(digits):,}.{(frac + '00')[:2]}"
