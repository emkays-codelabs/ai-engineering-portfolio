// Display mapping only: server values are renamed for the existing components, never recalculated.
import type { AuditException, ReviewStatus, Severity, Transaction, TxnStatus, MatchType, ExceptionType } from "../types";
import type { ApiFinding, ApiTransaction } from "./types";

const REVIEW: Record<string, ReviewStatus> = { RESOLVED: "APPROVED", DISMISSED: "REJECTED" };

export function toException(f: ApiFinding): AuditException {
  return {
    id: String(f.exception_id),
    type: f.exception_type as ExceptionType,
    subject: [f.related_invoice, f.related_transaction].filter(Boolean).join(" / "),
    amount: f.amount,
    severity: f.severity as Severity,
    sources: f.sources.map((s) => s.source_id),
    flags: f.evidence_complete ? [] : ["Evidence incomplete"],
    deterministicFinding: f.narrative_source === "LLM" ? "" : f.narrative,
    agentExplanation: f.narrative_source === "LLM" ? f.narrative : "",
    recommendedAction: f.follow_up,
    evidence: f.sources.map((s) => ({
      label: s.source_type, file: s.file, location: s.page ? `page ${s.page}` : "", excerpt: s.source_id,
    })),
    review: REVIEW[f.status] ?? "PENDING",
  };
}

export function toTransaction(t: ApiTransaction): Transaction {
  // a pending review match is the one a person still has to look at, so it takes precedence
  const m = t.matches.find((x) => x.review_status === "PENDING") ?? t.matches[0];
  const matchType = (m?.match_type ?? "UNMATCHED") as MatchType;
  const status: TxnStatus =
    matchType === "UNMATCHED" ? "UNMATCHED"
    : matchType === "NON_INVOICE" ? "NON_INVOICE"
    : matchType === "PARTIAL_REF" ? "PARTIAL"
    : t.matches.some((x) => x.review_status === "PENDING") ? "REVIEW"
    : "MATCHED";
  return {
    id: t.transaction_id, date: t.date, channel: t.mode, counterparty: t.description,
    reference: t.invoice_reference ?? "", direction: t.direction, amount: t.amount, bankRef: "",
    category: t.category ?? "", matchType, invoiceId: m?.invoice_id ?? null, status,
    note: m?.rationale ?? "", sourceFile: t.source_file,
  };
}
