import { BarChart3, FileText, LayoutDashboard, PlayCircle, Receipt, Scale, ScanSearch, ShieldAlert, UserCheck } from "lucide-react";
import { Reveal } from "../../components/Reveal";
import { SeverityBadge } from "../../components/ui/Badge";
import { exceptions, transactions } from "../../data";
import { label } from "../../lib/format";

const side = [LayoutDashboard, PlayCircle, FileText, Scale, ScanSearch, Receipt, ShieldAlert, UserCheck, BarChart3];

// A static illustration built from the supplied synthetic dataset (src/data); the app screens read the API.
export function ProductPreview() {
  const n = (f: (t: (typeof transactions)[number]) => boolean) => transactions.filter(f).length;
  const kpis = [["Transactions", transactions.length], ["Matched", n((t) => t.invoiceId !== null)], ["Unmatched", n((t) => t.status === "UNMATCHED")], ["Open exceptions", exceptions.length]];
  const bars = [["Matched", n((t) => t.status === "MATCHED"), "#123b63"], ["Partial", n((t) => t.status === "PARTIAL"), "#00a88f"], ["Duplicate", n((t) => t.status === "REVIEW"), "#d97706"], ["Unmatched", n((t) => t.status === "UNMATCHED"), "#dc2626"], ["Non-invoice", n((t) => t.status === "NON_INVOICE"), "#94a3b8"]] as const;
  const types = Object.entries(exceptions.reduce<Record<string, number>>((a, e) => ({ ...a, [e.type]: (a[e.type] ?? 0) + 1 }), {}));
  const colors = ["#123b63", "#00a88f", "#d97706", "#dc2626", "#2563eb", "#94a3b8"];
  let acc = 0;
  const total = exceptions.length;
  return (
    <section id="preview" className="mx-auto max-w-6xl scroll-mt-40 px-4 py-24">
      <Reveal>
        <p className="text-sm font-semibold uppercase tracking-widest text-teal-text">Platform Preview</p>
        <h2 className="mt-2 max-w-3xl font-display text-4xl font-semibold text-navy sm:text-5xl">The dashboard, at a glance.</h2>
        <p className="mt-3 max-w-2xl text-lg text-ink-2">A static illustration built from the supplied synthetic dataset. The app screens show the figures of the run you select.</p>
      </Reveal>
      <Reveal className="mt-12">
        <div className="overflow-hidden rounded-2xl border border-line bg-white shadow-[0_40px_80px_-40px_rgba(18,59,99,0.5)]" aria-label="Dashboard preview">
          <div className="flex items-center gap-2 border-b border-line bg-surface-2 px-4 py-2.5">
            <span className="h-2.5 w-2.5 rounded-full bg-red-300" /><span className="h-2.5 w-2.5 rounded-full bg-amber-300" /><span className="h-2.5 w-2.5 rounded-full bg-green-300" />
            <span className="ml-3 rounded-md bg-white px-3 py-0.5 font-mono text-[11px] text-ink-2">ledgerlens · overview · static sample</span>
          </div>
          <div className="grid grid-cols-[52px_1fr] bg-bg">
            <div className="flex flex-col items-center gap-3 border-r border-line bg-white py-4">{side.map((Ic, i) => <span key={i} className={`rounded-lg p-2 ${i === 0 ? "bg-teal/15 text-teal-text" : "text-ink-2"}`}><Ic size={16} aria-hidden /></span>)}</div>
            <div className="space-y-4 p-4 sm:p-6">
              <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
                {kpis.map(([k, v]) => <div key={k} className="rounded-xl border border-line bg-white p-3"><p className="text-[11px] text-ink-2">{k}</p><p className="tnum font-display text-3xl font-semibold text-navy">{v}</p></div>)}
              </div>
              <div className="grid gap-4 lg:grid-cols-3">
                <div className="rounded-xl border border-line bg-white p-4 lg:col-span-2">
                  <p className="mb-3 text-sm font-semibold text-navy">Transaction reconciliation overview</p>
                  <div className="flex h-36 items-end gap-4">
                    {bars.map(([k, v, c], i) => (<div key={k} className="flex flex-1 flex-col items-center gap-1"><div className="bar in w-full rounded-t-md" style={{ height: `${Math.max(8, v * 14)}px`, background: c, ["--d" as string]: i }} /><span className="text-[10px] text-ink-2">{k}</span></div>))}
                  </div>
                </div>
                <div className="rounded-xl border border-line bg-white p-4">
                  <p className="mb-3 text-sm font-semibold text-navy">Exception distribution</p>
                  <svg viewBox="0 0 120 120" className="mx-auto h-32 w-32" role="img" aria-label="Donut of exceptions by type">
                    <circle cx="60" cy="60" r="42" fill="none" stroke="#edf3f9" strokeWidth="16" />
                    {types.map(([t, c], i) => { const len = (c / total) * 264; const el = <circle key={t} cx="60" cy="60" r="42" fill="none" stroke={colors[i % 6]} strokeWidth="16" strokeDasharray={`${len - 2} 264`} strokeDashoffset={-acc} transform="rotate(-90 60 60)" />; acc += len; return el; })}
                    <text x="60" y="66" textAnchor="middle" className="fill-navy font-display" fontSize="22" fontWeight="600">{total}</text>
                  </svg>
                </div>
              </div>
              <div className="grid gap-4 lg:grid-cols-2">
                <div className="rounded-xl border border-line bg-white p-4"><p className="mb-2 text-sm font-semibold text-navy">Recent audit activity</p>
                  {["Reached the human-review gate: 4 HIGH exceptions", "Reconciliation retry stopped: NO_PROGRESS", "Statement balance check passed"].map((t) => <p key={t} className="flex items-center gap-2 border-t border-line py-2 text-xs text-navy first:border-0"><span className="h-1.5 w-1.5 rounded-full bg-teal" />{t}</p>)}
                </div>
                <div className="rounded-xl border border-line bg-white p-4"><p className="mb-2 text-sm font-semibold text-navy">Human review queue</p>
                  {exceptions.slice(0, 4).map((e) => <p key={e.id} className="flex items-center justify-between gap-2 border-t border-line py-1.5 text-xs text-navy first:border-0"><span className="truncate"><span className="font-mono">{e.id}</span> · {label(e.type)}</span><SeverityBadge severity={e.severity} /></p>)}
                </div>
              </div>
            </div>
          </div>
        </div>
      </Reveal>
    </section>
  );
}
