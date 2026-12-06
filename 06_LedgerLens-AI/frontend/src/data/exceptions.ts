import type { AuditException, EvidenceItem } from "../types";

const ST = "02_Synthetic_Bank_Statement.pdf";
const IN = "03_Synthetic_Vendor_Invoices.pdf";
const ev = (label: string, file: string, excerpt: string): EvidenceItem => ({
  label,
  file,
  location: "page reference shown by the real system (demo)",
  excerpt,
});

// The eight exceptions expected on the supplied data (docs/LLD.md section 14.2).
// "agentExplanation" is demo text standing in for a generated narrative; it never decides anything.
export const exceptions: AuditException[] = [
  {
    id: "EXC-001", type: "OVERPAYMENT", subject: "INV-101", amount: "118000.00", severity: "HIGH",
    sources: ["TXN-001", "TXN-010", "INV-101"], flags: [],
    deterministicFinding: "Payments matched to INV-101 total 236,000.00 against an invoice total of 118,000.00.",
    agentExplanation: "(Demo text) Two payments reference INV-101. The second payment arrived 16 days after the first.",
    recommendedAction: "Ask the vendor to confirm and refund or credit the surplus. The system does not move money.",
    evidence: [ev("Payment 1", ST, "TXN-001 2026-04-02 ACME OFFICE SYSTEMS INV-101 DR 118,000.00"), ev("Payment 2", ST, "TXN-010 2026-04-18 ACME OFFICE SYSTEMS INV-101 DR 118,000.00"), ev("Invoice", IN, "INV-101 total 118,000.00")],
    review: "PENDING",
  },
  {
    id: "EXC-002", type: "DUPLICATE_PAYMENT_CANDIDATE", subject: "INV-101", amount: "118000.00", amountNote: "MEDIUM: 16 days apart", severity: "MEDIUM",
    sources: ["TXN-001", "TXN-010"], flags: ["DAYS_APART_16"],
    deterministicFinding: "TXN-010 repeats TXN-001: same vendor, invoice reference and amount, 16 days apart. A candidate, not a conclusion.",
    agentExplanation: "(Demo text) Repeat payment inside the 30-day look-back window. Needs a person to confirm whether it was intended.",
    recommendedAction: "Review both payments against the vendor statement before classifying.",
    evidence: [ev("Original", ST, "TXN-001 N101"), ev("Repeat", ST, "TXN-010 N418")],
    review: "PENDING",
  },
  {
    id: "EXC-003", type: "OVERPAYMENT", subject: "INV-102", amount: "23600.00", severity: "HIGH",
    sources: ["TXN-002", "TXN-003", "INV-102"], flags: [],
    deterministicFinding: "Payments matched to INV-102 total 47,200.00 against an invoice total of 23,600.00.",
    agentExplanation: "(Demo text) Two UPI payments on the same day with different bank references.",
    recommendedAction: "Confirm with PAPER & PENS CO and recover the surplus.",
    evidence: [ev("Payment 1", ST, "TXN-002 U202 23,600.00"), ev("Payment 2", ST, "TXN-003 U203 23,600.00"), ev("Invoice", IN, "INV-102 total 23,600.00")],
    review: "PENDING",
  },
  {
    id: "EXC-004", type: "DUPLICATE_PAYMENT_CANDIDATE", subject: "INV-102", amount: "23600.00", amountNote: "HIGH: same day", severity: "HIGH",
    sources: ["TXN-002", "TXN-003"], flags: ["SAME_DAY"],
    deterministicFinding: "TXN-003 repeats TXN-002 on the same day with the same vendor and amount.",
    agentExplanation: "(Demo text) Same-day repeat; the different bank references may indicate a double submission.",
    recommendedAction: "Investigate the payment batch that produced both transfers.",
    evidence: [ev("Original", ST, "TXN-002 U202"), ev("Repeat", ST, "TXN-003 U203")],
    review: "PENDING",
  },
  {
    id: "EXC-005", type: "PARTIAL_PAYMENT", subject: "INV-103", amount: "59000.00", amountNote: "paid 59,000.00; outstanding 59,000.00", severity: "MEDIUM",
    sources: ["TXN-005", "INV-103"], flags: [],
    deterministicFinding: "INV-103 total 118,000.00; payments 59,000.00; outstanding 59,000.00.",
    agentExplanation: "(Demo text) One part-payment is recorded and no further payment follows in the period.",
    recommendedAction: "Confirm the payment schedule with TECHNOVA SERVICES.",
    evidence: [ev("Payment", ST, "TXN-005 N407 59,000.00"), ev("Invoice", IN, "INV-103 total 118,000.00")],
    review: "PENDING",
  },
  {
    id: "EXC-006", type: "UNMATCHED_BANK_DEBIT", subject: "TXN-008", amount: "35400.00", severity: "HIGH",
    sources: ["TXN-008"], flags: ["MISSING_REFERENCE", "VENDOR_WITHOUT_INVOICES", "AMOUNT_EQUALS_UNRELATED_INVOICE"],
    deterministicFinding: "TXN-008 to UNKNOWN CONSULTING has no reference and no invoice. Its amount equals INV-105, which is already settled by another vendor, so it is not matched.",
    agentExplanation: "(Demo text) Unknown payee with no supporting invoice. Equal amount alone is not evidence of a match.",
    recommendedAction: "Obtain the contract or approval for this payment.",
    evidence: [ev("Debit", ST, "TXN-008 2026-04-12 UNKNOWN CONSULTING NO-REF 35,400.00")],
    review: "PENDING",
  },
  {
    id: "EXC-007", type: "UNPAID_INVOICE", subject: "INV-107", amount: "29500.00", severity: "MEDIUM",
    sources: ["INV-107"], flags: [],
    deterministicFinding: "No payment is matched to INV-107 (total 29,500.00).",
    agentExplanation: "(Demo text) Invoice dated 2026-04-21; the statement period ends 2026-04-30.",
    recommendedAction: "Confirm the due date and schedule payment through normal approval.",
    evidence: [ev("Invoice", IN, "INV-107 PIXELWORKS DESIGN total 29,500.00")],
    review: "PENDING",
  },
  {
    id: "EXC-008", type: "TAX_MISMATCH", subject: "INV-106", amount: "1000.00", amountNote: "invoice GST 9,000.00 vs booked 8,000.00", severity: "MEDIUM",
    sources: ["INV-106", "ACC-INV-106"], flags: [],
    deterministicFinding: "Invoice CGST + SGST is 9,000.00; the accounting entry books 8,000.00. Difference 1,000.00.",
    agentExplanation: "(Demo text) The booked tax is lower than the invoice tax; the total ties.",
    recommendedAction: "Ask accounts to correct or explain the booked tax.",
    evidence: [ev("Invoice tax", IN, "INV-106 CGST 4,500.00 SGST 4,500.00"), ev("Accounting entry", "accounting_entries", "INV-106 booked_tax 8,000.00")],
    review: "PENDING",
  },
];
