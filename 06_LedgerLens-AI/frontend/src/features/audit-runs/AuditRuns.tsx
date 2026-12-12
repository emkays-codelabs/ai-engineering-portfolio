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
import { StartRunDialog } from "./StartRunDialog";
import { label } from "../../lib/format";

const tone = (s: string) =>
  s === "COMPLETED" || s === "COMPLETED_WITH_OPEN_ITEMS" ? "success" : s === "FAILED" ? "danger" : s === "RUNNING" || s === "CREATED" ? "info" : "warning";

export function AuditRuns() {
  const { runs, runId, setRunId, summary, resume, notify } = useData();
  const [open, setOpen] = useState(false);

  const cols: Column<ApiRun>[] = [
    { key: "id", header: "Run", render: (r) => <Mono>{r.run_id.slice(0, 8)}</Mono>, sortValue: (r) => r.run_id },
    { key: "p", header: "Period", render: (r) => `${r.period_start} to ${r.period_end}` },
    { key: "s", header: "Status", render: (r) => <StatusBadge tone={tone(r.status)}>{label(r.status)}</StatusBadge>, sortValue: (r) => r.status },
    { key: "c", header: "Created", render: (r) => <span className="tnum">{r.created_at.slice(0, 16).replace("T", " ")}</span>, sortValue: (r) => r.created_at },
  ];

  const doResume = async () => { try { await resume(); } catch (e) { notify(e instanceof ApiFailure ? e.message : "Resume failed"); } };

  return (
    <>
      <PageTitle title="Audit Runs" subtitle="Workflow executions. A run reads two PDFs, reconciles them and waits for a human where needed." guide={{ what: "Lists every audit run and lets you start a new one by uploading the two PDFs. A run extracts, validates, reconciles and then pauses for your review.", todo: "Press Start audit, choose the bank statement PDF and the vendor invoices PDF, check the period and start. Click a run in the table to select it for every other page.", next: "When the status shows Waiting for review, go to Human Review. After all decisions, come back and press Continue run." }} action={<Button icon={<Play size={16} />} onClick={() => setOpen(true)}>Start audit</Button>} />
      <Card>
        <CardHeader title="Execution history" />
        {runs.length === 0 ? <EmptyState title="No runs yet" text="Start an audit with a bank statement and vendor invoices." /> : <DataTable columns={cols} rows={runs} rowKey={(r) => r.run_id} onRowClick={(r) => setRunId(r.run_id)} selectedKey={runId ?? undefined} />}
      </Card>
      {summary && (
        <Card className="mt-4">
          <CardHeader title={`Run ${summary.run_id.slice(0, 8)}`} subtitle={`${summary.period_start} to ${summary.period_end}`} action={<StatusBadge tone={tone(summary.status)}>{label(summary.status)}</StatusBadge>} />
          <dl className="grid gap-4 p-5 text-sm sm:grid-cols-3">
            {[["Transactions", summary.counts.transactions], ["Matched", summary.counts.matched], ["Unmatched", summary.counts.unmatched], ["Findings", summary.counts.findings], ["Open findings", summary.counts.open_findings]].map(([k, v]) => (
              <div key={String(k)}><dt className="text-xs text-ink-2">{k}</dt><dd className="tnum text-navy">{v}</dd></div>
            ))}
          </dl>
          {summary.status === "WAITING_FOR_REVIEW" && (
            <div className="border-t border-line p-5 text-sm">
              <p className="text-ink-2">Record every required decision under Human Review, then continue the run. If the extraction failed validation, the correction or abort decision is also made under Human Review.</p>
              <Button className="mt-3" onClick={() => void doResume()}>Continue run</Button>
            </div>
          )}
        </Card>
      )}
      <StartRunDialog open={open} onClose={() => setOpen(false)} />
    </>
  );
}
