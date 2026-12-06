import type { AuditRun, WorkflowStep } from "../types";

const steps = (activeIndex: number, failedIndex = -1): WorkflowStep[] => {
  const all: [string, string, string][] = [
    ["intake_node", "NEXUS", "Files accepted"],
    ["extraction_node", "DOCUVISION", "Text extracted"],
    ["validation_node", "DOCUVISION", "Totals and balance checked"],
    ["database_load_node", "RECONEX", "Records stored; transactions categorised"],
    ["reconciliation_node", "RECONEX", "One cascade pass"],
    ["retry_decision_node", "NEXUS", "Bounded retry decision"],
    ["anomaly_analysis_node", "SENTRIX", "Duplicate and overpayment rules"],
    ["tax_analysis_node", "TAXORA", "Invoice versus accounting tax"],
    ["audit_review_node", "AUDITRA", "Findings and evidence"],
    ["human_review_node", "NEXUS", "Waiting for a reviewer"],
    ["report_generation_node", "service", "CSV and PDF"],
    ["completion_node", "NEXUS", "Run closed"],
  ];
  return all.map(([node, agent, detail], i) => ({
    node, agent, detail,
    status: i === failedIndex ? "FAILED" : i < activeIndex ? "DONE" : i === activeIndex ? "ACTIVE" : "PENDING",
  }));
};

// RUN-003 is the supplied April 2026 dataset. RUN-001 and RUN-002 are invented demo history.
export const runs: AuditRun[] = [
  { id: "RUN-003", period: "2026-04-01 to 2026-04-30", status: "WAITING_FOR_REVIEW", startedAt: "2026-12-06 10:42", statement: "02_Synthetic_Bank_Statement.pdf", invoices: "03_Synthetic_Vendor_Invoices.pdf", exceptions: 8, retries: 1, steps: steps(9), sample: false },
  { id: "RUN-002", period: "2026-03-01 to 2026-03-31 (sample)", status: "COMPLETED", startedAt: "2026-11-28 15:10", statement: "sample_statement_mar.pdf", invoices: "sample_invoices_mar.pdf", exceptions: 3, retries: 0, steps: steps(12), sample: true },
  { id: "RUN-001", period: "2026-02-01 to 2026-02-28 (sample)", status: "FAILED", startedAt: "2026-11-20 09:05", statement: "sample_statement_feb.pdf", invoices: "sample_invoices_feb.pdf", exceptions: 0, retries: 0, steps: steps(2, 2), sample: true },
];
