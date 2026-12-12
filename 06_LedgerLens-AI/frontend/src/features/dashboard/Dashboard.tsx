import { ArrowRight, AlertOctagon, ArrowLeftRight, CheckCircle2, Copy, FileWarning, HelpCircle, Landmark } from "lucide-react";
import { Link } from "react-router-dom";
import { useData } from "../../app/LiveData";
import { BigStat, Donut, RankedBars, RingGauge, SimpleBars, chartKindFor } from "../../components/charts/Charts";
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
        <PageTitle title="Dashboard" subtitle="Reconciliation and audit status for the latest run." guide={{ what: "Shows the status and headline counts of the selected audit run.", todo: "There is no run yet. Go to Audit Runs or Documents and upload a bank statement and vendor invoices.", next: "Open Documents, press Upload documents." }} />
        <Card><EmptyState title="No audit run yet" text="Upload a bank statement and vendor invoices to start. The whole journey takes a few minutes." /><div className="pb-6 text-center"><Link to="/documents" className="inline-flex items-center gap-2 rounded-lg bg-teal px-5 py-2 text-sm font-semibold text-navy hover:bg-[#00bfa3]">Upload documents<ArrowRight size={16} aria-hidden /></Link></div></Card>
      </>
    );
  }
  const c = summary.counts;
  const by = (t: string) => c.findings_by_type[t] ?? 0;
  const typeData = Object.entries(c.findings_by_type).map(([name, value]) => ({ name: label(name), value }));
  const kind = chartKindFor(typeData.length);
  return (
    <>
      <PageTitle title="Dashboard" subtitle={`Selected run, ${summary.period_start} to ${summary.period_end}.`} guide={{ what: "Summarises the selected run: how many transactions matched, how many findings exist and how many are still open. Every figure comes from the backend.", todo: "Read the counts, then follow the status. Pick another run in Audit Runs to compare.", next: "If findings are open, go to Human Review and record a decision for each." }} />
      <section className="mint mint-live rise relative mb-4 overflow-hidden rounded-xl border border-white p-4 shadow-[0_10px_30px_-18px_rgba(18,59,99,0.35)] sm:px-6" aria-label="Run summary">
        <p className="text-xs font-semibold uppercase tracking-widest text-teal-text">Run {summary.run_id.slice(0, 8)} · {summary.status.replaceAll("_", " ").toLowerCase()}</p>
        <h2 className="mt-1 font-display text-xl font-semibold leading-tight text-navy">
          {summary.status === "CREATED" || summary.status === "RUNNING" ? "The run is still executing." : summary.status === "FAILED" ? "The run failed; no findings can be trusted." : c.open_findings > 0 ? `${c.open_findings} of ${c.findings} findings are not yet closed by a person.` : `All ${c.findings} findings have a recorded decision.`}
        </h2>
        <p className="mt-1 text-xs text-ink-2">Findings come from deterministic rules and carry their evidence. Only a recorded human decision closes one.</p>
        <div className="mt-3 flex flex-wrap gap-2">
          <Link to="/human-review" className="card-lift inline-flex items-center gap-2 rounded-lg bg-teal px-4 py-1.5 text-sm font-semibold text-navy hover:bg-[#00bfa3]">{c.open_findings > 0 ? "Review findings" : "View decisions"}<ArrowRight size={16} aria-hidden /></Link>
          <Link to="/audit-runs" className="inline-flex items-center rounded-lg border border-line bg-white px-4 py-1.5 text-sm font-medium text-navy hover:bg-surface-2">View run</Link>
        </div>
      </section>
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <KpiCard index={0} label="Total transactions" value={c.transactions} icon={<Landmark size={16} />} />
        <KpiCard index={1} label="Matched transactions" value={c.matched} icon={<CheckCircle2 size={16} />} tone="teal" />
        <KpiCard index={2} label="Unmatched transactions" value={c.unmatched} icon={<HelpCircle size={16} />} tone="bad" />
        <KpiCard index={3} label="Duplicate payments (candidates)" value={by("DUPLICATE_PAYMENT_CANDIDATE")} icon={<Copy size={16} />} tone="warn" />
        <KpiCard index={4} label="Overpayments" value={by("OVERPAYMENT")} icon={<ArrowLeftRight size={16} />} tone="bad" />
        <KpiCard index={5} label="Tax discrepancies" value={by("TAX_MISMATCH")} icon={<FileWarning size={16} />} tone="warn" />
        <KpiCard index={6} label="Open findings" value={c.open_findings} icon={<AlertOctagon size={16} />} tone="bad" hint="Awaiting a recorded review decision" />
        <KpiCard index={7} label="Findings in total" value={c.findings} icon={<AlertOctagon size={16} />} />
      </div>
      <div className="mt-4 grid gap-3 lg:grid-cols-3">
        <Card>
          <CardHeader title="Reconciliation" subtitle="Statement lines" />
          <div className="p-3">
            {c.transactions === 0 ? <EmptyState title="No transactions" />
              : c.unmatched === 0 ? <RingGauge done={c.matched} total={c.transactions} caption="All lines matched or classified" />
              : <SimpleBars height={210} data={[{ name: "Matched", value: c.matched, color: chartColors.TEAL }, { name: "Unmatched", value: c.unmatched, color: chartColors.RED }]} />}
          </div>
        </Card>
        <Card>
          <CardHeader title="Findings" subtitle={kind === "ranked" ? "Ranked by exception type" : "By exception type"} />
          <div className="p-3">
            {kind === "none" ? <EmptyState title="No findings" text="Nothing needs attention." />
              : kind === "stat" ? <BigStat value={typeData[0].value} caption={`${typeData[0].name}: the only kind of finding in this run`} color={chartColors.NAVY} />
              : kind === "donut" ? <Donut data={typeData} height={210} />
              : <div className="p-1"><RankedBars data={[...typeData].sort((x, y) => y.value - x.value)} /></div>}
          </div>
        </Card>
        <Card>
          <CardHeader title="Review progress" subtitle="Findings with a recorded decision" />
          <div className="p-3">{c.findings === 0 ? <EmptyState title="Nothing to review" /> : <RingGauge done={c.findings - c.open_findings} total={c.findings} caption={c.open_findings === 0 ? "All findings decided" : `${c.open_findings} still open`} color={c.open_findings === 0 ? chartColors.TEAL : chartColors.AMBER} />}</div>
        </Card>
      </div>
    </>
  );
}
