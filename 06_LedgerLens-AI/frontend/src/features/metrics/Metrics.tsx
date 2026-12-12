import { RefreshCw } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { api } from "../../api/client";
import type { ApiAlert, ApiMetric, ApiMetrics } from "../../api/types";
import { useData } from "../../app/LiveData";
import { StatusBadge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card, CardHeader, PageTitle } from "../../components/ui/Card";
import { EmptyState } from "../../components/ui/EmptyState";

// Order and plain-language description of each group. Names, formulas and sources come from the API.
const GROUPS: { key: string; title: string; about: string }[] = [
  { key: "workflow", title: "Workflow", about: "Did runs finish, and how long did each step take?" },
  { key: "reconciliation", title: "Reconciliation", about: "How payments were matched to invoices, and how often a second pass was needed." },
  { key: "documents", title: "Documents and validation", about: "What was read from the PDFs and what failed a check." },
  { key: "findings", title: "Findings and review", about: "What was flagged, how much has a reviewer looked at, and whether every finding keeps its evidence." },
  { key: "actions", title: "Follow-up actions", about: "Work people recorded against findings." },
  { key: "exposure", title: "Exposure (money at stake)", about: "Counted once from invoice positions, never by adding up finding amounts. Shown for one run." },
  { key: "llm", title: "AI model use", about: "Calls to the EURI model since the server started. The model only words text; it never decides." },
  { key: "quality", title: "Quality and accuracy", about: "Measures that need labelled answers or data the system does not capture yet." },
];

const UNIT_LABEL: Record<string, string> = { count: "", seconds: "seconds", hours: "hours", inr: "INR", text: "", ratio: "" };

// "0.7500" -> "75.00%". String arithmetic only: the UI never turns server numbers into JS numbers.
function percent(v: string): string {
  const [whole, frac = ""] = v.split(".");
  const f = (frac + "00").slice(0, 2);
  const rest = frac.slice(2);
  const head = `${whole === "0" ? "" : whole}${f}`.replace(/^0+(?=\d)/, "") || "0";
  return `${head}${rest ? "." + rest : ""}%`;
}

export function shown(m: ApiMetric): string {
  if (m.value === null) return "—";
  if (m.unit === "ratio") return percent(m.value);
  if (m.unit === "inr") return `₹ ${m.value}`;
  return m.value;
}

const STATUS_TEXT = { AVAILABLE: "Measured", NOT_AVAILABLE: "Not available", PROPOSED: "Planned" } as const;

function MetricCard({ m }: { m: ApiMetric }) {
  const tone = m.status === "AVAILABLE" ? "success" : m.status === "PROPOSED" ? "info" : "neutral";
  return (
    <Card className="p-4" >
      <div className="flex items-start justify-between gap-2">
        <h3 className="text-sm font-semibold text-navy">{m.name}</h3>
        <StatusBadge tone={tone}>{STATUS_TEXT[m.status]}</StatusBadge>
      </div>
      {m.kind === "EVAL" && <p className="mt-1 text-[11px] font-medium text-warn">Scored on an invented test set, not on your data</p>}
      <p className="tnum mt-2 font-display text-2xl font-semibold text-navy" aria-label={`${m.name} value`}>
        {shown(m)} <span className="text-xs font-normal text-ink-2">{UNIT_LABEL[m.unit]}</span>
      </p>
      {m.numerator !== null && m.denominator !== null && <p className="text-xs text-ink-2">{m.numerator} of {m.denominator}</p>}
      {m.breakdown.length > 0 && (
        <ul className="mt-2 flex flex-wrap gap-1.5">
          {m.breakdown.slice(0, 8).map(([k, v]) => <li key={k} className="rounded-full border border-line bg-surface-2 px-2 py-0.5 text-[11px] text-ink-2">{k.replace(/_/g, " ").toLowerCase()}: <b className="text-navy">{v}</b></li>)}
        </ul>
      )}
      {m.note && <p className="mt-2 text-xs text-ink-2">{m.note}</p>}
      <details className="mt-2 text-xs text-ink-2">
        <summary className="cursor-pointer font-medium text-info">What this means</summary>
        <dl className="mt-1 space-y-1">
          <div><dt className="inline font-medium text-navy">How it is worked out: </dt><dd className="inline">{m.formula}</dd></div>
          <div><dt className="inline font-medium text-navy">Where it comes from: </dt><dd className="inline">{m.source}</dd></div>
          <div><dt className="inline font-medium text-navy">Id: </dt><dd className="inline font-mono">{m.id}</dd></div>
        </dl>
      </details>
    </Card>
  );
}

