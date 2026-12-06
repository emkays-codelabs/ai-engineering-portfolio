import type { ActivityItem, DocumentRecord } from "../types";

export const documents: DocumentRecord[] = [
  { id: "DOC-001", name: "02_Synthetic_Bank_Statement.pdf", kind: "BANK_STATEMENT", pages: 1, records: 12, extraction: "EXTRACTED", validation: "PASSED", validationNote: "Opening 500,000.00 + credits 59,000.00 - debits 537,790.00 = closing 21,210.00", uploadedAt: "2026-12-06 10:41" },
  { id: "DOC-002", name: "03_Synthetic_Vendor_Invoices.pdf", kind: "VENDOR_INVOICE", pages: 7, records: 7, extraction: "EXTRACTED", validation: "PASSED", validationNote: "taxable + CGST + SGST = total for all 7 invoices", uploadedAt: "2026-12-06 10:41" },
  { id: "DOC-003", name: "sample_statement_mar.pdf", kind: "BANK_STATEMENT", pages: 2, records: 9, extraction: "EXTRACTED", validation: "PASSED", validationNote: "Sample document (demo)", uploadedAt: "2026-11-28 15:08" },
  { id: "DOC-004", name: "sample_statement_feb.pdf", kind: "BANK_STATEMENT", pages: 1, records: 0, extraction: "FAILED", validation: "FAILED", validationNote: "PDF_PARSE_FAILED: file is truncated (demo)", uploadedAt: "2026-11-20 09:04" },
];

export const activity: ActivityItem[] = [
  { id: "A1", at: "2026-12-06 10:58", text: "RUN-003 reached the human-review gate: 4 HIGH exceptions", status: "warning" },
  { id: "A2", at: "2026-12-06 10:57", text: "RUN-003 reconciliation retry stopped: NO_PROGRESS", status: "info" },
  { id: "A3", at: "2026-12-06 10:44", text: "Statement balance check passed (closing 21,210.00)", status: "success" },
  { id: "A4", at: "2026-11-28 15:30", text: "RUN-002 completed with 3 reviewed findings (sample)", status: "success" },
  { id: "A5", at: "2026-11-20 09:06", text: "RUN-001 failed: PDF_PARSE_FAILED (sample)", status: "danger" },
];

export const trend = [
  { run: "RUN-001", exceptions: 0 },
  { run: "RUN-002", exceptions: 3 },
  { run: "RUN-003", exceptions: 8 },
];
