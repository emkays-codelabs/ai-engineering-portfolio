import { AlertTriangle, CheckCircle2, CircleDashed, Info, OctagonX } from "lucide-react";
import type { ReactNode } from "react";
import type { Severity } from "../../types";

type Tone = "success" | "warning" | "danger" | "info" | "neutral";

const tones: Record<Tone, { cls: string; icon: ReactNode }> = {
  success: { cls: "bg-green-50 text-ok border-green-200", icon: <CheckCircle2 size={13} aria-hidden /> },
  warning: { cls: "bg-amber-50 text-warn border-amber-200", icon: <AlertTriangle size={13} aria-hidden /> },
  danger: { cls: "bg-red-50 text-bad border-red-200", icon: <OctagonX size={13} aria-hidden /> },
  info: { cls: "bg-blue-50 text-info border-blue-200", icon: <Info size={13} aria-hidden /> },
  neutral: { cls: "bg-slate-100 text-ink-2 border-slate-200", icon: <CircleDashed size={13} aria-hidden /> },
};

export function StatusBadge({ tone, children }: { tone: Tone; children: ReactNode }) {
  const t = tones[tone];
  return (
    <span className={`inline-flex items-center gap-1 whitespace-nowrap rounded-full border px-2 py-0.5 text-xs font-medium ${t.cls}`}>
      {t.icon}
      {children}
    </span>
  );
}

export function SeverityBadge({ severity }: { severity: Severity }) {
  const tone: Tone = severity === "HIGH" ? "danger" : severity === "MEDIUM" ? "warning" : "info";
  return <StatusBadge tone={tone}>{severity === "HIGH" ? "High" : severity === "MEDIUM" ? "Medium" : "Low"}</StatusBadge>;
}
