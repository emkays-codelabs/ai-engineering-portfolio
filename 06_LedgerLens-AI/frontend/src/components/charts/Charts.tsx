import { Bar, BarChart, CartesianGrid, Cell, LabelList, Legend, Line, LineChart, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis, type TooltipContentProps } from "recharts";
import { useEffect, useId, useState } from "react";

const NAVY = "#0b1f3a";
const TEAL = "#00a88f";
const AMBER = "#d97706";
const RED = "#dc2626";
const GREY = "#94a3b8";
const AXIS = { fontSize: 12, fill: "#566579" };
const GRID = "#e6edf5";

// Each flat colour has a lighter partner so bars and ring segments read as gradients.
const SOFT: Record<string, string> = { [NAVY]: "#2a5c96", [TEAL]: "#5fd6c1", [AMBER]: "#f5b04c", [RED]: "#f58a8a", "#2563eb": "#7aa7f7", [GREY]: "#cbd5e1", "#7c3aed": "#b196f5", "#db2777": "#f08cb8", "#65a30d": "#a6d56b", "#0891b2": "#6dd0e6" };
const soft = (c: string) => SOFT[c] ?? c;

export interface StackDatum { name: string; [series: string]: string | number }

/** A small floating card instead of the library's default box. Shows names and counts only. */
function Tip({ active, payload, label }: TooltipContentProps) {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded-lg border border-line bg-white px-3 py-2 text-xs shadow-lg">
      {label !== undefined && label !== "" && <p className="mb-1 font-semibold text-navy">{String(label)}</p>}
      {payload.map((p) => (
        <p key={String(p.dataKey)} className="flex items-center gap-2 text-ink">
          <span className="h-2 w-2 rounded-full" style={{ background: p.color ?? (p.payload as { fill?: string })?.fill }} aria-hidden />
          <span>{p.name}</span><span className="tnum ml-auto pl-3 font-semibold text-navy">{p.value}</span>
        </p>
      ))}
    </div>
  );
}

