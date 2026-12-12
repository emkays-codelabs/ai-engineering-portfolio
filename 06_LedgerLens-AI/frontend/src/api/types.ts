// Mirrors backend/app/api/schemas.py. Money is a decimal string end to end; the UI never calculates.
export type Money = string;

export interface ApiRun {
  run_id: string;
  status: string;
  period_start: string;
  period_end: string;
  created_at: string;
  completed_at: string | null;
}
export interface RunCounts {
  transactions: number;
  matched: number;
  unmatched: number;
  findings: number;
  open_findings: number;
  findings_by_type: Record<string, number>;
}
export interface ApiRunSummary extends ApiRun { counts: RunCounts }
export interface RunCreated { run_id: string; status: string; reused: boolean }

export interface ApiDocument { document_id: number; doc_type: string; file_name: string; sha256: string; page_count: number | null }
export interface ApiIssue { code: string; severity: string; message: string; record_ref: string | null; source_page: number | null }
export interface DocumentsResponse { documents: ApiDocument[]; validation_issues: ApiIssue[] }

export interface ApiMatch { invoice_id: string | null; match_type: string; matched_amount: Money; confidence: string; review_status: string; rationale: string }
export interface ApiTransaction {
  transaction_id: string; date: string; mode: string; description: string; invoice_reference: string | null;
  direction: "DR" | "CR"; amount: Money; category: string | null; source_file: string; source_page: number | null;
  matches: ApiMatch[];
}
export interface ApiTax { invoice_id: string; entry_key: string; invoice_tax: Money; booked_tax: Money; difference: Money; total_difference: Money; is_mismatch: boolean }
export interface ApiSource { source_type: string; source_id: string; file: string; page: number | null }
export interface ApiFinding {
  exception_id: number; exception_type: string; severity: string; status: string; amount: Money;
  related_invoice: string; related_transaction: string; narrative: string; narrative_source: string;
  follow_up: string; sources: ApiSource[]; decisions: string[]; evidence_complete: boolean;
}
export interface ApiReviewItem { item: string; type: string; status: string; severity: string | null; amount: Money | null }
export interface ApiDecision { decision_id: number; item_type: string; decision: string; reviewer: string; comment: string | null; exception_id: number | null; created_at: string }
export type DecisionKind = "APPROVE" | "REJECT" | "REQUEST_MORE_EVIDENCE" | "CORRECT" | "ABORT";
export interface DecisionOut { decision_id: number; exception_status: string | null }
export type ActionStatus = "NOT_STARTED" | "IN_PROGRESS" | "WAITING_FOR_EVIDENCE" | "AWAITING_APPROVAL" | "BLOCKED" | "COMPLETED" | "CANCELLED" | "NOT_APPLICABLE";
export interface ApiAction {
  action_id: number; exception_id: number; description: string; owner: string | null; owner_role: string | null;
  required_evidence: string | null; status: ActionStatus; due_date: string | null; created_by: string; updated_by: string; updated_at: string;
}
export interface ApiReport { artifact_id: number; format: string; sha256: string; created_at: string; download_url: string }
export interface ApiSettings { thresholds: Record<string, string>; llm_enabled: boolean; euri_vision_enabled: boolean; reference_loaded: boolean }

export type MetricStatus = "AVAILABLE" | "NOT_AVAILABLE" | "PROPOSED";
export type MetricUnit = "count" | "ratio" | "seconds" | "hours" | "inr" | "text";
export interface ApiMetric {
  id: string; name: string; category: string; kind: "DB" | "PROCESS" | "EVAL" | "UNAVAILABLE" | "PROPOSED"; unit: MetricUnit;
  status: MetricStatus; value: string | null; numerator: string | null; denominator: string | null;
  breakdown: [string, string][]; note: string; formula: string; source: string;
}
export interface ApiAlert { id: string; metric_id: string; severity: "LOW" | "MEDIUM" | "HIGH"; state: "OK" | "FIRING" | "UNKNOWN"; message: string; threshold: string }
export interface ApiMetrics { generated_at: string; scope: string; metrics: ApiMetric[]; alerts: ApiAlert[] }
