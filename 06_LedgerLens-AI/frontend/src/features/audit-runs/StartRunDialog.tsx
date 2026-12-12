import { CheckCircle2, FileUp, Trash2 } from "lucide-react";
import { useId, useState } from "react";
import { ApiFailure } from "../../api/client";
import { useData } from "../../app/LiveData";
import { Button } from "../../components/ui/Button";
import { Modal } from "../../components/ui/Modal";
import { formatBytes } from "../../lib/format";


/** One upload target: a big clickable zone with a visible button; a dropped file also works. */
function FileDrop({ step, label, hint, file, onFile }: {
  step: number; label: string; hint: string; file: File | null; onFile: (f: File | null) => void;
}) {
  const id = useId();
  const [over, setOver] = useState(false);
  return (
    <div className={`rounded-xl border-2 border-dashed p-4 transition-colors ${file ? "border-teal bg-teal/5" : over ? "border-teal bg-teal/10" : "border-slate-300 bg-surface-2/40"}`}
      onDragOver={(e) => { e.preventDefault(); setOver(true); }}
      onDragLeave={() => setOver(false)}
      onDrop={(e) => { e.preventDefault(); setOver(false); const f = e.dataTransfer.files?.[0]; if (f) onFile(f); }}>
      <div className="flex items-start gap-3">
        <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-navy text-xs font-semibold text-white" aria-hidden>{step}</span>
        <div className="min-w-0 flex-1">
          <label htmlFor={id} className="block text-sm font-semibold text-navy">{label}</label>
          <p className="text-xs text-ink-2">{hint}</p>
          {file ? (
            <p className="mt-2 flex items-center gap-2 text-sm text-ink">
              <CheckCircle2 size={16} className="shrink-0 text-teal-text" aria-hidden />
              <span className="truncate font-mono text-[13px]">{file.name}</span>
              <span className="shrink-0 text-xs text-ink-2">{formatBytes(file.size)}</span>
              <button type="button" onClick={() => onFile(null)} aria-label={`Remove ${file.name}`} className="ml-auto rounded p-1 text-ink-2 hover:bg-white hover:text-bad"><Trash2 size={15} /></button>
            </p>
          ) : (
            <p className="mt-2 text-sm text-ink-2">Drag a PDF here, or use the button.</p>
          )}
          <input id={id} type="file" accept="application/pdf,.pdf" className="sr-only" onChange={(e) => onFile(e.target.files?.[0] ?? null)} />
          <label htmlFor={id} className="mt-3 inline-flex h-9 cursor-pointer items-center gap-2 rounded-lg border border-teal bg-white px-3 text-sm font-medium text-teal-text hover:bg-teal/10 focus-within:ring-2 focus-within:ring-teal">
            <FileUp size={16} aria-hidden />{file ? "Choose a different file" : "Choose PDF file"}
          </label>
        </div>
      </div>
    </div>
  );
}

/** Upload the two PDFs and start a run. Used from Audit Runs and from Documents. */
export function StartRunDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { startRun } = useData();
  const [statement, setStatement] = useState<File | null>(null);
  const [invoices, setInvoices] = useState<File | null>(null);
  const [start, setStart] = useState("2026-04-01");
  const [end, setEnd] = useState("2026-04-30");
  const [force, setForce] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    if (!statement || !invoices) return setError("Choose both PDF files.");
    setBusy(true); setError("");
    try { await startRun(statement, invoices, start, end, force); onClose(); }
    catch (e) { setError(e instanceof ApiFailure ? e.message : "Upload failed"); }
    finally { setBusy(false); }
  };
  const date = "mt-1 block h-9 w-full rounded-lg border border-slate-400 px-2 text-sm text-ink";
  return (
    <Modal open={open} title="Start an audit run" onClose={onClose}
      footer={<><Button variant="secondary" onClick={onClose}>Cancel</Button><Button disabled={busy} onClick={() => void submit()}>{busy ? "Uploading…" : "Start run"}</Button></>}>
      <p className="mb-3 text-ink-2">Upload the two source PDFs. The run reads them, checks the numbers, matches payments to invoices and then waits for your review. Nothing is changed in your files.</p>
      {error && <p role="alert" className="mb-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-bad">{error}</p>}
      <div className="space-y-3">
        <FileDrop step={1} label="Bank statement (PDF)" hint="The account statement for the period, one PDF." file={statement} onFile={setStatement} />
        <FileDrop step={2} label="Vendor invoices (PDF)" hint="The vendor invoices for the same period, one PDF." file={invoices} onFile={setInvoices} />
      </div>
      <fieldset className="mt-4 rounded-xl border border-line p-3">
        <legend className="px-1 text-xs font-semibold uppercase tracking-wide text-ink-2">3 · Period covered</legend>
        <div className="grid grid-cols-2 gap-3">
          <label className="text-xs font-medium text-ink-2">Period start<input className={date} type="date" value={start} onChange={(e) => setStart(e.target.value)} /></label>
          <label className="text-xs font-medium text-ink-2">Period end<input className={date} type="date" value={end} onChange={(e) => setEnd(e.target.value)} /></label>
        </div>
      </fieldset>
      <label className="mt-3 flex items-center gap-2 text-xs text-ink-2"><input type="checkbox" checked={force} onChange={(e) => setForce(e.target.checked)} />Run again even if an identical run is finished</label>
    </Modal>
  );
}