export function StackedBars({ data, series, height = 260 }: { data: StackDatum[]; series: { key: string; label: string; color: string }[]; height?: number }) {
  const uid = useId().replace(/:/g, "");
  return (
    <div role="img" aria-label="Stacked bar chart of transaction counts by reconciliation status" style={{ height }}>
      <ResponsiveContainer>
        <BarChart data={data} layout="vertical" margin={{ left: 8, right: 16 }}>
          <defs>
            {series.map((s, i) => (
              <linearGradient key={s.key} id={`${uid}s${i}`} x1="0" x2="1" y1="0" y2="0"><stop offset="0%" stopColor={s.color} /><stop offset="100%" stopColor={soft(s.color)} /></linearGradient>
            ))}
          </defs>
          <CartesianGrid horizontal={false} stroke={GRID} strokeDasharray="3 5" />
          <XAxis type="number" allowDecimals={false} tick={AXIS} axisLine={false} tickLine={false} />
          <YAxis type="category" dataKey="name" tick={AXIS} width={96} axisLine={false} tickLine={false} />
          <Tooltip content={Tip} cursor={{ fill: "rgba(18,59,99,0.05)" }} />
          <Legend iconType="circle" wrapperStyle={{ fontSize: 12 }} />
          {series.map((s, i) => <Bar key={s.key} dataKey={s.key} name={s.label} stackId="a" fill={`url(#${uid}s${i})`} radius={i === series.length - 1 ? [0, 6, 6, 0] : 0} animationDuration={900} />)}
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function SimpleBars({ data, height = 260 }: { data: { name: string; value: number; color?: string }[]; height?: number }) {
  const uid = useId().replace(/:/g, "");
  return (
    <div role="img" aria-label={`Bar chart: ${data.map((d) => `${d.name} ${d.value}`).join(", ")}`} style={{ height }}>
      <ResponsiveContainer>
        <BarChart data={data} margin={{ top: 18, left: -18, right: 8 }} barCategoryGap="32%">
          <defs>
            {data.map((d, i) => (
              <linearGradient key={i} id={`${uid}b${i}`} x1="0" x2="0" y1="0" y2="1"><stop offset="0%" stopColor={soft(pick(d.color, i))} /><stop offset="100%" stopColor={pick(d.color, i)} /></linearGradient>
            ))}
          </defs>
          <CartesianGrid vertical={false} stroke={GRID} strokeDasharray="3 5" />
          <XAxis dataKey="name" tick={AXIS} axisLine={false} tickLine={false} />
          <YAxis allowDecimals={false} tick={AXIS} axisLine={false} tickLine={false} />
          <Tooltip content={Tip} cursor={{ fill: "rgba(18,59,99,0.05)" }} />
          <Bar dataKey="value" name="Count" radius={[10, 10, 2, 2]} maxBarSize={72} animationDuration={900}>
            {data.map((_, i) => <Cell key={i} fill={`url(#${uid}b${i})`} />)}
            <LabelList dataKey="value" position="top" style={{ fontSize: 13, fontWeight: 600, fill: NAVY }} />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

/** Distinct hues so every slice or bar in a series reads as its own category. */
const DONUT = [NAVY, TEAL, AMBER, RED, "#2563eb", "#7c3aed", "#db2777", "#65a30d", "#0891b2", GREY];
const SERIES = DONUT;
const pick = (c: string | undefined, i: number) => c ?? SERIES[i % SERIES.length];

/** A thin ring with the total in the middle and a legend that doubles as the key. Counts only. */
export function Donut({ data, height = 220, centerLabel = "findings" }: { data: { name: string; value: number }[]; height?: number; centerLabel?: string }) {
  const uid = useId().replace(/:/g, "");
  const total = data.reduce((n, d) => n + d.value, 0);
  return (
    <div className="flex flex-col items-center gap-3 sm:flex-row" role="img" aria-label={`Donut chart: ${data.map((d) => `${d.name} ${d.value}`).join(", ")}`}>
      <div className="relative w-full sm:w-1/2" style={{ height }}>
        <ResponsiveContainer>
          <PieChart>
            <defs>
              {data.map((_, i) => {
                const c = DONUT[i % DONUT.length];
                return <linearGradient key={i} id={`${uid}d${i}`} x1="0" x2="1" y1="0" y2="1"><stop offset="0%" stopColor={soft(c)} /><stop offset="100%" stopColor={c} /></linearGradient>;
              })}
            </defs>
            <Pie data={data} dataKey="value" nameKey="name" innerRadius="66%" outerRadius="92%" paddingAngle={3} cornerRadius={7} stroke="#fff" strokeWidth={2} startAngle={90} endAngle={-270} animationDuration={1000}>
              {data.map((_, i) => <Cell key={i} fill={`url(#${uid}d${i})`} />)}
            </Pie>
            <Tooltip content={Tip} />
          </PieChart>
        </ResponsiveContainer>
        <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
          <span className="tnum font-display text-3xl font-semibold leading-none text-navy">{total}</span>
          <span className="mt-1 text-[11px] uppercase tracking-wider text-ink-2">{centerLabel}</span>
        </div>
      </div>
      <ul className="w-full space-y-1.5 text-sm sm:w-1/2">
        {data.map((d, i) => (
          <li key={d.name} className="flex items-center gap-2">
            <span className="h-2.5 w-2.5 shrink-0 rounded-full" style={{ background: DONUT[i % DONUT.length] }} aria-hidden />
            <span className="truncate text-ink">{d.name}</span>
            <span className="tnum ml-auto font-semibold text-navy">{d.value}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

/** Horizontal ranked bars whose tracks fill in on load. Widths are shares of the largest count. */
export function RankedBars({ data }: { data: { name: string; value: number; color?: string }[] }) {
  const [shown, setShown] = useState(false);
  useEffect(() => { const t = requestAnimationFrame(() => setShown(true)); return () => cancelAnimationFrame(t); }, []);
  const max = Math.max(1, ...data.map((d) => d.value));
  return (
    <ul className="space-y-2.5">
      {data.map((d, i) => (
        <li key={d.name}>
          <div className="mb-1 flex items-center justify-between text-xs"><span className="text-ink">{d.name}</span><span className="tnum font-semibold text-navy">{d.value}</span></div>
          <div className="h-2.5 overflow-hidden rounded-full bg-surface-2" role="presentation">
            <div className="h-full rounded-full transition-[width] duration-1000 ease-out" style={{ width: shown ? `${(d.value / max) * 100}%` : "0%", background: `linear-gradient(90deg, ${pick(d.color, i)}, ${soft(pick(d.color, i))})` }} />
          </div>
        </li>
      ))}
    </ul>
  );
}

export function Trend({ data, xKey, yKey, label, height = 260 }: { data: Record<string, string | number>[]; xKey: string; yKey: string; label: string; height?: number }) {
  const uid = useId().replace(/:/g, "");
  return (
    <div role="img" aria-label={`Line chart: ${label}`} style={{ height }}>
      <ResponsiveContainer>
        <LineChart data={data} margin={{ left: -8, right: 12 }}>
          <defs><linearGradient id={`${uid}l`} x1="0" x2="1" y1="0" y2="0"><stop offset="0%" stopColor={TEAL} /><stop offset="100%" stopColor="#2563eb" /></linearGradient></defs>
          <CartesianGrid vertical={false} stroke={GRID} strokeDasharray="3 5" />
          <XAxis dataKey={xKey} tick={AXIS} axisLine={false} tickLine={false} />
          <YAxis allowDecimals={false} tick={AXIS} axisLine={false} tickLine={false} />
          <Tooltip content={Tip} />
          <Line type="monotone" dataKey={yKey} name={label} stroke={`url(#${uid}l)`} strokeWidth={3} dot={{ r: 4, fill: "#fff", stroke: TEAL, strokeWidth: 2 }} animationDuration={1000} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export const chartColors = { NAVY, TEAL, AMBER, RED, GREY };

/** One ring showing a share of a whole, with a caption. For "how much is done" questions. */
export function RingGauge({ done, total, caption, color = TEAL }: { done: number; total: number; caption: string; color?: string }) {
  const uid = useId().replace(/:/g, "");
  const [on, setOn] = useState(false);
  useEffect(() => { const t = requestAnimationFrame(() => setOn(true)); return () => cancelAnimationFrame(t); }, []);
  const share = total > 0 ? done / total : 0;
  const R = 52; const C = 2 * Math.PI * R;
  return (
    <div className="flex flex-col items-center py-2" role="img" aria-label={`${caption}: ${done} of ${total}`}>
      <div className="relative h-36 w-36">
        <svg viewBox="0 0 128 128" className="h-full w-full -rotate-90">
          <defs><linearGradient id={uid} x1="0" x2="1" y1="0" y2="1"><stop offset="0%" stopColor={soft(color)} /><stop offset="100%" stopColor={color} /></linearGradient></defs>
          <circle cx="64" cy="64" r={R} fill="none" stroke={GRID} strokeWidth="12" />
          <circle cx="64" cy="64" r={R} fill="none" stroke={`url(#${uid})`} strokeWidth="12" strokeLinecap="round" strokeDasharray={C} strokeDashoffset={on ? C * (1 - share) : C} style={{ transition: "stroke-dashoffset 1.1s cubic-bezier(.2,.7,.2,1)" }} />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center"><span className="tnum font-display text-3xl font-semibold leading-none text-navy">{done}</span><span className="mt-0.5 text-[11px] text-ink-2">of {total}</span></div>
      </div>
      <p className="mt-1 text-sm font-medium text-navy">{caption}</p>
    </div>
  );
}

/** A single value, when there is nothing to compare it with. */
export function BigStat({ value, caption, color = TEAL }: { value: number | string; caption: string; color?: string }) {
  return (
    <div className="flex flex-col items-center justify-center py-6 text-center">
      <span className="tnum font-display text-5xl font-semibold leading-none" style={{ color }}>{value}</span>
      <p className="mt-2 max-w-[16rem] text-sm text-ink-2">{caption}</p>
    </div>
  );
}

export type ChartKind = "none" | "stat" | "donut" | "ranked";
/** Pick the chart that suits the number of categories: one value is a stat, a few are parts of
 *  a whole (donut), many are a ranking. */
export function chartKindFor(categories: number): ChartKind {
  return categories === 0 ? "none" : categories === 1 ? "stat" : categories <= 4 ? "donut" : "ranked";
}
