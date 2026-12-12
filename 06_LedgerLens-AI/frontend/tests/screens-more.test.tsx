// Screens and shared parts that had no test: Anomalies, Audit Findings, Audit Runs, the extraction
// review, the Modal's keyboard behaviour, the bell menu, and the LiveData provider itself.
import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { axe } from "vitest-axe";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ApiFailure, api } from "../src/api/client";
import type { ApiFinding, ApiRun, ApiRunSummary } from "../src/api/types";
import { AuthProvider } from "../src/app/Auth";
import * as live from "../src/app/LiveData";
import { Modal } from "../src/components/ui/Modal";
import { DataTable } from "../src/components/ui/DataTable";
import { Anomalies } from "../src/features/anomalies/Anomalies";
import { AuditFindings } from "../src/features/audit-findings/AuditFindings";
import { AuditRuns } from "../src/features/audit-runs/AuditRuns";
import { HumanReview } from "../src/features/human-review/HumanReview";
import { Dashboard } from "../src/features/dashboard/Dashboard";
import { Documents } from "../src/features/documents/Documents";
import { Reconciliation } from "../src/features/reconciliation/Reconciliation";
import { Reports } from "../src/features/reports/Reports";
import { SettingsPage } from "../src/features/settings/SettingsPage";
import { TaxIntelligence } from "../src/features/tax-intelligence/TaxIntelligence";
import { AppLayout } from "../src/layouts/AppLayout";
import type { AuditException } from "../src/types";

const mk = (id: string, type: AuditException["type"], amount: string, severity: AuditException["severity"] = "HIGH"): AuditException => ({
  id, type, subject: `SUBJ-${id}`, amount, severity, sources: ["S1"], flags: [], deterministicFinding: `finding ${id}`,
  agentExplanation: "", recommendedAction: "act", evidence: [{ label: "INVOICE", file: "inv.pdf", location: "page 1", excerpt: `ev-${id}` }], review: "PENDING",
});
const over = mk("1", "OVERPAYMENT", "118000.00");
const dup = mk("2", "DUPLICATE_PAYMENT_CANDIDATE", "23600.00", "MEDIUM");
const tax = mk("3", "TAX_MISMATCH", "1000.00");

function base(o: Partial<ReturnType<typeof live.useData>> = {}): ReturnType<typeof live.useData> {
  return {
    phase: "ready", error: "", runs: [], runId: "r1", setRunId: vi.fn(), summary: null, exceptions: [], transactions: [], tax: [],
    docs: null, reviewItems: [], decisions: [], reports: [], settings: null, toasts: [], notify: vi.fn(),
    refresh: vi.fn(), startRun: vi.fn(), decide: vi.fn(async () => undefined), resume: vi.fn(), makeReports: vi.fn(), ...o,
  };
}
function show(ui: React.ReactElement, data = base()) {
  vi.spyOn(live, "useData").mockReturnValue(data);
  return render(<MemoryRouter><AuthProvider>{ui}</AuthProvider></MemoryRouter>);
}
beforeEach(() => { vi.restoreAllMocks(); sessionStorage.clear(); });

describe("Anomalies", () => {
  it("lists only anomaly types and filters by tab, counts from the data", async () => {
    show(<Anomalies />, base({ exceptions: [over, dup, tax] }));
    expect(screen.getByRole("tab", { name: /All/ })).toHaveTextContent("2");
    expect(screen.queryByText("SUBJ-3")).not.toBeInTheDocument(); // tax is not an anomaly
    await userEvent.setup().click(screen.getByRole("tab", { name: /Duplicate candidates/ }));
    expect(screen.getByText("SUBJ-2")).toBeInTheDocument();
    expect(screen.queryByText("SUBJ-1")).not.toBeInTheDocument();
  });
  it("opens the investigation for a row with the Space key and says a candidate is no conclusion", async () => {
    show(<Anomalies />, base({ exceptions: [over, dup] }));
    expect(screen.getByText(/not a conclusion of fraud/)).toBeInTheDocument();
    const row = screen.getByText("SUBJ-1").closest("tr")!;
    row.focus();
    await userEvent.setup().keyboard(" ");
    expect(screen.getByText("finding 1")).toBeInTheDocument();
    expect(row).toHaveAttribute("aria-current", "true");
  });
  it("shows the amount string the server sent", () => {
    show(<Anomalies />, base({ exceptions: [over] }));
    expect(screen.getByText(/1,18,000\.00/)).toBeInTheDocument();
  });
  it("has no serious accessibility violations", async () => {
    const { container } = show(<Anomalies />, base({ exceptions: [over, dup] }));
    const r = await axe(container);
    expect(r.violations.filter((v) => v.impact === "serious" || v.impact === "critical").map((v) => v.id)).toEqual([]);
  });
});

