// The mapping layer renames server values for the components. It must never present LLM text as a
// deterministic finding, never touch an amount, and reflect pending review matches.
import { describe, expect, it } from "vitest";
import { toException, toTransaction } from "../src/api/map";
import type { ApiFinding, ApiTransaction } from "../src/api/types";
import { formatInr } from "../src/lib/format";

const finding = (over: Partial<ApiFinding> = {}): ApiFinding => ({
  exception_id: 7, exception_type: "OVERPAYMENT", severity: "HIGH", status: "UNDER_REVIEW", amount: "118000.00",
  related_invoice: "INV-101", related_transaction: "TXN-010", narrative: "INV-101 paid twice.", narrative_source: "TEMPLATE",
  follow_up: "Ask the vendor.", sources: [{ source_type: "INVOICE", source_id: "INV-101", file: "03.pdf", page: 2 }],
  decisions: [], evidence_complete: true, ...over,
});
const txn = (matches: ApiTransaction["matches"]): ApiTransaction => ({
  transaction_id: "TXN-1", date: "2026-04-01", mode: "NEFT", description: "x", invoice_reference: null, direction: "DR",
  amount: "10.00", category: null, source_file: "s.pdf", source_page: 1, matches,
});
const match = (match_type: string, review_status = "NOT_REQUIRED") =>
  ({ invoice_id: null, match_type, matched_amount: "0.00", confidence: "1", review_status, rationale: "" });

describe("toException", () => {
  it("keeps the amount string untouched", () => {
    expect(toException(finding({ amount: "0.10" })).amount).toBe("0.10");
  });
  it("puts template text in the deterministic slot and nothing in the model slot", () => {
    const e = toException(finding());
    expect(e.deterministicFinding).toBe("INV-101 paid twice.");
    expect(e.agentExplanation).toBe("");
  });
  it("never shows LLM text as deterministic", () => {
    const e = toException(finding({ narrative_source: "LLM", narrative: "Model prose [INV-101]" }));
    expect(e.deterministicFinding).toBe("");
    expect(e.agentExplanation).toBe("Model prose [INV-101]");
  });
  it("maps closed statuses and keeps open ones pending", () => {
    expect(toException(finding({ status: "RESOLVED" })).review).toBe("APPROVED");
    expect(toException(finding({ status: "DISMISSED" })).review).toBe("REJECTED");
    expect(toException(finding({ status: "UNDER_REVIEW" })).review).toBe("PENDING");
  });
  it("flags incomplete evidence", () => {
    expect(toException(finding({ evidence_complete: false })).flags).toContain("Evidence incomplete");
  });
});

describe("toTransaction", () => {
  it.each([
    ["UNMATCHED", "UNMATCHED"], ["NON_INVOICE", "NON_INVOICE"], ["PARTIAL_REF", "PARTIAL"], ["EXACT_REF_AMOUNT", "MATCHED"],
  ])("%s -> %s", (type, status) => {
    expect(toTransaction(txn([match(type)])).status).toBe(status);
  });
  it("shows a pending candidate as under review, not matched", () => {
    expect(toTransaction(txn([match("FUZZY_CANDIDATE", "PENDING")])).status).toBe("REVIEW");
  });
  it("treats a transaction with no match as unmatched", () => {
    expect(toTransaction(txn([])).status).toBe("UNMATCHED");
  });
});

describe("formatInr works on strings", () => {
  it.each([
    ["118000.00", "₹1,18,000.00"], ["0.10", "₹0.10"], ["59000", "₹59,000.00"], ["1234567.5", "₹12,34,567.50"],
    ["-1000.00", "-₹1,000.00"], ["9007199254740993.01", "₹9,00,71,99,25,47,40,993.01"],
  ])("%s", (input, out) => expect(formatInr(input)).toBe(out));
  it("does not invent a number from garbage or empty input", () => {
    expect(formatInr("")).toBe("-");
    expect(formatInr("abc")).toBe("abc");
  });
});
