import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { ApiFailure, api } from "../api/client";
import { toException, toTransaction } from "../api/map";
import type {
  ApiDecision, ApiReport, ApiReviewItem, ApiRun, ApiRunSummary, ApiSettings, ApiTax, DecisionKind, DocumentsResponse,
} from "../api/types";
import type { AuditException, Transaction } from "../types";

interface Toast { id: number; text: string }
type Phase = "loading" | "ready" | "error";

interface LiveData {
  phase: Phase;
  error: string;
  runs: ApiRun[];
  runId: string | null;
  setRunId: (id: string) => void;
  summary: ApiRunSummary | null;
  exceptions: AuditException[];
  transactions: Transaction[];
  tax: ApiTax[];
  docs: DocumentsResponse | null;
  reviewItems: ApiReviewItem[];
  decisions: ApiDecision[];
  reports: ApiReport[];
  settings: ApiSettings | null;
  toasts: Toast[];
  notify: (text: string) => void;
  refresh: () => Promise<void>;
  startRun: (statement: File, invoices: File, start: string, end: string, force: boolean) => Promise<void>;
  decide: (item: string, decision: DecisionKind, reviewer: string, comment: string, payload?: Record<string, unknown>) => Promise<void>;
  resume: () => Promise<void>;
  makeReports: () => Promise<void>;
}

const Ctx = createContext<LiveData | null>(null);
export const useData = (): LiveData => {
  const v = useContext(Ctx);
  if (!v) throw new Error("useData outside DataProvider");
  return v;
};
const message = (e: unknown) => (e instanceof ApiFailure ? e.message : "Unexpected error");

// All figures come from the API. The provider fetches and renames; it never adds or compares money.
export function DataProvider({ children }: { children: ReactNode }) {
  const [phase, setPhase] = useState<Phase>("loading");
  const [error, setError] = useState("");
  const [runs, setRuns] = useState<ApiRun[]>([]);
  const [runId, setRunId] = useState<string | null>(null);
  const [summary, setSummary] = useState<ApiRunSummary | null>(null);
  const [exceptions, setExceptions] = useState<AuditException[]>([]);
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [tax, setTax] = useState<ApiTax[]>([]);
  const [docs, setDocs] = useState<DocumentsResponse | null>(null);
  const [reviewItems, setReviewItems] = useState<ApiReviewItem[]>([]);
  const [decisions, setDecisions] = useState<ApiDecision[]>([]);
  const [reports, setReports] = useState<ApiReport[]>([]);
  const [settings, setSettings] = useState<ApiSettings | null>(null);
  const [toasts, setToasts] = useState<Toast[]>([]);
  const chosen = useRef<string | null>(null);
  const token = useRef(0); // a newer load makes an older, slower one discard its result
  const loaded = useRef(false);
  const seen = useRef(""); // last status/findings key a poll already reacted to
  const [watchUntil, setWatchUntil] = useState(0);

  const notify = useCallback((text: string) => {
    const id = Date.now() + Math.random();
    setToasts((t) => [...t, { id, text }]);
    setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 4000);
  }, []);

  const load = useCallback(async () => {
    const mine = ++token.current;
    try {
      const [list, cfg] = await Promise.all([api.runs(), api.settings()]);
      const id = chosen.current ?? list[0]?.run_id ?? null;
      // Everything for the run is fetched first and applied together, so the run id and its data
      // never disagree (a decision could otherwise be posted to the wrong run).
      const data = id
        ? await Promise.all([
            api.run(id), api.findings(id), api.transactions(id), api.tax(id), api.documents(id),
            api.reviewItems(id), api.decisions(id), api.reports(id),
          ])
        : null;
      if (mine !== token.current) return;
      chosen.current = id; seen.current = "";
      setRuns(list); setSettings(cfg); setRunId(id);
      if (data) {
        const [s, f, t, x, d, ri, dec, rep] = data;
        setSummary(s); setExceptions(f.map(toException)); setTransactions(t.map(toTransaction)); setTax(x);
        setDocs(d); setReviewItems(ri); setDecisions(dec); setReports(rep);
      } else {
        setSummary(null); setExceptions([]); setTransactions([]); setTax([]); setDocs(null);
        setReviewItems([]); setDecisions([]); setReports([]);
      }
      loaded.current = true;
      setPhase("ready"); setError("");
    } catch (e) {
      if (mine !== token.current) return;
      // After the first successful load a failed refresh keeps the screen (and any open form).
      if (loaded.current) notify(message(e));
      else { setPhase("error"); setError(message(e)); }
    }
  }, [notify]);

  useEffect(() => { void load(); }, [load]);
  // A run that is executing in the background is polled until it stops.
  // CREATED is the state right after the 202; after a resume the status flips later, so a short
  // watch window keeps polling too. Each tick reads only the run; a full reload happens on change.
  const status = summary?.status;
  const active = status === "RUNNING" || status === "CREATED" || Date.now() < watchUntil;
  useEffect(() => {
    if (!active || !runId) return;
    const t = setInterval(() => {
      void api.run(runId).then((s) => {
        const key = `${s.status}:${s.counts.findings}`;
        // react once per change: a failing reload must not retrigger (and toast) every 2 s
        if (key !== `${status}:${summary?.counts.findings}` && key !== seen.current) { seen.current = key; void load(); }
      }).catch(() => undefined);
    }, 2000);
    const stop = watchUntil > Date.now() ? setTimeout(() => setWatchUntil(0), watchUntil - Date.now()) : undefined;
    return () => { clearInterval(t); if (stop) clearTimeout(stop); };
  }, [active, runId, status, summary?.counts.findings, watchUntil, load]);

  const select = useCallback((id: string) => { chosen.current = id; void load(); }, [load]);

  const startRun: LiveData["startRun"] = useCallback(async (statement, invoices, start, end, force) => {
    const created = await api.startRun(statement, invoices, start, end, force);
    chosen.current = created.run_id;
    notify(created.reused ? "An identical finished run already exists; showing it." : "Audit run started.");
    setWatchUntil(Date.now() + 60_000);
    await load();
  }, [load, notify]);

  const decide: LiveData["decide"] = useCallback(async (item, decision, reviewer, comment, payload) => {
    if (!runId) throw new Error("No run is selected.");
    await api.decide(runId, item, decision, reviewer, comment, payload);
    await load();
  }, [runId, load]);

  const resume = useCallback(async () => {
    if (!runId) return;
    await api.resume(runId);
    notify("Resume requested.");
    setWatchUntil(Date.now() + 60_000);
    await load();
  }, [runId, load, notify]);

  const makeReports = useCallback(async () => {
    if (!runId) return;
    await api.makeReports(runId);
    await load();
  }, [runId, load]);

  const value = useMemo(
    () => ({ phase, error, runs, runId, setRunId: select, summary, exceptions, transactions, tax, docs, reviewItems, decisions, reports, settings, toasts, notify, refresh: load, startRun, decide, resume, makeReports }),
    [phase, error, runs, runId, select, summary, exceptions, transactions, tax, docs, reviewItems, decisions, reports, settings, toasts, notify, load, startRun, decide, resume, makeReports],
  );
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}
