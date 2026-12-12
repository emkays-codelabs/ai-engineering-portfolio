import { CheckCircle2, Search, XCircle } from "lucide-react";
import { useState } from "react";
import { ApiFailure } from "../../api/client";
import type { ApiReviewItem, DecisionKind } from "../../api/types";
import { useAuth } from "../../app/Auth";
import { useData } from "../../app/LiveData";
import { SeverityBadge } from "../../components/ui/Badge";
import { Amount, Mono } from "../../components/ui/Amount";
import { Button } from "../../components/ui/Button";
import { Card, CardHeader, PageTitle } from "../../components/ui/Card";
import { EmptyState } from "../../components/ui/EmptyState";
import { Modal } from "../../components/ui/Modal";
import { label } from "../../lib/format";
import type { Severity } from "../../types";

const actions: { kind: DecisionKind; text: string; verb: string }[] = [
  { kind: "APPROVE", text: "Approve", verb: "approve" },
  { kind: "REJECT", text: "Reject", verb: "reject" },
  { kind: "REQUEST_MORE_EVIDENCE", text: "Request more evidence", verb: "request more evidence for" },
];

// The extraction gate has its own decisions: a corrected set of records, or stop the run.
const extractionActions: typeof actions = [
  { kind: "CORRECT", text: "Submit correction", verb: "submit a correction for" },
  { kind: "ABORT", text: "Abort run", verb: "abort the run at" },
];
const EXTRACTION = "EXTRACTION_FAILURE";

