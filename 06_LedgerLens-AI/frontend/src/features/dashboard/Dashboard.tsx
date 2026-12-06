import { ArrowRight, AlertOctagon, ArrowLeftRight, CheckCircle2, Copy, FileWarning, HelpCircle, Landmark, ListChecks } from "lucide-react";
import { Link } from "react-router-dom";
import { useDemo } from "../../app/DemoState";
import { Donut, SimpleBars, StackedBars, Trend, chartColors } from "../../components/charts/Charts";
import { StatusBadge } from "../../components/ui/Badge";
import { Card, CardHeader, PageTitle } from "../../components/ui/Card";
import { KpiCard } from "../../components/ui/KpiCard";
import { activity, transactions, trend } from "../../data";
import { label } from "../../lib/format";

export function Dashboard() {
  const { exceptions, runs } = useDemo();
  const count = (f: (t: (typeof transactions)[number]) => boolean) => transactions.filter(f).length;
  const matched = count((t) => t.invoiceId !== null);
  const unmatched = count((t) => t.status === "UNMATCHED");
  const nonInvoice = count((t) => t.status === "NON_INVOICE");
  const byType = (type: string) => exceptions.filter((e) => e.type === type).length;
  const open = exceptions.filter((e) => e.review === "PENDING").length;

  const typeData = Object.entries(
    exceptions.reduce<Record<string, number>>((acc, e) => ({ ...acc, [label(e.type)]: (acc[label(e.type)] ?? 0) + 1 }), {}),
  ).map(([name, value]) => ({ name, value }));

  return (
    <>
      <PageTitle title="Dashboard" subtitle="Reconciliation and audit status for the selected period (demo data)." />
      <section className="mint rise relative mb-6 overflow-hidden rounded-2xl border border-white p-6 shadow-[0_10px_30px_-18px_rgba(18,59,99,0.35)] sm:p-8" style={{ ["--d" as string]: 1 }} aria-label="Run summary">
        <div className="flex flex-wrap items-center justify-between gap-6">
          <div className="max-w-xl">
            <p className="text-xs font-semibold uppercase tracking-widest text-teal-text">Latest run · RUN-003 · April 2026</p>
            <h2 className="mt-2 font-display text-3xl font-semibold leading-tight text-navy">{open > 0 ? `${open} of ${exceptions.length} exceptions are waiting for a human decision.` : "Every exception has a simulated decision."}</h2>
            <p className="mt-2 text-sm text-ink-2">Findings come from deterministic rules and carry their evidence. Decisions in this prototype are simulated and never change a financial record.</p>
            <div className="mt-5 flex flex-wrap gap-3">
              <Link to="/human-review" className="card-lift inline-flex items-center gap-2 rounded-xl bg-teal px-5 py-2.5 text-sm font-semibold text-navy hover:bg-[#00bfa3]">Review exceptions<ArrowRight size={16} aria-hidden /></Link>
              <Link to="/audit-runs" className="inline-flex items-center rounded-xl border border-line bg-white px-5 py-2.5 text-sm font-medium text-navy hover:bg-surface-2">View run</Link>
            </div>
          </div>
          <div className="flex items-center gap-4" aria-label={`${exceptions.length - open} of ${exceptions.length} decided`}>
            <svg width="120" height="120" viewBox="0 0 120 120" role="img" aria-label="Decision progress">
              <circle cx="60" cy="60" r="50" fill="none" stroke="#dfe7f0" strokeWidth="12" />
              <circle cx="60" cy="60" r="50" fill="none" stroke="#00a88f" strokeWidth="12" strokeLinecap="round" strokeDasharray={`${((exceptions.length - open) / exceptions.length) * 314} 314`} transform="rotate(-90 60 60)" />
              <text x="60" y="58" textAnchor="middle" className="fill-navy font-display" fontSize="30" fontWeight="600">{exceptions.length - open}/{exceptions.length}</text>
              <text x="60" y="78" textAnchor="middle" fontSize="11" fill="#566579">decided</text>
            </svg>
          </div>
        </div>
      </section>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard label="Total transactions" value={transactions.length} icon={<Landmark size={16} />} />
        <KpiCard label="Matched transactions" value={matched} icon={<CheckCircle2 size={16} />} tone="teal" hint="Linked to an invoice; includes candidates under review" />
        <KpiCard label="Unmatched transactions" value={unmatched} icon={<HelpCircle size={16} />} tone="bad" />
        <KpiCard label="Duplicate payments (candidates)" value={byType("DUPLICATE_PAYMENT_CANDIDATE")} icon={<Copy size={16} />} tone="warn" />
        <KpiCard label="Overpayments" value={byType("OVERPAYMENT")} icon={<ArrowLeftRight size={16} />} tone="bad" />
        <KpiCard label="Tax discrepancies" value={byType("TAX_MISMATCH")} icon={<FileWarning size={16} />} tone="warn" />
        <KpiCard label="Open audit exceptions" value={open} icon={<AlertOctagon size={16} />} tone="bad" hint="Awaiting a recorded review decision" />
        <KpiCard label="Non-invoice items" value={nonInvoice} icon={<ListChecks size={16} />} hint="Receipt, GST payment, bank charge: categories, not exceptions" />
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader title="Transaction reconciliation overview" subtitle="Count of the 12 statement lines by outcome" />
          <div className="p-4">
            <StackedBars
              data={[{ name: "Transactions", Matched: count((t) => t.status === "MATCHED"), "Partial payment": count((t) => t.status === "PARTIAL"), "Duplicate candidate": count((t) => t.status === "REVIEW"), Unmatched: unmatched, "Non-invoice": nonInvoice }]}
              series={[
                { key: "Matched", label: "Matched", color: chartColors.NAVY },
                { key: "Partial payment", label: "Partial payment", color: chartColors.TEAL },
                { key: "Duplicate candidate", label: "Duplicate candidate", color: chartColors.AMBER },
                { key: "Unmatched", label: "Unmatched", color: chartColors.RED },
                { key: "Non-invoice", label: "Non-invoice", color: chartColors.GREY },
              ]}
              height={160}
            />
          </div>
        </Card>
        <Card>
          <CardHeader title="Matched versus unmatched" subtitle="Statement lines" />
          <div className="p-4">
            <SimpleBars height={190} data={[{ name: "Matched", value: matched, color: chartColors.NAVY }, { name: "Unmatched", value: unmatched, color: chartColors.RED }, { name: "Non-invoice", value: nonInvoice, color: chartColors.GREY }]} />
          </div>
        </Card>
        <Card>
          <CardHeader title="Exception distribution" subtitle="The eight expected exceptions on the supplied data" />
          <div className="p-4"><Donut data={typeData} /></div>
        </Card>
        <Card>
          <CardHeader title="Exceptions per audit run" subtitle="RUN-001 and RUN-002 are invented demo history" />
          <div className="p-4"><Trend data={trend} xKey="run" yKey="exceptions" label="Exceptions" /></div>
        </Card>
      </div>

      <Card className="mt-6">
        <CardHeader title="Recent audit activity" action={<Link to="/audit-runs" className="text-sm text-teal-text hover:underline">All runs</Link>} />
        <ul className="divide-y divide-line">
          {activity.map((a) => (
            <li key={a.id} className="flex flex-wrap items-center gap-3 px-5 py-3 text-sm">
              <StatusBadge tone={a.status}>{a.status === "success" ? "OK" : a.status === "warning" ? "Attention" : a.status === "danger" ? "Failed" : "Info"}</StatusBadge>
              <span className="text-navy">{a.text}</span>
              <time className="tnum ml-auto text-xs text-ink-2">{a.at}</time>
            </li>
          ))}
        </ul>
        <p className="border-t border-line px-5 py-2 text-xs text-ink-2">{runs.length} runs listed. Sample entries are marked in their names.</p>
      </Card>
    </>
  );
}
