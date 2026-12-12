import { ArrowLeft, ArrowRight, Info } from "lucide-react";
import { Link, NavLink } from "react-router-dom";
import { useData } from "../app/LiveData";

// The order a person works through the app. `to` is where each step starts.
export const STEPS: { n: number; title: string; to: string; paths: string[] }[] = [
  { n: 1, title: "Upload", to: "/documents", paths: ["/documents"] },
  { n: 2, title: "Run", to: "/audit-runs", paths: ["/audit-runs"] },
  { n: 3, title: "Analyse", to: "/reconciliation", paths: ["/reconciliation", "/anomalies", "/tax-intelligence"] },
  { n: 4, title: "Review", to: "/audit-findings", paths: ["/audit-findings", "/human-review"] },
  { n: 5, title: "Report", to: "/reports", paths: ["/reports"] },
];
// Every page of the journey, in order, for the Previous and Next buttons.
const ORDER: { to: string; label: string }[] = [
  { to: "/documents", label: "Upload & Documents" }, { to: "/audit-runs", label: "Audit Runs" },
  { to: "/reconciliation", label: "Reconciliation" }, { to: "/anomalies", label: "Anomalies" },
  { to: "/tax-intelligence", label: "Tax Intelligence" }, { to: "/audit-findings", label: "Audit Findings" },
  { to: "/human-review", label: "Human Review" }, { to: "/reports", label: "Reports" },
];

/** Where you are in the journey, as a row of numbered steps. */
export function Stepper({ pathname }: { pathname: string }) {
  const current = STEPS.find((s) => s.paths.some((p) => pathname.startsWith(p)))?.n;
  return (
    <nav aria-label="Workflow steps" className="mb-3">
      <ol className="flex flex-wrap items-center gap-1.5 text-xs">
        {STEPS.map((s) => (
          <li key={s.n} className="flex items-center gap-1.5">
            <NavLink to={s.to} aria-current={current === s.n ? "step" : undefined}
              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 font-medium ${current === s.n ? "step-now border-teal bg-teal/15 text-navy" : "border-line bg-white text-ink-2 hover:bg-surface-2 hover:text-navy"}`}>
              <span className={`flex h-4 w-4 items-center justify-center rounded-full text-[10px] font-semibold ${current === s.n ? "bg-teal text-white" : "bg-surface-2"}`} aria-hidden>{s.n}</span>{s.title}
            </NavLink>
            {s.n < STEPS.length && <span className="text-ink-2/50" aria-hidden>›</span>}
          </li>
        ))}
      </ol>
    </nav>
  );
}

/** A plain statement of what the run needs from you now, with a button to go there. */
export function NextAction({ pathname }: { pathname: string }) {
  const { summary, reviewItems } = useData();
  if (!summary) return null;
  const waiting = summary.status === "WAITING_FOR_REVIEW";
  let text = ""; let to = ""; let cta = "";
  if (waiting && reviewItems.length > 0 && !pathname.startsWith("/human-review")) {
    text = `${reviewItems.length} item${reviewItems.length === 1 ? "" : "s"} need your decision before the run can finish.`; to = "/human-review"; cta = "Open Human Review";
  } else if (waiting && reviewItems.length === 0 && !pathname.startsWith("/audit-runs")) {
    text = "Every item has a decision. Continue the run to finish it."; to = "/audit-runs"; cta = "Go to Audit Runs";
  } else if ((summary.status === "COMPLETED" || summary.status === "COMPLETED_WITH_OPEN_ITEMS") && !pathname.startsWith("/reports")) {
    text = "The run is finished. Generate the audit report."; to = "/reports"; cta = "Open Reports";
  }
  if (!to) return null;
  return (
    <div role="status" className="slide-down mb-3 flex flex-wrap items-center gap-3 rounded-lg border border-amber-300 bg-amber-50 px-3 py-2 text-sm text-warn">
      <Info size={16} aria-hidden /><span className="flex-1">{text}</span>
      <Link to={to} className="inline-flex items-center gap-1 rounded-md bg-navy px-3 py-1 text-xs font-semibold text-white press hover:bg-deep">{cta}<ArrowRight size={13} aria-hidden /></Link>
    </div>
  );
}

/** Previous and Next page of the journey, below the content. */
export function PrevNext({ pathname }: { pathname: string }) {
  const i = ORDER.findIndex((o) => pathname.startsWith(o.to));
  if (i < 0) return null;
  const prev = ORDER[i - 1]; const next = ORDER[i + 1];
  return (
    <nav aria-label="Previous and next step" className="mt-6 flex items-center justify-between border-t border-line pt-3 text-sm">
      {prev ? <Link to={prev.to} className="inline-flex items-center gap-1 text-ink-2 hover:text-navy"><ArrowLeft size={15} aria-hidden />Previous: {prev.label}</Link> : <span />}
      {next ? <Link to={next.to} className="inline-flex items-center gap-1 rounded-lg bg-teal px-3 py-1.5 press font-semibold text-navy hover:bg-[#00bfa3]">Next: {next.label}<ArrowRight size={15} aria-hidden /></Link> : <span />}
    </nav>
  );
}
