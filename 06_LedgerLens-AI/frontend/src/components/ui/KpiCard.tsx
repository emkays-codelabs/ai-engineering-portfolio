import type { ReactNode } from "react";
import { useCountUp } from "../../hooks/useCountUp";
import { Card } from "./Card";

export function KpiCard({ label, value, icon, tone = "navy", hint, index = 0 }: {
  label: string; value: string | number; icon: ReactNode; tone?: "navy" | "teal" | "warn" | "bad"; hint?: string; index?: number;
}) {
  const counted = useCountUp(typeof value === "number" ? value : 0);
  const bar = { navy: "bg-deep", teal: "bg-teal", warn: "bg-amber-500", bad: "bg-red-500" }[tone];
  const color = { navy: "text-navy bg-surface-2", teal: "text-teal-text bg-teal/10", warn: "text-warn bg-amber-50", bad: "text-bad bg-red-50" }[tone];
  return (
    <Card style={{ ["--d" as string]: index }} className="card-lift relative overflow-hidden px-4 py-3">
      <span className={`absolute inset-x-0 top-0 h-1 ${bar}`} aria-hidden />
      <div className="flex items-center justify-between">
        <p className="text-xs font-medium text-ink-2">{label}</p>
        <span className={`rounded-md p-1 ${color}`} aria-hidden>{icon}</span>
      </div>
      <p className="tnum mt-1.5 font-display text-[28px] font-semibold leading-none text-navy">{typeof value === "number" ? counted : value}</p>
      {hint && <p className="mt-1 text-[11px] text-ink-2">{hint}</p>}
    </Card>
  );
}
