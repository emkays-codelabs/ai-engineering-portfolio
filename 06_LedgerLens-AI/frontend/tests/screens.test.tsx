// T-32 and T-34: each data screen renders its empty and data states from the API shapes, a decision
// carries the reviewer name, and axe finds no serious violations.
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { axe } from "vitest-axe";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { ApiTax } from "../src/api/types";
import * as live from "../src/app/LiveData";
import { AuthProvider } from "../src/app/Auth";
import { Dashboard } from "../src/features/dashboard/Dashboard";
import { Documents } from "../src/features/documents/Documents";
import { HumanReview } from "../src/features/human-review/HumanReview";
import { Reconciliation } from "../src/features/reconciliation/Reconciliation";
import { Reports } from "../src/features/reports/Reports";
import { TaxIntelligence } from "../src/features/tax-intelligence/TaxIntelligence";
import type { AuditException, Transaction } from "../src/types";

const finding: AuditException = {
  id: "1", type: "OVERPAYMENT", subject: "INV-101 / TXN-010", amount: "118000.00", severity: "HIGH",
  sources: ["INV-101", "TXN-010"], flags: [], deterministicFinding: "INV-101 was paid twice.",
  agentExplanation: "", recommendedAction: "Ask the vendor about the surplus.",
  evidence: [{ label: "INVOICE", file: "03_Vendor_Invoices.pdf", location: "page 1", excerpt: "INV-101" }], review: "PENDING",
};
const txn: Transaction = {
  id: "TXN-001", date: "2026-04-03", channel: "NEFT", counterparty: "Apex Supplies", reference: "INV-101",
  direction: "DR", amount: "118000.00", bankRef: "", category: "", matchType: "EXACT_REF_AMOUNT", invoiceId: "INV-101",
  status: "MATCHED", note: "", sourceFile: "02_Synthetic_Bank_Statement.pdf",
};
const tax: ApiTax = { invoice_id: "INV-106", entry_key: "ACC:INV-106:2026-04-20", invoice_tax: "9000.00", booked_tax: "8000.00", difference: "1000.00", total_difference: "0.00", is_mismatch: true };

function base(over: Partial<ReturnType<typeof live.useData>> = {}): ReturnType<typeof live.useData> {
  return {
    phase: "ready", error: "", runs: [], runId: "r1", setRunId: vi.fn(), summary: null, exceptions: [], transactions: [], tax: [],
    docs: null, reviewItems: [], decisions: [], reports: [], settings: null, toasts: [], notify: vi.fn(),
    refresh: vi.fn(), startRun: vi.fn(), decide: vi.fn(async () => undefined), resume: vi.fn(), makeReports: vi.fn(), ...over,
  };
}
function show(ui: React.ReactElement, data: ReturnType<typeof live.useData>) {
  vi.spyOn(live, "useData").mockReturnValue(data);
  return render(<MemoryRouter><AuthProvider>{ui}</AuthProvider></MemoryRouter>);
}

beforeEach(() => { vi.restoreAllMocks(); sessionStorage.clear(); });

describe("empty states", () => {
  it.each([
    ["Dashboard", <Dashboard />, /No audit run yet/],
    ["Documents", <Documents />, /No documents/],
    ["Reconciliation", <Reconciliation />, /No transactions/],
    ["Tax", <TaxIntelligence />, /No accounting entries/],
    ["Reports", <Reports />, /No reports yet/],
    ["Human review", <HumanReview />, /Queue is empty/],
  ])("%s", (_n, ui, text) => {
    show(ui, base());
    expect(screen.getByText(text)).toBeInTheDocument();
  });
});

describe("data states show the API strings", () => {
  it("reconciliation lists transactions with the server amount", () => {
    show(<Reconciliation />, base({ transactions: [txn] }));
    expect(screen.getByText("TXN-001")).toBeInTheDocument();
    expect(screen.getByText(/1,18,000\.00/)).toBeInTheDocument();
  });
  it("tax shows the backend difference and flags the mismatch", () => {
    show(<TaxIntelligence />, base({ tax: [tax] }));
    expect(screen.getByText(/1,000\.00/)).toBeInTheDocument();
    expect(screen.getAllByText("Tax mismatch").length).toBeGreaterThan(0);
  });
  it("dashboard reports the server counts", () => {
    const counts = { transactions: 12, matched: 8, unmatched: 1, findings: 8, open_findings: 8, findings_by_type: { OVERPAYMENT: 2 } };
    show(<Dashboard />, base({ summary: { run_id: "abcdef12-0000", status: "WAITING_FOR_REVIEW", period_start: "2026-04-01", period_end: "2026-04-30", created_at: "x", completed_at: null, counts } }));
    expect(screen.getByText(/8 of 8 findings are not yet closed/)).toBeInTheDocument();
    expect(screen.getByText("12")).toBeInTheDocument();
  });
});

