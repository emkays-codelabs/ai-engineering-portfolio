// The Metrics & Observability page shows what the API sends, explains each metric, and never
// turns a missing value into zero.
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { axe } from "vitest-axe";
import { afterEach, describe, expect, it, vi } from "vitest";
import { api } from "../src/api/client";
import type { ApiMetric, ApiMetrics } from "../src/api/types";
import * as live from "../src/app/LiveData";
import { Metrics, shown } from "../src/features/metrics/Metrics";

const metric = (o: Partial<ApiMetric>): ApiMetric => ({
  id: "run.total", name: "Audit runs", category: "workflow", kind: "DB", unit: "count", status: "AVAILABLE",
  value: "3", numerator: null, denominator: null, breakdown: [], note: "", formula: "count(audit_runs)", source: "audit_runs", ...o,
});
const payload = (): ApiMetrics => ({
  generated_at: "2026-12-12T09:00:00+00:00", scope: "all runs",
  metrics: [
    metric({}),
    metric({ id: "run.success_rate", name: "Run success rate", unit: "ratio", value: "0.7500", numerator: "3", denominator: "4", formula: "completed / terminal" }),
    metric({ id: "find.provenance", name: "Evidence provenance completeness", category: "findings", unit: "ratio", status: "NOT_AVAILABLE", value: null, numerator: "0", denominator: "0", note: "no data: the denominator is zero" }),
    metric({ id: "exp.payment_side", name: "Payment-side exposure", category: "exposure", unit: "inr", value: "177000.00" }),
    metric({ id: "llm.cost", name: "Model cost", category: "llm", kind: "UNAVAILABLE", unit: "text", status: "NOT_AVAILABLE", value: null, note: "No verified EURI pricing; no cost is estimated." }),
    metric({ id: "qual.vendor_similarity", name: "Vendor-name similarity F1 (synthetic set)", category: "quality", kind: "EVAL", unit: "ratio", value: "0.8571", breakdown: [["precision", "0.8571"], ["recall", "0.8571"]] }),
    metric({ id: "qual.future", name: "Future measure", category: "quality", kind: "PROPOSED", status: "PROPOSED", value: null }),
  ],
  alerts: [{ id: "A-RUN-SUCCESS", metric_id: "run.success_rate", severity: "HIGH", state: "FIRING", message: "Run success rate is below the threshold.", threshold: "below 0.80" }],
});
const mount = () => {
  vi.spyOn(live, "useData").mockReturnValue({ runId: "r1" } as unknown as ReturnType<typeof live.useData>);
  return render(<MemoryRouter><Metrics /></MemoryRouter>);
};
afterEach(() => vi.restoreAllMocks());

describe("Metrics page", () => {
  it("formats by unit as strings and shows a dash, not zero, for a missing value", async () => {
    const spy = vi.spyOn(api, "metrics").mockResolvedValue(payload());
    mount();
    expect(await screen.findByLabelText("Run success rate value")).toHaveTextContent("75.00%");
    expect(screen.getByLabelText("Payment-side exposure value")).toHaveTextContent("₹ 177000.00");
    expect(screen.getByLabelText("Evidence provenance completeness value")).toHaveTextContent("—");
    expect(screen.getByText("3 of 4")).toBeInTheDocument();
    expect(spy).toHaveBeenCalledWith("r1");
  });
  it("explains each metric, groups them, and labels the unavailable and planned ones", async () => {
    vi.spyOn(api, "metrics").mockResolvedValue(payload());
    mount();
    await screen.findByText("Alerts");
    expect(screen.getByText("How to read this page")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Exposure (money at stake)" })).toBeInTheDocument();
    expect(screen.getByText("Needs attention")).toBeInTheDocument();
    expect(screen.getAllByText("What this means").length).toBe(7);
    expect(screen.getByText("completed / terminal")).toBeInTheDocument();
    expect(screen.getAllByText("Planned").length).toBe(2); // the legend and the card badge
    expect(screen.getByText(/no cost is estimated/)).toBeInTheDocument();
    expect(screen.getByText("Scored on an invented test set, not on your data")).toBeInTheDocument();
    expect(screen.getByLabelText("Vendor-name similarity F1 (synthetic set) value")).toHaveTextContent("85.71%");
  });
  it("switches to all runs and asks the API without a run id", async () => {
    const spy = vi.spyOn(api, "metrics").mockResolvedValue(payload());
    mount();
    await screen.findByText("Alerts");
    await userEvent.click(within(screen.getByRole("group", { name: "Scope" })).getByRole("button", { name: "All runs" }));
    await waitFor(() => expect(spy).toHaveBeenLastCalledWith(undefined));
  });
  it("reports a load failure instead of showing stale or zero numbers", async () => {
    vi.spyOn(api, "metrics").mockRejectedValue(new Error("The API is not reachable."));
    mount();
    expect(await screen.findByText("Metrics unavailable")).toBeInTheDocument();
    expect(screen.getByText("The API is not reachable.")).toBeInTheDocument();
  });
  it("has no accessibility violations", async () => {
    vi.spyOn(api, "metrics").mockResolvedValue(payload());
    const { container } = mount();
    await screen.findByText("Alerts");
    expect(await axe(container)).toHaveNoViolations();
  });
});

describe("shown()", () => {
  it("never parses numbers", () => {
    expect(shown(metric({ unit: "ratio", value: "1.0000" }))).toBe("100.00%");
    expect(shown(metric({ unit: "ratio", value: "0.0500" }))).toBe("5.00%");
    expect(shown(metric({ unit: "ratio", value: "0.0000" }))).toBe("0.00%");
    expect(shown(metric({ value: null }))).toBe("—");
  });
});
