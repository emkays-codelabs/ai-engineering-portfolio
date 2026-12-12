import { Play } from "lucide-react";
import { useState } from "react";
import { ApiFailure } from "../../api/client";
import type { ApiRun } from "../../api/types";
import { useData } from "../../app/LiveData";
import { Mono } from "../../components/ui/Amount";
import { StatusBadge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card, CardHeader, PageTitle } from "../../components/ui/Card";
import { DataTable, type Column } from "../../components/ui/DataTable";
import { EmptyState } from "../../components/ui/EmptyState";
import { Modal } from "../../components/ui/Modal";
import { label } from "../../lib/format";

const tone = (s: string) =>
  s === "COMPLETED" || s === "COMPLETED_WITH_OPEN_ITEMS" ? "success" : s === "FAILED" ? "danger" : s === "RUNNING" || s === "CREATED" ? "info" : "warning";

export function AuditRuns() {
  const { runs, runId, setRunId, summary, startRun, resume, notify } = useData();
  const [open, setOpen] = useState(false);
  const [statement, setStatement] = useState<File | null>(null);
  const [invoices, setInvoices] = useState<File | null>(null);
  const [start, setStart] = useState("2026-04-01");
  const [end, setEnd] = useState("2026-04-30");
  const [force, setForce] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const cols: Column<ApiRun>[] = [
    { key: "id", header: "Run", render: (r) => <Mono>{r.run_id.slice(0, 8)}</Mono>, sortValue: (r) => r.run_id },
    { key: "p", header: "Period", render: (r) => `${r.period_start} to ${r.period_end}` },
    { key: "s", header: "Status", render: (r) => <StatusBadge tone={tone(r.status)}>{label(r.status)}</StatusBadge>, sortValue: (r) => r.status },
    { key: "c", header: "Created", render: (r) => <span className="tnum">{r.created_at.slice(0, 16).replace("T", " ")}</span>, sortValue: (r) => r.created_at },
  ];

  const submit = async () => {
    if (!statement || !invoices) return setError("Choose both PDF files.");
    setBusy(true); setError("");
    try { await startRun(statement, invoices, start, end, force); setOpen(false); }
    catch (e) { setError(e instanceof ApiFailure ? e.message : "Upload failed"); }
    finally { setBusy(false); }
  };
  const doResume = async () => { try { await resume(); } catch (e) { notify(e instanceof ApiFailure ? e.message : "Resume failed"); } };
  const file = "mt-1 block w-full text-sm";

  return (
    <>
      <PageTitle title="Audit Runs" subtitle="Workflow executions. A run reads two PDFs, reconciles them and waits for a human where needed." action={<Button icon={<Play size={16} />} onClick={() => setOpen(true)}>Start audit</Button>} />
      <Card>
        <CardHeader title="Execution history" />
        {runs.length === 0 ? <EmptyState title="No runs yet" text="Start an audit with a bank statement and vendor invoices." /> : <DataTable columns={cols} rows={runs} rowKey={(r) => r.run_id} onRowClick={(r) => setRunId(r.run_id)} selectedKey={runId ?? undefined} />}
      </Card>
      {summary && (
        <Card className="mt-6">
          <CardHeader title={`Run ${summary.run_id.slice(0, 8)}`} subtitle={`${summary.period_start} to ${summary.period_end}`} action={<StatusBadge tone={tone(summary.status)}>{label(summary.status)}</StatusBadge>} />
          <dl className="grid gap-4 p-5 text-sm sm:grid-cols-3">
            {[["Transactions", summary.counts.transactions], ["Matched", summary.counts.matched], ["Unmatched", summary.counts.unmatched], ["Findings", summary.counts.findings], ["Open findings", summary.counts.open_findings]].map(([k, v]) => (
              <div key={String(k)}><dt className="text-xs text-ink-2">{k}</dt><dd className="tnum text-navy">{v}</dd></div>
            ))}
          </dl>
          {summary.status === "WAITING_FOR_REVIEW" && (
            <div className="border-t border-line p-5 text-sm">
              <p className="text-ink-2">Record every required decision under Human Review, then continue the run. A run waiting on an extraction failure cannot be handled in the screens yet; use the CLI (`ledgerlens review submit`).</p>
              <Button className="mt-3" onClick={() => void doResume()}>Continue run</Button>
            </div>
          )}
        </Card>
      )}
      <Modal open={open} title="Start an audit run" onClose={() => setOpen(false)}
        footer={<><Button variant="secondary" onClick={() => setOpen(false)}>Cancel</Button><Button disabled={busy} onClick={() => void submit()}>{busy ? "Uploading…" : "Start run"}</Button></>}>
        {error && <p role="alert" className="mb-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-bad">{error}</p>}
        <label className="block text-xs font-medium text-ink-2">Bank statement (PDF)<input className={file} type="file" accept="application/pdf" onChange={(e) => setStatement(e.target.files?.[0] ?? null)} /></label>
        <label className="mt-3 block text-xs font-medium text-ink-2">Vendor invoices (PDF)<input className={file} type="file" accept="application/pdf" onChange={(e) => setInvoices(e.target.files?.[0] ?? null)} /></label>
        <div className="mt-3 grid grid-cols-2 gap-3">
          <label className="text-xs font-medium text-ink-2">Period start<input className="mt-1 block h-9 w-full rounded-lg border border-slate-400 px-2 text-sm text-ink" type="date" value={start} onChange={(e) => setStart(e.target.value)} /></label>
          <label className="text-xs font-medium text-ink-2">Period end<input className="mt-1 block h-9 w-full rounded-lg border border-slate-400 px-2 text-sm text-ink" type="date" value={end} onChange={(e) => setEnd(e.target.value)} /></label>
        </div>
        <label className="mt-3 flex items-center gap-2 text-xs text-ink-2"><input type="checkbox" checked={force} onChange={(e) => setForce(e.target.checked)} />Run again even if an identical run is finished</label>
      </Modal>
    </>
  );
}