describe("human review", () => {
  const items = [{ item: "EXCEPTION:1", type: "OVERPAYMENT", status: "UNDER_REVIEW", severity: "HIGH", amount: "118000.00" }];
  it("sends the decision with the typed reviewer name", async () => {
    const decide = vi.fn(async () => undefined);
    show(<HumanReview />, base({ reviewItems: items, exceptions: [finding], decide }));
    const user = userEvent.setup();
    await user.click(screen.getByRole("button", { name: "Approve" }));
    const name = screen.getByLabelText(/Reviewer name/);
    await user.type(name, "Asha");
    await user.type(screen.getByLabelText("Comment"), "checked");
    await user.click(screen.getByRole("button", { name: /Confirm approve/ }));
    await waitFor(() => expect(decide).toHaveBeenCalledWith("EXCEPTION:1", "APPROVE", "Asha", "checked", undefined));
  });
  it("records the decision for the item the dialog was opened on, even if the queue re-orders", async () => {
    const second = { ...items[0], item: "EXCEPTION:2" };
    const decide = vi.fn(async () => undefined);
    const spy = vi.spyOn(live, "useData").mockReturnValue(base({ reviewItems: [items[0], second], exceptions: [finding], decide }));
    const user = userEvent.setup();
    const view = render(<MemoryRouter><AuthProvider><HumanReview /></AuthProvider></MemoryRouter>);
    await user.click(screen.getByRole("button", { name: "Approve", exact: true } as never));
    await user.type(screen.getByLabelText(/Reviewer name/), "Asha");
    // a background refresh puts a different item first while the dialog is open
    spy.mockReturnValue(base({ reviewItems: [second, items[0]], exceptions: [finding], decide }));
    view.rerender(<MemoryRouter><AuthProvider><HumanReview /></AuthProvider></MemoryRouter>);
    await user.click(screen.getByRole("button", { name: /Confirm approve/ }));
    await waitFor(() => expect(decide).toHaveBeenCalledWith("EXCEPTION:1", "APPROVE", "Asha", "", undefined));
  });
  it("blocks a blank reviewer name", async () => {
    const decide = vi.fn();
    show(<HumanReview />, base({ reviewItems: items, exceptions: [finding], decide }));
    const user = userEvent.setup();
    await user.click(screen.getByRole("button", { name: "Reject" }));
    expect(screen.getByRole("button", { name: /Confirm reject/ })).toBeDisabled();
    expect(decide).not.toHaveBeenCalled();
  });
  it("shows the server error when a decision is refused", async () => {
    const { ApiFailure } = await import("../src/api/client");
    const decide = vi.fn(async () => { throw new ApiFailure(409, "RULE_VIOLATION", "already decided"); });
    show(<HumanReview />, base({ reviewItems: items, exceptions: [finding], decide }));
    const user = userEvent.setup();
    await user.click(screen.getByRole("button", { name: "Approve" }));
    await user.type(screen.getByLabelText(/Reviewer name/), "Asha");
    await user.click(screen.getByRole("button", { name: /Confirm approve/ }));
    expect(await screen.findByRole("alert")).toHaveTextContent("already decided");
  });
});

describe("accessibility", () => {
  it.each([
    ["human review", <HumanReview />, { reviewItems: [{ item: "EXCEPTION:1", type: "OVERPAYMENT", status: "UNDER_REVIEW", severity: "HIGH", amount: "118000.00" }], exceptions: [finding] }],
    ["reconciliation", <Reconciliation />, { transactions: [txn] }],
    ["tax", <TaxIntelligence />, { tax: [tax] }],
    ["documents", <Documents />, {}],
  ])("%s has no serious violations", async (_n, ui, over) => {
    const { container } = show(ui, base(over as Partial<ReturnType<typeof live.useData>>));
    const results = await axe(container);
    const serious = results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
    expect(serious.map((v) => v.id)).toEqual([]);
  });
});
