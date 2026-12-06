import { ScanSearch } from "lucide-react";

const rows = [
  { id: "TXN-001", who: "ACME OFFICE SYSTEMS", amt: "₹1,18,000.00", tag: "Matched", tone: "ok" },
  { id: "TXN-003", who: "PAPER & PENS CO", amt: "₹23,600.00", tag: "Duplicate candidate", tone: "warn" },
  { id: "TXN-004", who: "CLIENT RECEIPT - ORBIT", amt: "₹59,000.00", tag: "Receipt, not an exception", tone: "ok" },
  { id: "TXN-008", who: "UNKNOWN CONSULTING", amt: "₹35,400.00", tag: "Unmatched debit", tone: "bad" },
  { id: "TXN-010", who: "ACME OFFICE SYSTEMS", amt: "₹1,18,000.00", tag: "Repeat of TXN-001", tone: "warn" },
  { id: "TXN-011", who: "BRIGHT CLOUD HOSTING", amt: "₹59,000.00", tag: "GST differs by ₹1,000.00", tone: "warn" },
] as const;

const flag = { ok: "rgba(21,128,61,.12)", warn: "rgba(217,119,6,.16)", bad: "rgba(220,38,38,.13)" };
const tagCls = { ok: "bg-green-50 text-ok border-green-200", warn: "bg-amber-50 text-warn border-amber-200", bad: "bg-red-50 text-bad border-red-200" };

// Decorative, CSS-only demo of the product idea: a lens passes over the ledger and flags lines.
export function LensLedger({ className = "" }: { className?: string }) {
  return (
    <div className={`relative ${className}`} aria-hidden="true" style={{ ["--rh" as string]: "clamp(38px, 6.2vh, 56px)" }}>
      <div className="absolute -inset-4 -z-10 rounded-[28px] bg-gradient-to-br from-teal/25 via-sky-200/40 to-transparent blur-2xl" />
      <div className="overflow-hidden rounded-2xl border border-line bg-white shadow-[0_30px_60px_-30px_rgba(18,59,99,0.45)]">
        <div className="flex items-center justify-between border-b border-line bg-surface-2/70 px-5 py-2.5">
          <div>
            <p className="font-display text-base font-semibold text-navy">Bank statement · April 2026</p>
            <p className="text-[11px] text-ink-2">Synthetic demo data</p>
          </div>
          <span className="rounded-full bg-teal/15 px-2.5 py-1 text-[11px] font-semibold text-teal-text">Lens scanning</span>
        </div>
        <div className="relative py-2">
          <div className="lens-ring pointer-events-none absolute left-0 right-0 top-2 z-10 h-[var(--rh)] rounded-xl border-2 border-teal shadow-[0_0_0_4px_rgba(0,168,143,0.12)]">
            <span className="absolute left-3 top-1/2 flex h-8 w-8 -translate-y-1/2 items-center justify-center rounded-full border-2 border-teal bg-white text-teal-text shadow"><ScanSearch size={16} /></span>
          </div>
          {rows.map((r, i) => (
            <div key={r.id} style={{ ["--i" as string]: i + 1, ["--flag" as string]: flag[r.tone] }} className="lens-row flex h-[var(--rh)] items-center gap-3 rounded-xl pl-14 pr-7">
              <span className="font-mono text-xs text-ink-2">{r.id}</span>
              <span className="min-w-0 flex-1 truncate text-sm font-medium text-navy" title={r.who}>{r.who}</span>
              <span className="tnum hidden shrink-0 text-sm text-navy sm:block">{r.amt}</span>
              <span style={{ ["--i" as string]: i + 1 }} className={`lens-tag hidden shrink-0 whitespace-nowrap rounded-full border px-2 py-0.5 text-[11px] font-medium lg:block ${tagCls[r.tone]}`}>{r.tag}</span>
            </div>
          ))}
        </div>
        <div className="grid grid-cols-3 border-t border-line text-center">
          {[["12", "lines read"], ["8", "exceptions"], ["0", "payments made"]].map(([n, l]) => (
            <div key={l} className="py-2"><p className="font-display text-xl font-semibold text-navy">{n}</p><p className="text-[11px] text-ink-2">{l}</p></div>
          ))}
        </div>
      </div>
    </div>
  );
}
