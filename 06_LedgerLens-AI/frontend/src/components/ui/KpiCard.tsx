import type { ReactNode } from "react";
import { Card } from "./Card";

export function KpiCard({ label, value, icon, tone = "navy", hint }: {
  label: string; value: string | number; icon: ReactNode; tone?: "navy" | "teal" | "warn" | "bad"; hint?: string;
}) {
  const bar = { navy: "bg-deep", teal: "bg-teal", warn: "bg-amber-500", bad: "bg-red-500" }[tone];
  const color = { navy: "text-navy bg-surface-2", teal: "text-teal-text bg-teal/10", warn: "text-warn bg-amber-50", bad: "text-bad bg-red-50" }[tone];
  return (
    <Card className="card-lift relative overflow-hidden p-5">
      <span className={`absolute inset-x-0 top-0 h-1 ${bar}`} aria-hidden />
      <div className="flex items-center justify-between">
        <p className="text-xs font-medium text-ink-2">{label}</p>
        <span className={`rounded-lg p-1.5 ${color}`} aria-hidden>{icon}</span>
      </div>
      <p className="tnum mt-3 font-display text-[40px] font-semibold leading-none text-navy">{value}</p>
      {hint && <p className="mt-1.5 text-xs text-ink-2">{hint}</p>}
    </Card>
  );
}
