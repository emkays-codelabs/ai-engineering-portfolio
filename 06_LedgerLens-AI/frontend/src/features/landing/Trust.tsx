import { Calculator, FileCheck2, Ban, Sparkles, UserCheck } from "lucide-react";
import { Reveal } from "../../components/Reveal";

const points = [
  { icon: Calculator, t: "Deterministic financial calculations", d: "Money is Decimal in code and NUMERIC(18,2) in PostgreSQL. No floating-point arithmetic touches a rupee." },
  { icon: FileCheck2, t: "Evidence-backed decisions", d: "Each finding points to its source transactions, invoices, file and page." },
  { icon: UserCheck, t: "Human approval for material exceptions", d: "Reviewer, decision, time and comment are recorded. Nothing resolves itself." },
  { icon: Ban, t: "No payments or refunds, ever", d: "There is no tool that initiates payment, refund or any movement of money." },
  { icon: Sparkles, t: "AI assists; it does not decide", d: "Models help read and explain. They never confirm a match, resolve an exception or approve an outcome." },
];

export function Trust() {
  return (
    <section id="trust" className="scroll-mt-40 border-y border-line bg-white">
      <div className="mx-auto grid max-w-6xl gap-12 px-4 py-24 lg:grid-cols-[1fr_1.4fr]">
        <Reveal>
          <p className="text-sm font-semibold uppercase tracking-widest text-teal-text">Financial integrity</p>
          <h2 className="mt-2 font-display text-4xl font-semibold leading-tight text-navy sm:text-5xl">Built so every number can be defended.</h2>
          <p className="mt-4 text-lg text-ink-2">Audit tools earn trust by being explainable. LedgerLens keeps calculation, evidence and approval separate and visible.</p>
        </Reveal>
        <ul className="divide-y divide-line border-y border-line">
          {points.map(({ icon: Icon, t, d }, i) => (
            <Reveal as="li" key={t} delay={i} className="flex gap-5 py-6">
              <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-teal/12 text-teal-text"><Icon size={22} aria-hidden /></span>
              <div><h3 className="font-display text-xl font-semibold text-navy">{t}</h3><p className="mt-1 text-ink-2">{d}</p></div>
            </Reveal>
          ))}
        </ul>
      </div>
    </section>
  );
}
