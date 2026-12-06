import { CheckCircle2, Search, XCircle } from "lucide-react";
import { useState } from "react";
import { useDemo } from "../../app/DemoState";
import { useAuth } from "../../app/Auth";
import { ReviewBadge } from "../../components/DomainBadges";
import { SeverityBadge } from "../../components/ui/Badge";
import { Amount, Mono } from "../../components/ui/Amount";
import { Button } from "../../components/ui/Button";
import { Card, CardHeader, PageTitle } from "../../components/ui/Card";
import { EmptyState } from "../../components/ui/EmptyState";
import { Modal } from "../../components/ui/Modal";
import { label } from "../../lib/format";
import type { ReviewStatus } from "../../types";

const actions: { status: Exclude<ReviewStatus, "PENDING">; text: string; verb: string }[] = [
  { status: "APPROVED", text: "Approve", verb: "approve" },
  { status: "REJECTED", text: "Reject", verb: "reject" },
  { status: "INVESTIGATION_REQUESTED", text: "Request investigation", verb: "request investigation for" },
];

export function HumanReview() {
  const { exceptions, decisions, decide, notify } = useDemo();
  const pending = exceptions.filter((e) => e.review === "PENDING");
  const [selId, setSelId] = useState<string | null>(null);
  const sel = exceptions.find((e) => e.id === selId) ?? pending[0] ?? null;
  const [pendingAction, setPendingAction] = useState<(typeof actions)[number] | null>(null);
  const { user } = useAuth();
  const [reviewer, setReviewer] = useState(user ?? "");
  const [comment, setComment] = useState("");

  const submit = () => {
    if (!sel || !pendingAction || !reviewer.trim()) return;
    decide(sel.id, pendingAction.status, reviewer.trim(), comment.trim());
    notify(`SIMULATED: ${sel.id} marked "${label(pendingAction.status)}" in this browser only. No financial record was changed.`);
    setPendingAction(null); setComment(""); setSelId(null);
  };

  return (
    <>
      <PageTitle title="Human Review" subtitle="Decide on material exceptions. In this prototype every decision is simulated and stored only in this browser tab." />
      <div className="mb-4 rounded-lg border border-amber-300 bg-amber-50 px-4 py-2.5 text-sm text-warn" role="note">
        Simulated approvals: nothing here changes a ledger, invoice, payment or any source record. The real system records the reviewer, decision, time and comment in an append-only history.
      </div>
      <div className="grid gap-6 xl:grid-cols-[320px_1fr]">
        <Card>
          <CardHeader title="Pending review queue" subtitle={`${pending.length} waiting`} />
          {pending.length === 0 ? <EmptyState title="Queue is empty" text="All demo exceptions have a simulated decision." /> : (
            <ul>
              {pending.map((e) => (
                <li key={e.id}>
                  <button onClick={() => setSelId(e.id)} className={`flex w-full flex-col items-start gap-1 border-b border-line px-5 py-3 text-left hover:bg-surface-2/60 ${sel?.id === e.id ? "bg-teal/5" : ""}`}>
                    <span className="flex w-full items-center justify-between"><Mono>{e.id}</Mono><SeverityBadge severity={e.severity} /></span>
                    <span className="text-sm text-navy">{label(e.type)}</span>
                    <span className="text-xs text-ink-2">{e.subject}</span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </Card>

        <div className="space-y-6">
          {sel ? (
            <>
              <Card>
                <CardHeader title={`${label(sel.type)} — ${sel.subject}`} subtitle={sel.id} action={<ReviewBadge status={sel.review} />} />
                <div className="grid gap-5 p-5 text-sm lg:grid-cols-2">
                  <div>
                    <p className="text-xs font-medium text-ink-2">Deterministic system finding</p>
                    <p className="mt-1">{sel.deterministicFinding}</p>
                    <p className="mt-3 text-xs font-medium text-ink-2">Financial impact</p>
                    <p className="mt-1 text-xl font-semibold text-navy"><Amount value={sel.amount} /></p>
                    {sel.amountNote && <p className="text-xs text-ink-2">{sel.amountNote}</p>}
                    <p className="mt-3 text-xs font-medium text-ink-2">Recommended investigation</p>
                    <p className="mt-1">{sel.recommendedAction}</p>
                  </div>
                  <div className="rounded-lg border border-dashed border-slate-300 bg-surface-2/50 p-4">
                    <p className="text-xs font-medium text-ink-2">Agent explanation (generated text, unverified)</p>
                    <p className="mt-1 text-ink">{sel.agentExplanation}</p>
                    <p className="mt-2 text-xs text-ink-2">An explanation never confirms a match or resolves an exception.</p>
                  </div>
                </div>
              </Card>
              <Card>
                <CardHeader title="Evidence" subtitle={`Sources: ${sel.sources.join(", ")}`} />
                <ul className="grid gap-3 p-5 md:grid-cols-2">
                  {sel.evidence.map((e) => (
                    <li key={e.label} className="rounded-lg border border-line p-3">
                      <p className="text-xs text-ink-2">{e.label} · <span className="font-mono">{e.file}</span></p>
                      <p className="mt-1 font-mono text-[13px] text-navy">{e.excerpt}</p>
                    </li>
                  ))}
                </ul>
              </Card>
              <Card>
                <CardHeader title="Decision (simulated)" />
                <div className="flex flex-wrap gap-3 p-5">
                  {actions.map((a) => (
                    <Button key={a.status} variant={a.status === "REJECTED" ? "danger" : a.status === "APPROVED" ? "primary" : "secondary"} icon={a.status === "APPROVED" ? <CheckCircle2 size={16} /> : a.status === "REJECTED" ? <XCircle size={16} /> : <Search size={16} />} onClick={() => setPendingAction(a)}>
                      {a.text}
                    </Button>
                  ))}
                </div>
              </Card>
            </>
          ) : <Card><EmptyState title="Nothing selected" text="No pending exception." /></Card>}

          <Card>
            <CardHeader title="Decision history (this session)" />
            {decisions.length === 0 ? <EmptyState title="No decisions yet" /> : (
              <ul className="divide-y divide-line">
                {decisions.map((d, i) => (
                  <li key={i} className="flex flex-wrap items-center gap-3 px-5 py-3 text-sm">
                    <Mono>{d.exceptionId}</Mono><ReviewBadge status={d.status} />
                    <span className="text-ink-2">by {d.reviewer}{d.comment ? ` — "${d.comment}"` : ""}</span>
                    <time className="tnum ml-auto text-xs text-ink-2">{d.at}</time>
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </div>
      </div>

      <Modal open={!!pendingAction} title={`Confirm: ${pendingAction?.text ?? ""} (simulated)`} onClose={() => setPendingAction(null)}
        footer={<><Button variant="secondary" onClick={() => setPendingAction(null)}>Cancel</Button><Button disabled={!reviewer.trim()} onClick={submit}>Confirm simulated {pendingAction?.verb}</Button></>}>
        <p>You are about to {pendingAction?.verb} <b>{sel?.id}</b>. This updates only this browser tab. No financial record is changed and no money moves.</p>
        <label className="mt-3 block text-xs font-medium text-ink-2">Reviewer name (required)
          <input value={reviewer} onChange={(e) => setReviewer(e.target.value)} className="mt-1 block h-9 w-full rounded-lg border border-slate-400 px-2 text-sm text-ink" />
        </label>
        <label className="mt-3 block text-xs font-medium text-ink-2">Comment
          <textarea value={comment} onChange={(e) => setComment(e.target.value)} rows={3} className="mt-1 block w-full rounded-lg border border-slate-400 px-2 py-1.5 text-sm text-ink" />
        </label>
      </Modal>
    </>
  );
}
