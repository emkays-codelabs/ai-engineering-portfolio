// Money is a decimal string end to end. The UI formats it for display and never calculates with it.
export type Money = string;

export type Severity = "HIGH" | "MEDIUM" | "LOW";
export type TxnStatus = "MATCHED" | "PARTIAL" | "UNMATCHED" | "NON_INVOICE" | "REVIEW";
export type MatchType =
  | "EXACT_REF_AMOUNT"
  | "PARTIAL_REF"
  | "REF_SURPLUS"
  | "VENDOR_AMOUNT_WINDOW"
  | "FUZZY_CANDIDATE"
  | "NON_INVOICE"
  | "UNMATCHED";

export interface Transaction {
  id: string;
  date: string;
  channel: string;
  counterparty: string;
  reference: string;
  direction: "DR" | "CR";
  amount: Money;
  bankRef: string;
  category: string;
  matchType: MatchType;
  invoiceId: string | null;
  status: TxnStatus;
  duplicateOf?: string;
  note: string;
  sourceFile: string;
}

export interface Invoice {
  id: string;
  vendor: string;
  date: string;
  taxable: Money;
  cgst: Money;
  sgst: Money;
  total: Money;
  matched: Money;
  outstanding: Money;
  bookedTax: Money;
  taxVariance: Money;
  state: "SETTLED" | "OVERPAID" | "PARTIAL" | "UNPAID";
  sourceFile: string;
}

export type ExceptionType =
  | "OVERPAYMENT"
  | "DUPLICATE_PAYMENT_CANDIDATE"
  | "PARTIAL_PAYMENT"
  | "UNMATCHED_BANK_DEBIT"
  | "UNPAID_INVOICE"
  | "TAX_MISMATCH";

export type ReviewStatus = "PENDING" | "APPROVED" | "REJECTED" | "INVESTIGATION_REQUESTED";

export interface EvidenceItem {
  label: string;
  file: string;
  location: string;
  excerpt: string;
}

export interface AuditException {
  id: string;
  type: ExceptionType;
  subject: string;
  amount: Money;
  amountNote?: string;
  severity: Severity;
  sources: string[];
  flags: string[];
  deterministicFinding: string; // template text built from rules; empty when the server sent LLM text
  agentExplanation: string;
  recommendedAction: string;
  evidence: EvidenceItem[];
  review: ReviewStatus;
}

export type RunStatus = "COMPLETED" | "WAITING_FOR_REVIEW" | "RUNNING" | "FAILED";

export interface WorkflowStep {
  node: string;
  agent: string;
  status: "DONE" | "ACTIVE" | "PENDING" | "FAILED";
  detail: string;
}

export interface AuditRun {
  id: string;
  period: string;
  status: RunStatus;
  startedAt: string;
  statement: string;
  invoices: string;
  exceptions: number;
  retries: number;
  steps: WorkflowStep[];
  sample: boolean;
}

export interface DocumentRecord {
  id: string;
  name: string;
  kind: "BANK_STATEMENT" | "VENDOR_INVOICE";
  pages: number;
  records: number;
  extraction: "EXTRACTED" | "PROCESSING" | "FAILED";
  validation: "PASSED" | "FAILED" | "PENDING";
  validationNote: string;
  uploadedAt: string;
  simulated?: boolean;
}

export interface ActivityItem {
  id: string;
  at: string;
  text: string;
  status: "success" | "warning" | "danger" | "info" | "neutral";
}
