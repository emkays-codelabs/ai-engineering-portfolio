import { Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

const NAVY = "#0b1f3a";
const TEAL = "#00a88f";
const AMBER = "#d97706";
const RED = "#dc2626";
const GREY = "#94a3b8";
const AXIS = { fontSize: 12, fill: "#566579" };

export interface StackDatum { name: string; [series: string]: string | number }

export function StackedBars({ data, series, height = 260 }: { data: StackDatum[]; series: { key: string; label: string; color: string }[]; height?: number }) {
  return (
    <div role="img" aria-label="Stacked bar chart of transaction counts by reconciliation status" style={{ height }}>
      <ResponsiveContainer>
        <BarChart data={data} layout="vertical" margin={{ left: 8, right: 16 }}>
          <CartesianGrid horizontal={false} stroke="#dfe7f0" />
          <XAxis type="number" allowDecimals={false} tick={AXIS} />
          <YAxis type="category" dataKey="name" tick={AXIS} width={96} />
          <Tooltip />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          {series.map((s) => (
            <Bar key={s.key} dataKey={s.key} name={s.label} stackId="a" fill={s.color} />
          ))}
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function SimpleBars({ data, height = 260 }: { data: { name: string; value: number; color?: string }[]; height?: number }) {
  return (
    <div role="img" aria-label="Bar chart" style={{ height }}>
      <ResponsiveContainer>
        <BarChart data={data} margin={{ left: -8, right: 8 }}>
          <CartesianGrid vertical={false} stroke="#dfe7f0" />
          <XAxis dataKey="name" tick={AXIS} />
          <YAxis allowDecimals={false} tick={AXIS} />
          <Tooltip />
          <Bar dataKey="value" fill={NAVY} radius={[4, 4, 0, 0]}>
            {data.map((d, i) => (
              <Cell key={i} fill={d.color ?? NAVY} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

const DONUT = [NAVY, TEAL, AMBER, RED, "#2563eb", GREY];
export function Donut({ data, height = 260 }: { data: { name: string; value: number }[]; height?: number }) {
  return (
    <div role="img" aria-label="Donut chart of exceptions by type" style={{ height }}>
      <ResponsiveContainer>
        <PieChart>
          <Pie data={data} dataKey="value" nameKey="name" innerRadius={55} outerRadius={90} paddingAngle={2}>
            {data.map((_, i) => (
              <Cell key={i} fill={DONUT[i % DONUT.length]} />
            ))}
          </Pie>
          <Tooltip />
          <Legend wrapperStyle={{ fontSize: 12 }} />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
}

export function Trend({ data, xKey, yKey, label, height = 260 }: { data: Record<string, string | number>[]; xKey: string; yKey: string; label: string; height?: number }) {
  return (
    <div role="img" aria-label={`Line chart: ${label}`} style={{ height }}>
      <ResponsiveContainer>
        <LineChart data={data} margin={{ left: -8, right: 12 }}>
          <CartesianGrid vertical={false} stroke="#dfe7f0" />
          <XAxis dataKey={xKey} tick={AXIS} />
          <YAxis allowDecimals={false} tick={AXIS} />
          <Tooltip />
          <Line type="monotone" dataKey={yKey} name={label} stroke={TEAL} strokeWidth={2.5} dot={{ r: 4, fill: NAVY }} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export const chartColors = { NAVY, TEAL, AMBER, RED, GREY };