export function HumanReview() {
  const { reviewItems, exceptions, decisions, decide, notify, docs } = useData();
  const { user } = useAuth();
  const [selItem, setSelItem] = useState<string | null>(null);
  // The item is captured when the dialog opens, so a background refresh cannot change the target.
  const [action, setAction] = useState<{ a: (typeof actions)[number]; item: string } | null>(null);
  const [reviewer, setReviewer] = useState(user ?? "");
  const [comment, setComment] = useState("");
  const [corrected, setCorrected] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const sel: ApiReviewItem | null = reviewItems.find((i) => i.item === selItem) ?? reviewItems[0] ?? null;
  const finding = sel?.item.startsWith("EXCEPTION:") ? exceptions.find((e) => `EXCEPTION:${e.id}` === sel.item) : undefined;

  const submit = async () => {
    if (!action || !reviewer.trim() || busy) return;
    let payload: Record<string, unknown> | undefined;
    if (action.a.kind === "CORRECT") {
      // The server validates every record against the extraction schema; this only checks the JSON.
      try {
        const parsed: unknown = JSON.parse(corrected);
        if (typeof parsed !== "object" || parsed === null || Array.isArray(parsed)) throw new Error("not an object");
        payload = parsed as Record<string, unknown>;
      } catch {
        setError('Paste the corrected records as a JSON object with a "statement" and/or an "invoices" key.');
        return;
      }
    }
    setBusy(true);
    try {
      await decide(action.item, action.a.kind, reviewer.trim(), comment.trim(), payload);
      notify(`Decision recorded for ${action.item} by ${reviewer.trim()}.`);
      setAction(null); setComment(""); setCorrected(""); setSelItem(null); setError("");
    } catch (e) {
      setError(e instanceof ApiFailure ? e.message : "The decision could not be recorded.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <PageTitle title="Human Review" subtitle="Decide on material findings. Each decision is stored with your name, time and comment, and cannot be edited." guide={{ what: "The queue of items that need a person: findings, uncertain matches and, if reading failed, an extraction failure.", todo: "Pick an item, read the evidence, then Approve, Reject or Request more evidence. For an extraction failure, submit corrected records or abort the run.", next: "When every item has a decision, go to Audit Runs and press Continue run." }} />
      <div className="mb-4 rounded-lg border border-amber-300 bg-amber-50 px-4 py-2.5 text-sm text-warn" role="note">
        A decision changes workflow state only. It never changes a source record or the ledger, and no money is moved.
      </div>
      <div className="grid gap-4 xl:grid-cols-[320px_1fr]">
        <Card>
          <CardHeader title="Review queue" subtitle={`${reviewItems.length} waiting`} />
          {reviewItems.length === 0 ? <EmptyState title="Queue is empty" text="No item is waiting for a decision." /> : (
            <ul>
              {reviewItems.map((i) => (
                <li key={i.item}>
                  <button onClick={() => setSelItem(i.item)} className={`flex w-full flex-col items-start gap-1 border-b border-line px-5 py-3 text-left hover:bg-surface-2/60 ${sel?.item === i.item ? "bg-teal/5" : ""}`}>
                    <span className="flex w-full items-center justify-between"><Mono>{i.item}</Mono>{i.severity && <SeverityBadge severity={i.severity as Severity} />}</span>
                    <span className="text-sm text-navy">{label(i.type)}</span>
                    {i.amount && <span className="text-xs text-ink-2"><Amount value={i.amount} /></span>}
                  </button>
                </li>
              ))}
            </ul>
          )}
        </Card>
        <div className="space-y-4">
          {sel ? (
            <>
              <Card>
                <CardHeader title={finding ? `${label(finding.type)} — ${finding.subject}` : label(sel.type)} subtitle={sel.item} />
                {finding ? (
                  <div className="grid gap-4 p-4 text-sm lg:grid-cols-2">
                    <div>
                      <p className="text-xs font-medium text-ink-2">Deterministic system finding</p>
                      <p className="mt-1">{finding.deterministicFinding || `${label(finding.type)}: ${finding.subject}. See the evidence below.`}</p>
                      <p className="mt-3 text-xs font-medium text-ink-2">Financial impact</p>
                      <p className="mt-1 text-xl font-semibold text-navy"><Amount value={finding.amount} /></p>
                      <p className="mt-3 text-xs font-medium text-ink-2">Recommended investigation</p>
                      <p className="mt-1">{finding.recommendedAction}</p>
                    </div>
                    {finding.agentExplanation && (
                      <div className="rounded-lg border border-dashed border-slate-300 bg-surface-2/50 p-4">
                        <p className="text-xs font-medium text-ink-2">Agent explanation (generated text, validated, unverified as a conclusion)</p>
                        <p className="mt-1 text-ink">{finding.agentExplanation}</p>
                        <p className="mt-2 text-xs text-ink-2">An explanation never confirms a match or resolves a finding.</p>
                      </div>
                    )}
                  </div>
                ) : sel.item === EXTRACTION ? (
                  <div className="p-4 text-sm">
                    <p>The extracted records failed validation and the automatic repair did not fix them. Correct the records or abort the run. A correction is stored only if every record passes the same checks as extracted ones.</p>
                    <ul className="mt-3 space-y-2">
                      {(docs?.validation_issues ?? []).map((i, n) => (
                        <li key={`${i.code}-${i.record_ref ?? n}-${i.source_page ?? n}`} className="rounded-lg border border-line p-3">
                          <Mono>{i.code}</Mono> <span className="text-ink-2">{i.severity}{i.source_page ? ` · page ${i.source_page}` : ""}{i.record_ref ? ` · ${i.record_ref}` : ""}</span>
                          <p className="mt-1">{i.message}</p>
                        </li>
                      ))}
                    </ul>
                  </div>
                ) : <p className="p-4 text-sm text-ink-2">This item has no finding narrative. Its status is {label(sel.status)}.</p>}
              </Card>
              {finding && (
                <Card>
                  <CardHeader title="Evidence" subtitle={`Sources: ${finding.sources.join(", ")}`} />
                  <ul className="grid gap-3 p-4 md:grid-cols-2">
                    {finding.evidence.map((e) => (
                      <li key={`${e.label}-${e.excerpt}-${e.location}`} className="rounded-lg border border-line p-3">
                        <p className="text-xs text-ink-2">{label(e.label)} · <span className="font-mono">{e.file}</span> {e.location && `· ${e.location}`}</p>
                        <p className="mt-1 font-mono text-[13px] text-navy">{e.excerpt}</p>
                      </li>
                    ))}
                  </ul>
                </Card>
              )}
              <Card>
                <CardHeader title="Decision" />
                <div className="flex flex-wrap gap-2 p-4">
                  {(sel.item === EXTRACTION ? extractionActions : actions).map((a) => (
                    <Button key={a.kind} variant={a.kind === "REJECT" || a.kind === "ABORT" ? "danger" : a.kind === "APPROVE" || a.kind === "CORRECT" ? "primary" : "secondary"} icon={a.kind === "APPROVE" || a.kind === "CORRECT" ? <CheckCircle2 size={16} /> : a.kind === "REJECT" || a.kind === "ABORT" ? <XCircle size={16} /> : <Search size={16} />} onClick={() => { setError(""); setAction({ a, item: sel.item }); }}>{a.text}</Button>
                  ))}
                </div>
              </Card>
            </>
          ) : <Card><EmptyState title="Nothing selected" text="No item is waiting for review." /></Card>}

          <Card>
            <CardHeader title="Decision history" subtitle="Append-only" />
            {decisions.length === 0 ? <EmptyState title="No decisions yet" /> : (
              <ul className="divide-y divide-line">
                {decisions.map((d) => (
                  <li key={d.decision_id} className="flex flex-wrap items-center gap-3 px-4 py-2 text-sm">
                    <Mono>{d.exception_id ? `EXCEPTION:${d.exception_id}` : d.item_type}</Mono>
                    <span className="text-navy">{label(d.decision)}</span>
                    <span className="text-ink-2">by {d.reviewer}{d.comment ? ` — "${d.comment}"` : ""}</span>
                    <time className="tnum ml-auto text-xs text-ink-2">{d.created_at.slice(0, 16).replace("T", " ")}</time>
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </div>
      </div>

      <Modal open={!!action} dismissOnBackdrop={false} title={`Confirm: ${action?.a.text ?? ""}`} onClose={() => { if (!busy) setAction(null); }}
        footer={<><Button variant="secondary" disabled={busy} onClick={() => setAction(null)}>Cancel</Button><Button disabled={!reviewer.trim() || busy} onClick={() => void submit()}>Confirm {action?.a.verb}</Button></>}>
        <p>You are about to {action?.a.verb} <b>{action?.item}</b>. The decision is recorded permanently with your name. No financial record is changed and no money moves.</p>
        {error && <p role="alert" className="mt-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-bad">{error}</p>}
        <label className="mt-3 block text-xs font-medium text-ink-2">Reviewer name (required)
          <input value={reviewer} onChange={(e) => setReviewer(e.target.value)} className="mt-1 block h-9 w-full rounded-lg border border-slate-400 px-2 text-sm text-ink" />
        </label>
        {action?.a.kind === "CORRECT" && (
          <label className="mt-3 block text-xs font-medium text-ink-2">Corrected records (JSON)
            <textarea value={corrected} onChange={(e) => setCorrected(e.target.value)} rows={6} spellCheck={false} placeholder='{"statement": {"header": {...}, "transactions": [...]}, "invoices": [...]}' className="mt-1 block w-full rounded-lg border border-slate-400 px-2 py-1.5 font-mono text-xs text-ink" />
          </label>
        )}
        <label className="mt-3 block text-xs font-medium text-ink-2">Comment
          <textarea value={comment} onChange={(e) => setComment(e.target.value)} rows={3} className="mt-1 block w-full rounded-lg border border-slate-400 px-2 py-1.5 text-sm text-ink" />
        </label>
      </Modal>
    </>
  );
}