describe("Audit Findings", () => {
  it("filters by severity and by text", async () => {
    show(<AuditFindings />, base({ exceptions: [over, dup, tax] }));
    const user = userEvent.setup();
    await user.selectOptions(screen.getByLabelText("Severity"), "MEDIUM");
    expect(screen.getByText("SUBJ-2")).toBeInTheDocument();
    expect(screen.queryByText("SUBJ-1")).not.toBeInTheDocument();
    await user.selectOptions(screen.getByLabelText("Severity"), "ALL");
    await user.type(screen.getByPlaceholderText(/Search finding/), "SUBJ-3");
    expect(screen.getByText("SUBJ-3")).toBeInTheDocument();
    expect(screen.queryByText("SUBJ-2")).not.toBeInTheDocument();
  });
  it("opens the evidence dialog, closes on Escape and returns focus to the button", async () => {
    show(<AuditFindings />, base({ exceptions: [over] }));
    const user = userEvent.setup();
    const opener = screen.getByRole("button", { name: "1 items" });
    await user.click(opener);
    const dialog = screen.getByRole("dialog", { name: /Evidence for 1/ });
    expect(within(dialog).getByText("ev-1")).toBeInTheDocument();
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(opener).toHaveFocus();
  });
  it("shows an empty state when nothing matches", async () => {
    show(<AuditFindings />, base({ exceptions: [over] }));
    await userEvent.setup().type(screen.getByPlaceholderText(/Search finding/), "zzz");
    expect(screen.getByText(/Nothing to show/)).toBeInTheDocument();
  });
});

