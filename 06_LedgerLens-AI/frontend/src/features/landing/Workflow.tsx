import { useInView } from "../../lib/useInView";
import { HeroFlow } from "./HeroFlow";

const steps = [
  ["01", "Upload documents", "Bank statement and vendor invoices as PDFs."],
  ["02", "Extract and validate", "Typed records; totals and balances checked."],
  ["03", "Reconcile transactions", "One deterministic cascade, then a bounded retry."],
  ["04", "Detect exceptions", "Duplicates, overpayments, tax differences."],
  ["05", "Human review", "A reviewer decides; the decision is recorded."],
  ["06", "Generate reports", "CSV and PDF with evidence for every finding."],
];

export function Workflow() {
  const { ref, inView } = useInView<HTMLElement>(0.25);
  return (
    <section id="how" ref={ref} className={`mx-auto max-w-6xl scroll-mt-40 px-4 py-24 ${inView ? "in" : ""}`}>
      <p className="text-sm font-semibold uppercase tracking-widest text-teal-text">How It Works</p>
      <h2 className="mt-2 max-w-3xl font-display text-4xl font-semibold text-navy sm:text-5xl">From documents to a reviewed report in six steps.</h2>
      <div className="mx-auto mt-12 max-w-3xl rounded-3xl border border-line bg-white p-4 shadow-[0_30px_60px_-36px_rgba(18,59,99,0.4)] sm:p-8"><HeroFlow /></div>
      <div className="relative mt-14">
        <svg className="pointer-events-none absolute left-0 right-0 top-6 hidden h-4 w-full lg:block" preserveAspectRatio="none" viewBox="0 0 100 4" aria-hidden>
          <line x1="8" y1="2" x2="92" y2="2" stroke="#dfe7f0" strokeWidth="1.2" vectorEffect="non-scaling-stroke" />
          <line x1="8" y1="2" x2="92" y2="2" pathLength={1} stroke="#00a88f" strokeWidth="2.5" vectorEffect="non-scaling-stroke" strokeLinecap="round" className={`draw ${inView ? "in" : ""}`} />
        </svg>
        <ol className="relative grid gap-8 border-l-2 border-line pl-8 lg:grid-cols-6 lg:gap-4 lg:border-0 lg:pl-0">
          {steps.map(([n, t, d], i) => (
            <li key={n} className="reveal relative lg:text-center" style={{ ["--d" as string]: i + 1, opacity: inView ? 1 : 0, transform: inView ? "none" : undefined, transition: "opacity .7s, transform .7s", transitionDelay: `${i * 160}ms` }}>
              <span className="absolute -left-[50px] top-0 flex h-10 w-10 items-center justify-center rounded-full border-2 border-teal bg-white font-display text-sm font-semibold text-teal-text shadow-sm lg:static lg:mx-auto lg:h-12 lg:w-12 lg:text-base">{n}</span>
              <h3 className="mt-0 font-display text-lg font-semibold text-navy lg:mt-4">{t}</h3>
              <p className="mt-1 text-sm text-ink-2">{d}</p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
