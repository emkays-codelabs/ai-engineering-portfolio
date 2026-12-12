import type {
  ApiAction, ApiDecision, ApiMetrics, ApiFinding, ApiReport, ApiReviewItem, ApiRun, ApiRunSummary, ApiSettings, ApiTax,
  ApiTransaction, DecisionKind, DecisionOut, DocumentsResponse, RunCreated,
} from "./types";

export const API_BASE: string = (import.meta.env.VITE_API_URL as string | undefined) ?? "http://127.0.0.1:8000";
const V1 = `${API_BASE}/api/v1`;

export class ApiFailure extends Error {
  constructor(public status: number, public code: string, message: string) {
    super(message);
  }
}

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${V1}${path}`, init);
  } catch {
    throw new ApiFailure(0, "NETWORK", "The API is not reachable. Start it with `ledgerlens serve`.");
  }
  if (!res.ok) {
    const body = (await res.json().catch(() => null)) as { error?: { code: string; message: string } } | null;
    throw new ApiFailure(res.status, body?.error?.code ?? "HTTP_ERROR", body?.error?.message ?? res.statusText);
  }
  return (await res.json()) as T;
}

const json = (body: unknown): RequestInit => ({
  method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
});

// Every path below must exist in the backend OpenAPI document; tests/contract.test.ts enforces it.
export const api = {
  settings: () => call<ApiSettings>("/settings"),
  metrics: (runId?: string) => call<ApiMetrics>(runId ? `/metrics?run_id=${encodeURIComponent(runId)}` : "/metrics"),
  runs: () => call<ApiRun[]>("/runs"),
  run: (id: string) => call<ApiRunSummary>(`/runs/${id}`),
  startRun: (statement: File, invoices: File, start: string, end: string, forceNew: boolean) => {
    const form = new FormData();
    form.append("statement", statement);
    form.append("invoices", invoices);
    form.append("period_start", start);
    form.append("period_end", end);
    form.append("force_new", String(forceNew));
    return call<RunCreated>("/runs", { method: "POST", body: form });
  },
  resume: (id: string) => call<ApiRun>(`/runs/${id}/resume`, { method: "POST" }),
  documents: (id: string) => call<DocumentsResponse>(`/runs/${id}/documents`),
  transactions: (id: string) => call<ApiTransaction[]>(`/runs/${id}/transactions`),
  tax: (id: string) => call<ApiTax[]>(`/runs/${id}/tax-differences`),
  findings: (id: string) => call<ApiFinding[]>(`/runs/${id}/findings`),
  reviewItems: (id: string) => call<ApiReviewItem[]>(`/runs/${id}/review-items`),
  decisions: (id: string) => call<ApiDecision[]>(`/runs/${id}/review-decisions`),
  decide: (id: string, item: string, decision: DecisionKind, reviewer: string, comment: string, payload?: Record<string, unknown>) =>
    call<DecisionOut>(`/runs/${id}/review-decisions`, json({ item, decision, reviewer, comment: comment || null, ...(payload ? { payload } : {}) })),
  reports: (id: string) => call<ApiReport[]>(`/runs/${id}/reports`),
  makeReports: (id: string) => call<ApiReport[]>(`/runs/${id}/reports`, json({ formats: ["csv", "pdf", "xlsx"] })),
  actions: (id: string) => call<ApiAction[]>(`/runs/${id}/actions`),
  createAction: (exceptionId: number, body: { description: string; recorded_by: string; owner?: string; owner_role?: string; required_evidence?: string }) =>
    call<ApiAction>(`/findings/${exceptionId}/actions`, json(body)),
  updateAction: (actionId: number, body: { recorded_by: string; status?: string; comment?: string }) =>
    call<ApiAction>(`/actions/${actionId}`, { ...json(body), method: "PATCH" }),
  downloadUrl: (path: string) => `${API_BASE}${path}`,
};
