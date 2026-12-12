import { ArrowRight, AlertOctagon, ArrowLeftRight, CheckCircle2, Copy, FileWarning, HelpCircle, Landmark } from "lucide-react";
import { Link } from "react-router-dom";
import { useData } from "../../app/LiveData";
import { Donut, SimpleBars } from "../../components/charts/Charts";
import { chartColors } from "../../components/charts/Charts";
import { Card, CardHeader, PageTitle } from "../../components/ui/Card";
import { EmptyState } from "../../components/ui/EmptyState";
import { KpiCard } from "../../components/ui/KpiCard";
import { label } from "../../lib/format";

// Every number is a count taken from the API run summary; nothing is calculated here.
export function Dashboard() {
  const { summary } = useData();
  if (!summary) {
    return (
      <>
        <PageTitle title="Dashboard" subtitle="Reconciliation and audit status for the latest run." />
        <Card><EmptyState title="No audit run yet" text="Start one from Audit Runs by uploading a bank statement and vendor invoices." /></Card>
      </>
    );
  }
  const c = summary.counts;
  const by = (t: string) => c.findings_by_type[t] ?? 0;
  const typeData = Object.entries(c.findings_by_type).map(([name, value]) => ({ name: label(name), value }));
  return (
    <>
      <PageTitle title="Dashboard" subtitle={`Selected run, ${summary.period_start} to ${summary.period_end}.`} />
      <section className="mint rise relative mb-6 overflow-hidden rounded-2xl border border-white p-6 shadow-[0_10px_30px_-18px_rgba(18,59,99,0.35)] sm:p-8" aria-label="Run summary">
        <p className="text-xs font-semibold uppercase tracking-widest text-teal-text">Run {summary.run_id.slice(0, 8)} · {summary.status.replaceAll("_", " ").toLowerCase()}</p>
        <h2 className="mt-2 font-display text-3xl font-semibold leading-tight text-navy">
          {summary.status === "CREATED" || summary.status === "RUNNING" ? "The run is still executing." : summary.status === "FAILED" ? "The run failed; no findings can be trusted." : c.open_findings > 0 ? `${c.open_findings} of ${c.findings} findings are not yet closed by a person.` : `All ${c.findings} findings have a recorded decision.`}
        </h2>
        <p className="mt-2 text-sm text-ink-2">Findings come from deterministic rules and carry their evidence. Only a recorded human decision closes one.</p>
        <div className="mt-5 flex flex-wrap gap-3">
          <Link to="/human-review" className="card-lift inline-flex items-center gap-2 rounded-xl bg-teal px-5 py-2.5 text-sm font-semibold text-navy hover:bg-[#00bfa3]">Review findings<ArrowRight size={16} aria-hidden /></Link>
          <Link to="/audit-runs" className="inline-flex items-center rounded-xl border border-line bg-white px-5 py-2.5 text-sm font-medium text-navy hover:bg-surface-2">View run</Link>
        </div>
      </section>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard label="Total transactions" value={c.transactions} icon={<Landmark size={16} />} />
        <KpiCard label="Matched transactions" value={c.matched} icon={<CheckCircle2 size={16} />} tone="teal" />
        <KpiCard label="Unmatched transactions" value={c.unmatched} icon={<HelpCircle size={16} />} tone="bad" />
        <KpiCard label="Duplicate payments (candidates)" value={by("DUPLICATE_PAYMENT_CANDIDATE")} icon={<Copy size={16} />} tone="warn" />
        <KpiCard label="Overpayments" value={by("OVERPAYMENT")} icon={<ArrowLeftRight size={16} />} tone="bad" />
        <KpiCard label="Tax discrepancies" value={by("TAX_MISMATCH")} icon={<FileWarning size={16} />} tone="warn" />
        <KpiCard label="Open findings" value={c.open_findings} icon={<AlertOctagon size={16} />} tone="bad" hint="Awaiting a recorded review decision" />
        <KpiCard label="Findings in total" value={c.findings} icon={<AlertOctagon size={16} />} />
      </div>
      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader title="Matched versus unmatched" subtitle="Statement lines" />
          <div className="p-4"><SimpleBars height={190} data={[{ name: "Matched", value: c.matched, color: chartColors.NAVY }, { name: "Unmatched", value: c.unmatched, color: chartColors.RED }]} /></div>
        </Card>
        <Card>
          <CardHeader title="Finding distribution" subtitle="By exception type" />
          <div className="p-4">{typeData.length ? <Donut data={typeData} /> : <EmptyState title="No findings" />}</div>
        </Card>
      </div>
    </>
  );
}