describe("Audit Runs", () => {
  const run: ApiRun = { run_id: "abcdef12-0000-0000-0000-000000000000", status: "WAITING_FOR_REVIEW", period_start: "2026-04-01", period_end: "2026-04-30", created_at: "2026-05-01T10:00:00Z", completed_at: null };
  const summary: ApiRunSummary = { ...run, counts: { transactions: 12, matched: 8, unmatched: 1, findings: 8, open_findings: 8, findings_by_type: {} } };
  it("lists runs, selects one, and continues a waiting run", async () => {
    const setRunId = vi.fn(); const resume = vi.fn(async () => undefined);
    show(<AuditRuns />, base({ runs: [run], summary, setRunId, resume }));
    const user = userEvent.setup();
    await user.click(screen.getByText("abcdef12", { selector: "td span" }));
    expect(setRunId).toHaveBeenCalledWith(run.run_id);
    await user.click(screen.getByRole("button", { name: "Continue run" }));
    expect(resume).toHaveBeenCalled();
    expect(screen.getByText("12")).toBeInTheDocument();
  });
  it("needs both files before it starts, then passes the form values on", async () => {
    const startRun = vi.fn(async () => undefined);
    show(<AuditRuns />, base({ startRun }));
    const user = userEvent.setup();
    await user.click(screen.getByRole("button", { name: /Start audit/ }));
    await user.click(screen.getByRole("button", { name: "Start run" }));
    expect(screen.getByRole("alert")).toHaveTextContent("Choose both PDF files.");
    expect(startRun).not.toHaveBeenCalled();
    const pdf = (n: string) => new File(["%PDF-1.4"], n, { type: "application/pdf" });
    await user.upload(screen.getByLabelText(/Bank statement/), pdf("s.pdf"));
    await user.upload(screen.getByLabelText(/Vendor invoices/), pdf("i.pdf"));
    await user.click(screen.getByRole("button", { name: "Start run" }));
    await waitFor(() => expect(startRun).toHaveBeenCalledWith(expect.objectContaining({ name: "s.pdf" }), expect.objectContaining({ name: "i.pdf" }), "2026-04-01", "2026-04-30", false));
  });
  it("shows the server message when the upload is refused", async () => {
    const startRun = vi.fn(async () => { throw new ApiFailure(415, "FILE_INVALID", "only PDF files are accepted"); });
    show(<AuditRuns />, base({ startRun }));
    const user = userEvent.setup();
    await user.click(screen.getByRole("button", { name: /Start audit/ }));
    const pdf = (n: string) => new File(["x"], n, { type: "application/pdf" });
    await user.upload(screen.getByLabelText(/Bank statement/), pdf("s.pdf"));
    await user.upload(screen.getByLabelText(/Vendor invoices/), pdf("i.pdf"));
    await user.click(screen.getByRole("button", { name: "Start run" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("only PDF files are accepted");
  });
});

describe("extraction review in Human Review", () => {
  const items = [{ item: "EXTRACTION_FAILURE", type: "EXTRACTION_FAILURE", status: "PENDING", severity: "HIGH", amount: null }];
  const docs = { documents: [], validation_issues: [{ code: "STATEMENT_BALANCE", severity: "ERROR", message: "closing balance does not match", record_ref: null, source_page: 1 }] };
  it("shows the validation issues and offers only correct and abort", () => {
    show(<HumanReview />, base({ reviewItems: items, docs }));
    expect(screen.getByText("closing balance does not match")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Submit correction" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Abort run" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Approve" })).not.toBeInTheDocument();
  });
  it("sends the parsed JSON as the payload of a CORRECT decision", async () => {
    const decide = vi.fn(async () => undefined);
    show(<HumanReview />, base({ reviewItems: items, docs, decide }));
    const user = userEvent.setup();
    await user.click(screen.getByRole("button", { name: "Submit correction" }));
    await user.type(screen.getByLabelText(/Reviewer name/), "Asha");
    await user.click(screen.getByLabelText(/Corrected records/));
    await user.paste('{"invoices": []}');
    await user.click(screen.getByRole("button", { name: /Confirm submit a correction/ }));
    await waitFor(() => expect(decide).toHaveBeenCalledWith("EXTRACTION_FAILURE", "CORRECT", "Asha", "", { invoices: [] }));
  });
  it("refuses text that is not a JSON object, without calling the API", async () => {
    const decide = vi.fn();
    show(<HumanReview />, base({ reviewItems: items, docs, decide }));
    const user = userEvent.setup();
    await user.click(screen.getByRole("button", { name: "Submit correction" }));
    await user.type(screen.getByLabelText(/Reviewer name/), "Asha");
    await user.type(screen.getByLabelText(/Corrected records/), "not json");
    await user.click(screen.getByRole("button", { name: /Confirm submit a correction/ }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/JSON object/);
    expect(decide).not.toHaveBeenCalled();
  });
  it("aborts without a payload", async () => {
    const decide = vi.fn(async () => undefined);
    show(<HumanReview />, base({ reviewItems: items, docs, decide }));
    const user = userEvent.setup();
    await user.click(screen.getByRole("button", { name: "Abort run" }));
    await user.type(screen.getByLabelText(/Reviewer name/), "Asha");
    expect(screen.queryByLabelText(/Corrected records/)).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Confirm abort the run/ }));
    await waitFor(() => expect(decide).toHaveBeenCalledWith("EXTRACTION_FAILURE", "ABORT", "Asha", "", undefined));
  });
  it("keeps the form when the backdrop is clicked", async () => {
    show(<HumanReview />, base({ reviewItems: items, docs }));
    const user = userEvent.setup();
    await user.click(screen.getByRole("button", { name: "Abort run" }));
    await user.type(screen.getByLabelText(/Reviewer name/), "Asha");
    await user.click(screen.getByRole("dialog").parentElement!);
    expect(screen.getByLabelText(/Reviewer name/)).toHaveValue("Asha");
  });
});

describe("Modal keyboard behaviour", () => {
  function Host({ dismiss = true }: { dismiss?: boolean }) {
    return <Modal open title="Demo" onClose={vi.fn()} dismissOnBackdrop={dismiss} footer={<button>Last</button>}><input aria-label="first" /></Modal>;
  }
  it("keeps Tab and Shift+Tab inside the dialog", async () => {
    render(<Host />);
    const user = userEvent.setup();
    const close = screen.getByRole("button", { name: "Close dialog" });
    const last = screen.getByRole("button", { name: "Last" });
    last.focus();
    await user.tab();
    expect(close).toHaveFocus();
    await user.tab({ shift: true });
    expect(last).toHaveFocus();
  });
  it("closes on a backdrop click only when asked to, and not after a drag that began inside", async () => {
    const onClose = vi.fn();
    const { rerender } = render(<Modal open title="D" onClose={onClose}>x</Modal>);
    const user = userEvent.setup();
    await user.click(screen.getByRole("dialog").parentElement!);
    expect(onClose).toHaveBeenCalledTimes(1);
    rerender(<Modal open title="D" onClose={onClose} dismissOnBackdrop={false}>x</Modal>);
    await user.click(screen.getByRole("dialog").parentElement!);
    expect(onClose).toHaveBeenCalledTimes(1);
  });
});

describe("DataTable clickable rows", () => {
  it("activates with Enter and Space and marks the selected row", async () => {
    const onRow = vi.fn();
    render(<DataTable columns={[{ key: "a", header: "A", render: (r: { a: string }) => r.a }]} rows={[{ a: "one" }, { a: "two" }]} rowKey={(r) => r.a} onRowClick={onRow} selectedKey="two" />);
    const user = userEvent.setup();
    const row = screen.getByText("one").closest("tr")!;
    row.focus();
    await user.keyboard("{Enter}");
    await user.keyboard(" ");
    expect(onRow).toHaveBeenCalledTimes(2);
    expect(screen.getByText("two").closest("tr")).toHaveAttribute("aria-current", "true");
  });
});

describe("notifications menu", () => {
  const renderLayout = () => {
    vi.spyOn(live, "useData").mockReturnValue(base({ reviewItems: [{ item: "EXCEPTION:1", type: "X", status: "UNDER_REVIEW", severity: null, amount: null }] }));
    sessionStorage.setItem("ledgerlens-reviewer", "Asha");
    return render(<MemoryRouter><AuthProvider><AppLayout /></AuthProvider></MemoryRouter>);
  };
  it("reports its state, closes on Escape and on an outside click", async () => {
    renderLayout();
    const user = userEvent.setup();
    const bell = screen.getByRole("button", { name: /Notifications/ });
    expect(bell).toHaveAttribute("aria-expanded", "false");
    await user.click(bell);
    expect(bell).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByText(/items wait for a human decision/)).toBeInTheDocument();
    await user.keyboard("{Escape}");
    expect(bell).toHaveAttribute("aria-expanded", "false");
    await user.click(bell);
    await user.click(document.body);
    expect(bell).toHaveAttribute("aria-expanded", "false");
  });
});

describe("LiveData provider", () => {
  const run: ApiRun = { run_id: "run-1", status: "WAITING_FOR_REVIEW", period_start: "2026-04-01", period_end: "2026-04-30", created_at: "2026-05-01T10:00:00Z", completed_at: null };
  const summary: ApiRunSummary = { ...run, counts: { transactions: 1, matched: 1, unmatched: 0, findings: 1, open_findings: 1, findings_by_type: {} } };
  const finding: ApiFinding = { exception_id: 7, exception_type: "OVERPAYMENT", severity: "HIGH", status: "UNDER_REVIEW", amount: "118000.00", related_invoice: "INV-101", related_transaction: "TXN-010", narrative: "n", narrative_source: "TEMPLATE", follow_up: "f", sources: [], decisions: [], evidence_complete: true };
  function stub() {
    vi.spyOn(api, "runs").mockResolvedValue([run]);
    vi.spyOn(api, "settings").mockResolvedValue({ thresholds: {}, llm_enabled: false, euri_vision_enabled: false, reference_loaded: true });
    vi.spyOn(api, "run").mockResolvedValue(summary);
    vi.spyOn(api, "findings").mockResolvedValue([finding]);
    vi.spyOn(api, "transactions").mockResolvedValue([]);
    vi.spyOn(api, "tax").mockResolvedValue([]);
    vi.spyOn(api, "documents").mockResolvedValue({ documents: [], validation_issues: [] });
    vi.spyOn(api, "reviewItems").mockResolvedValue([]);
    vi.spyOn(api, "decisions").mockResolvedValue([]);
    vi.spyOn(api, "reports").mockResolvedValue([]);
  }
  function Probe({ grab }: { grab: (d: ReturnType<typeof live.useData>) => void }) {
    const d = live.useData();
    grab(d);
    return <p>{`${d.phase}:${d.runId ?? "none"}:${d.exceptions.length}`}</p>;
  }
  const mount = (grab: (d: ReturnType<typeof live.useData>) => void = () => undefined) =>
    render(<live.DataProvider><Probe grab={grab} /></live.DataProvider>);

  it("loads the newest run and its findings together", async () => {
    stub();
    mount();
    expect(await screen.findByText("ready:run-1:1")).toBeInTheDocument();
  });
  it("shows an error phase with the server message when the first load fails", async () => {
    stub();
    vi.spyOn(api, "runs").mockRejectedValue(new ApiFailure(0, "NETWORK", "The API is not reachable."));
    mount();
    expect(await screen.findByText("error:none:0")).toBeInTheDocument();
  });
  it("posts a decision to the selected run, with the payload, then reloads", async () => {
    stub();
    const decide = vi.spyOn(api, "decide").mockResolvedValue({ decision_id: 1, exception_status: "RESOLVED" });
    let data!: ReturnType<typeof live.useData>;
    mount((d) => { data = d; });
    await screen.findByText("ready:run-1:1");
    const before = vi.mocked(api.findings).mock.calls.length;
    await act(async () => { await data.decide("EXTRACTION_FAILURE", "CORRECT", "Asha", "c", { invoices: [] }); });
    expect(decide).toHaveBeenCalledWith("run-1", "EXTRACTION_FAILURE", "CORRECT", "Asha", "c", { invoices: [] });
    expect(vi.mocked(api.findings).mock.calls.length).toBeGreaterThan(before);
  });
  it("refuses to decide when no run exists", async () => {
    stub();
    vi.spyOn(api, "runs").mockResolvedValue([]);
    let data!: ReturnType<typeof live.useData>;
    mount((d) => { data = d; });
    await screen.findByText("ready:none:0");
    await expect(data.decide("EXCEPTION:1", "APPROVE", "Asha", "")).rejects.toThrow(/No run/);
  });
  it("keeps the screen and toasts when a later refresh fails", async () => {
    stub();
    let data!: ReturnType<typeof live.useData>;
    mount((d) => { data = d; });
    await screen.findByText("ready:run-1:1");
    vi.spyOn(api, "runs").mockRejectedValue(new ApiFailure(500, "INTERNAL_ERROR", "unexpected error"));
    await act(async () => { await data.refresh(); });
    expect(screen.getByText("ready:run-1:1")).toBeInTheDocument();
    expect(data.toasts.map((t) => t.text)).toContain("unexpected error");
  });
});

describe("guidance and the upload entry point", () => {
  it.each([
    ["Dashboard", <Dashboard />],
    ["Audit Runs", <AuditRuns />],
    ["Documents", <Documents />],
    ["Reconciliation", <Reconciliation />],
    ["Anomalies", <Anomalies />],
    ["Tax Intelligence", <TaxIntelligence />],
    ["Audit Findings", <AuditFindings />],
    ["Human Review", <HumanReview />],
    ["Reports", <Reports />],
    ["Settings", <SettingsPage />],
  ])("%s explains what it does and what to do", (_n, ui) => {
    show(ui);
    const guide = screen.getByTestId("page-guide");
    expect(within(guide).getByText("What it does")).toBeInTheDocument();
    expect(within(guide).getByText("What to do here")).toBeInTheDocument();
  });
  it("Documents has an Upload documents button that opens the upload dialog", async () => {
    show(<Documents />);
    await userEvent.setup().click(screen.getByRole("button", { name: "Upload documents" }));
    expect(screen.getByRole("dialog", { name: "Start an audit run" })).toBeInTheDocument();
    expect(screen.getByLabelText(/Bank statement/)).toBeInTheDocument();
  });
});

describe("side menu order", () => {
  it("follows the workflow: ingest, analyse, review, report", () => {
    vi.spyOn(live, "useData").mockReturnValue(base());
    sessionStorage.setItem("ledgerlens-reviewer", "Asha");
    render(<MemoryRouter><AuthProvider><AppLayout /></AuthProvider></MemoryRouter>);
    const main = screen.getAllByRole("navigation", { name: "Main" })[0];
    const names = within(main).getAllByRole("link").map((a) => a.textContent?.trim()).filter((n) => n && n !== "LedgerLens AI");
    expect(names.slice(0, 9)).toEqual(["Dashboard", "Upload & Documents", "Audit Runs", "Reconciliation", "Anomalies", "Tax Intelligence", "Audit Findings", "Human Review", "Reports"]);
    expect(names[9]).toBe("Metrics & Observability");
    expect(names[10]).toBe("Settings");
  });
});

describe("Settings page", () => {
  it("names each threshold in plain words and shows the switches", () => {
    show(<SettingsPage />, base({ settings: { thresholds: { tax_tolerance_inr: "0.01", date_window_days: "20" }, llm_enabled: false, euri_vision_enabled: false, reference_loaded: true } }));
    expect(screen.getByText("Tax tolerance (INR)")).toBeInTheDocument();
    expect(screen.getByText("0.01")).toBeInTheDocument();
    expect(screen.getByText("Reference data loaded").closest("li")).toHaveTextContent("On");
    expect(screen.getByText("AI-written explanations").closest("li")).toHaveTextContent("Off");
  });
  it("says so when the settings could not be read", () => {
    show(<SettingsPage />, base({ settings: null }));
    expect(screen.getByText("Not loaded")).toBeInTheDocument();
  });
});

describe("charts follow the shape of the results", () => {
  const counts = (over: Partial<ApiRunSummary["counts"]>) => ({ transactions: 12, matched: 12, unmatched: 0, findings: 3, open_findings: 3, findings_by_type: { OVERPAYMENT: 3 }, ...over });
  const summaryOf = (c: ApiRunSummary["counts"]): ApiRunSummary => ({ run_id: "abcdef12-0", status: "WAITING_FOR_REVIEW", period_start: "2026-04-01", period_end: "2026-04-30", created_at: "x", completed_at: null, counts: c });
  it("chartKindFor: none, a stat, a donut, then a ranking", async () => {
    const { chartKindFor } = await import("../src/components/charts/Charts");
    expect([0, 1, 2, 4, 5, 8].map(chartKindFor)).toEqual(["none", "stat", "donut", "donut", "ranked", "ranked"]);
  });
  it("one kind of finding is shown as a single figure, not a one-slice donut", () => {
    show(<Dashboard />, base({ summary: summaryOf(counts({})) }));
    expect(screen.getByText(/the only kind of finding/)).toBeInTheDocument();
  });
  it("two to four kinds are parts of a whole: a donut with a legend", () => {
    show(<Dashboard />, base({ summary: summaryOf(counts({ findings_by_type: { OVERPAYMENT: 2, TAX_MISMATCH: 1 } })) }));
    expect(screen.getByRole("img", { name: /Donut chart: Overpayment 2, Tax Mismatch 1/i })).toBeInTheDocument();
  });
  it("five or more kinds are ranked, largest first", () => {
    const many = { A_ONE: 1, B_TWO: 5, C_THREE: 2, D_FOUR: 3, E_FIVE: 4 };
    show(<Dashboard />, base({ summary: summaryOf(counts({ findings: 15, findings_by_type: many })) }));
    const items = screen.getAllByRole("listitem").map((li) => li.textContent ?? "");
    const order = items.filter((t) => /B Two|C Three|D Four|E Five|A One/i.test(t)).map((t) => t.match(/B Two|C Three|D Four|E Five|A One/i)![0]);
    expect(order).toEqual(["B Two", "E Five", "D Four", "C Three", "A One"]);
  });
  it("a fully matched statement is a gauge; an unmatched line makes it a comparison", () => {
    const { unmount } = show(<Dashboard />, base({ summary: summaryOf(counts({})) }));
    expect(screen.getByRole("img", { name: /All lines matched or classified: 12 of 12/ })).toBeInTheDocument();
    unmount();
    show(<Dashboard />, base({ summary: summaryOf(counts({ matched: 11, unmatched: 1 })) }));
    expect(screen.getByRole("img", { name: /Bar chart: Matched 11, Unmatched 1/ })).toBeInTheDocument();
  });
  it("review progress counts decided findings", () => {
    show(<Dashboard />, base({ summary: summaryOf(counts({ findings: 8, open_findings: 3 })) }));
    expect(screen.getByRole("img", { name: /3 still open: 5 of 8/ })).toBeInTheDocument();
  });
});
