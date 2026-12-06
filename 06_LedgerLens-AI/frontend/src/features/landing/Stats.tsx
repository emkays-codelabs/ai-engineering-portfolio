import { useCountUp, useInView } from "../../lib/useInView";

const stats = [
  { n: 12, label: "Bank transactions" },
  { n: 7, label: "Vendor invoices" },
  { n: 8, label: "Expected audit findings" },
  { n: 6, label: "Specialist agents" },
];

function Stat({ n, label, run }: { n: number; label: string; run: boolean }) {
  const v = useCountUp(n, run);
  return (
    <div className="px-4 py-3 text-center">
      <p className="tnum font-display text-4xl font-semibold leading-none text-navy">{v}</p>
      <p className="mt-1.5 text-xs font-medium text-ink-2">{label}</p>
    </div>
  );
}

export function Stats() {
  const { ref, inView } = useInView<HTMLElement>(0.3);
  return (
    <section ref={ref} aria-label="Supplied dataset in numbers" className="border-t border-line bg-white/80">
      <div className="mx-auto max-w-6xl px-4">
        <dl className="grid grid-cols-2 divide-line sm:divide-x lg:grid-cols-4">
          {stats.map((s) => (<div key={s.label}><dt className="sr-only">{s.label}</dt><dd><Stat {...s} run={inView} /></dd></div>))}
        </dl>
        <p className="border-t border-line py-1.5 text-center text-[11px] text-ink-2">Synthetic demo data · supplied assignment dataset, fictional company</p>
      </div>
    </section>
  );
}
