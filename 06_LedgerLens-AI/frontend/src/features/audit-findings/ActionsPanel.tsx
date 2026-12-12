import { useCallback, useEffect, useState } from "react";
import { api } from "../../api/client";
import type { ActionStatus, ApiAction } from "../../api/types";
import { Button } from "../../components/ui/Button";

const STATUSES: ActionStatus[] = ["NOT_STARTED", "IN_PROGRESS", "WAITING_FOR_EVIDENCE", "AWAITING_APPROVAL", "BLOCKED", "COMPLETED", "CANCELLED", "NOT_APPLICABLE"];
const words = (s: string) => s.charAt(0) + s.slice(1).toLowerCase().replace(/_/g, " ");

/** Follow-up work on one finding. An action's status never changes the finding's own status. */
export function ActionsPanel({ runId, findingId }: { runId: string; findingId: number }) {
  const [actions, setActions] = useState<ApiAction[]>([]);
  const [text, setText] = useState("");
  const [owner, setOwner] = useState("");
  const [role, setRole] = useState("");
  const [evidence, setEvidence] = useState("");
  const [who, setWho] = useState("");
  const [error, setError] = useState("");
  const load = useCallback(() => {
    api.actions(runId).then((all) => setActions(all.filter((a) => a.exception_id === findingId))).catch(() => setActions([]));
  }, [runId, findingId]);
  useEffect(load, [load]);
  const add = async () => {
    setError("");
    if (!text.trim() || !who.trim()) { setError("Describe the action and enter your name."); return; }
    try {
      await api.createAction(findingId, { description: text, recorded_by: who, owner: owner || undefined, owner_role: role || undefined, required_evidence: evidence || undefined });
      setText(""); setOwner(""); setRole(""); setEvidence(""); load();
    } catch (e) { setError(e instanceof Error ? e.message : "Could not save the action."); }
  };
  const move = async (a: ApiAction, status: string) => {
    if (!who.trim()) { setError("Enter your name before changing an action."); return; }
    setError("");
    try { await api.updateAction(a.action_id, { recorded_by: who, status }); load(); } catch (e) { setError(e instanceof Error ? e.message : "Could not update the action."); }
  };
  return (
    <section aria-label="Follow-up actions" className="mt-4 border-t border-line pt-3">
      <h3 className="text-sm font-semibold text-navy">Follow-up actions</h3>
      <p className="text-xs text-ink-2">Who will do what about this finding. Finishing an action does not resolve the finding; that needs a review decision.</p>
      {actions.length === 0 ? <p className="mt-2 text-sm text-ink-2">No action recorded. Owner: Not assigned.</p> : (
        <ul className="mt-2 space-y-2">
          {actions.map((a) => (
            <li key={a.action_id} className="rounded-lg border border-line p-2 text-sm">
              <p className="font-medium text-navy">{a.description}</p>
              <p className="text-xs text-ink-2">Owner: {a.owner ?? "Not assigned"} · Role: {a.owner_role ?? "Not recorded"} · Evidence: {a.required_evidence ?? "Not recorded"} · Due: {a.due_date ?? "Not recorded"}</p>
              <label className="mt-1 block text-xs text-ink-2">Status
                <select className="ml-2 h-8 rounded border border-slate-400 bg-white px-1 text-sm text-ink" value={a.status} onChange={(e) => void move(a, e.target.value)}>
                  {STATUSES.map((s) => <option key={s} value={s}>{words(s)}</option>)}
                </select>
              </label>
            </li>
          ))}
        </ul>
      )}
      <div className="mt-3 grid gap-2 sm:grid-cols-2">
        <label className="text-xs font-medium text-ink-2 sm:col-span-2">New action
          <input className="mt-1 block h-9 w-full rounded-lg border border-slate-400 px-2 text-sm text-ink" value={text} onChange={(e) => setText(e.target.value)} />
        </label>
        <label className="text-xs font-medium text-ink-2">Owner (optional)
          <input className="mt-1 block h-9 w-full rounded-lg border border-slate-400 px-2 text-sm text-ink" value={owner} onChange={(e) => setOwner(e.target.value)} />
        </label>
        <label className="text-xs font-medium text-ink-2">Role (optional)
          <input className="mt-1 block h-9 w-full rounded-lg border border-slate-400 px-2 text-sm text-ink" value={role} onChange={(e) => setRole(e.target.value)} />
        </label>
        <label className="text-xs font-medium text-ink-2 sm:col-span-2">Evidence needed (optional)
          <input className="mt-1 block h-9 w-full rounded-lg border border-slate-400 px-2 text-sm text-ink" value={evidence} onChange={(e) => setEvidence(e.target.value)} />
        </label>
        <label className="text-xs font-medium text-ink-2">Your name
          <input className="mt-1 block h-9 w-full rounded-lg border border-slate-400 px-2 text-sm text-ink" value={who} onChange={(e) => setWho(e.target.value)} />
        </label>
        <div className="flex items-end"><Button variant="secondary" onClick={() => void add()}>Add action</Button></div>
      </div>
      {error && <p role="alert" className="mt-2 text-sm text-red-700">{error}</p>}
    </section>
  );
}