function AlertRow({ a, name }: { a: ApiAlert; name: string }) {
  const tone = a.state === "FIRING" ? "danger" : a.state === "OK" ? "success" : "neutral";
  const label = a.state === "FIRING" ? "Needs attention" : a.state === "OK" ? "OK" : "No data";
  return (
    <li className="flex items-start justify-between gap-3 px-4 py-2">
      <div><p className="text-sm font-medium text-navy">{a.message}</p><p className="text-xs text-ink-2">Watches “{name}”, fires when {a.threshold}. Severity {a.severity.toLowerCase()}.</p></div>
      <StatusBadge tone={tone}>{label}</StatusBadge>
    </li>
  );
}

export function Metrics() {
  const { runId } = useData();
  const [scope, setScope] = useState<"run" | "all">("run");
  const [data, setData] = useState<ApiMetrics | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const load = useCallback(async () => {
    setBusy(true);
    try { setData(await api.metrics(scope === "run" && runId ? runId : undefined)); setError(null); }
    catch (e) { setError(e instanceof Error ? e.message : "Metrics could not be loaded."); }
    finally { setBusy(false); }
  }, [scope, runId]);
  useEffect(() => { void load(); }, [load]);
  const names = Object.fromEntries((data?.metrics ?? []).map((m) => [m.id, m.name]));
  return (
    <>
      <PageTitle title="Metrics & Observability" subtitle="How the system is performing, computed from the database each time you open this page."
        guide={{ what: "Measures how reliable the audit workflow is and how much money is at stake, using only data the system stored. A dash means there is no data; it never means zero.", todo: "Pick a scope, then read the alerts first and open “What this means” on any card to see how it is calculated.", next: "Metrics marked Not available need data the system does not capture yet; they are listed so nothing is hidden." }}
        action={<Button variant="secondary" disabled={busy} onClick={() => void load()}><RefreshCw size={14} aria-hidden /> Refresh</Button>} />
      <Card className="mb-4 p-4">
        <h2 className="text-sm font-semibold text-navy">How to read this page</h2>
        <ul className="mt-1 list-disc space-y-1 pl-5 text-xs text-ink-2">
          <li><b className="text-navy">Measured</b>: calculated now from stored records. <b className="text-navy">Not available</b>: no data yet, or the system does not capture it. <b className="text-navy">Planned</b>: defined but not built.</li>
          <li>Percentages are shares of rows (for example runs that finished), not accuracy: no answer key is stored to judge correctness.</li>
          <li>Step durations are approximate: the system records when a step finished, not when it started, and human waiting time is left out.</li>
          <li>Cards marked “Scored on an invented test set” measure a method on made-up, hand-labelled examples. They show how the method behaves, not how accurate it is on your vendors.</li>
          <li>Model counts cover this server session only. Cost is never estimated, and tokens appear only if the gateway reports them.</li>
          <li>Alert limits are starting values, not tuned on real data.</li>
        </ul>
        <div className="mt-3 flex gap-2" role="group" aria-label="Scope">
          <Button variant={scope === "run" ? "primary" : "secondary"} disabled={!runId} onClick={() => setScope("run")}>Selected run</Button>
          <Button variant={scope === "all" ? "primary" : "secondary"} onClick={() => setScope("all")}>All runs</Button>
        </div>
      </Card>
      {error && <Card><EmptyState title="Metrics unavailable" text={error} /></Card>}
      {!error && !data && <Card><EmptyState title="Loading metrics" text="Reading from the API." /></Card>}
      {data && (
        <>
          <p className="mb-2 text-xs text-ink-2">Scope: {data.scope === "all runs" ? "all runs" : `run ${data.scope.slice(0, 8)}…`} · computed {data.generated_at.slice(0, 19).replace("T", " ")}</p>
          <Card className="mb-4">
            <CardHeader title="Alerts" subtitle="Rules over the metrics below. “No data” is never shown as healthy." />
            <ul className="divide-y divide-line">{data.alerts.map((a) => <AlertRow key={a.id} a={a} name={names[a.metric_id] ?? a.metric_id} />)}</ul>
          </Card>
          {GROUPS.map((g) => {
            const items = data.metrics.filter((m) => m.category === g.key);
            if (items.length === 0) return null;
            return (
              <section key={g.key} className="mb-5" aria-labelledby={`g-${g.key}`}>
                <h2 id={`g-${g.key}`} className="font-display text-lg font-semibold text-navy">{g.title}</h2>
                <p className="mb-2 text-xs text-ink-2">{g.about}</p>
                <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">{items.map((m) => <MetricCard key={m.id} m={m} />)}</div>
              </section>
            );
          })}
        </>
      )}
    </>
  );
}
