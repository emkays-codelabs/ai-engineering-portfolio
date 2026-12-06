import { CheckCircle2, Circle, Loader2, Play, XCircle } from "lucide-react";
import { useState } from "react";
import { useDemo } from "../../app/DemoState";
import { RunStatusBadge } from "../../components/DomainBadges";
import { Button } from "../../components/ui/Button";
import { Card, CardHeader, PageTitle } from "../../components/ui/Card";
import { DataTable, type Column } from "../../components/ui/DataTable";
import { Modal } from "../../components/ui/Modal";
import { Mono } from "../../components/ui/Amount";
import { Tabs } from "../../components/ui/Tabs";
import type { AuditRun } from "../../types";

export function AuditRuns() {
  const { runs, startRun, notify } = useDemo();
  const [selected, setSelected] = useState(runs[0].id);
  const [tab, setTab] = useState<"progress" | "details">("progress");
  const [confirm, setConfirm] = useState(false);
  const run = runs.find((r) => r.id === selected) ?? runs[0];

  const cols: Column<AuditRun>[] = [
    { key: "id", header: "Run", render: (r) => <Mono>{r.id}</Mono>, sortValue: (r) => r.id },
    { key: "period", header: "Period", render: (r) => r.period },
    { key: "status", header: "Status", render: (r) => <RunStatusBadge status={r.status} />, sortValue: (r) => r.status },
    { key: "exc", header: "Exceptions", render: (r) => <span className="tnum">{r.exceptions}</span>, sortValue: (r) => r.exceptions, align: "right" },
    { key: "start", header: "Started", render: (r) => <span className="tnum">{r.startedAt}</span>, sortValue: (r) => r.startedAt },
  ];

  return (
    <>
      <PageTitle title="Audit Runs" subtitle="Workflow executions. Starting a run here is simulated." action={<Button icon={<Play size={16} />} onClick={() => setConfirm(true)}>Start audit</Button>} />
      <Card>
        <CardHeader title="Execution history" />
        <DataTable columns={cols} rows={runs} rowKey={(r) => r.id} onRowClick={(r) => setSelected(r.id)} selectedKey={run.id} />
      </Card>

      <Card className="mt-6">
        <CardHeader title={`${run.id}`} subtitle={run.period} action={<RunStatusBadge status={run.status} />} />
        <div className="px-5"><Tabs tabs={[{ id: "progress", label: "Workflow progress" }, { id: "details", label: "Execution details" }]} value={tab} onChange={setTab} /></div>
        {tab === "progress" ? (
          <ol className="grid gap-x-8 p-5 sm:grid-cols-2">
            {run.steps.map((s) => (
              <li key={s.node} className="flex items-start gap-3 py-2">
                {s.status === "DONE" ? <CheckCircle2 size={18} className="mt-0.5 text-ok" aria-label="done" /> : s.status === "ACTIVE" ? <Loader2 size={18} className="mt-0.5 animate-spin text-info" aria-label="active" /> : s.status === "FAILED" ? <XCircle size={18} className="mt-0.5 text-bad" aria-label="failed" /> : <Circle size={18} className="mt-0.5 text-slate-400" aria-label="pending" />}
                <div>
                  <p className="font-mono text-[13px] text-navy">{s.node}</p>
                  <p className="text-xs text-ink-2">{s.agent} · {s.detail}</p>
                </div>
              </li>
            ))}
          </ol>
        ) : (
          <dl className="grid gap-4 p-5 text-sm sm:grid-cols-2">
            {[["Bank statement", run.statement], ["Vendor invoices", run.invoices], ["Started", run.startedAt], ["Reconciliation retries used", String(run.retries)], ["Exceptions raised", String(run.exceptions)], ["Data", run.sample ? "Sample / simulated (demo)" : "Supplied synthetic dataset"]].map(([k, v]) => (
              <div key={k}><dt className="text-xs text-ink-2">{k}</dt><dd className="text-navy">{v}</dd></div>
            ))}
          </dl>
        )}
      </Card>

      <Modal open={confirm} title="Start a simulated audit run" onClose={() => setConfirm(false)}
        footer={<><Button variant="secondary" onClick={() => setConfirm(false)}>Cancel</Button><Button onClick={() => { startRun(); setConfirm(false); notify("Simulated run started. No backend and no financial record is involved."); }}>Start simulated run</Button></>}>
        <p>This prototype has no backend. A simulated run will move through the workflow steps for a few seconds and then show as completed. No file is processed.</p>
      </Modal>
    </>
  );
}
