import { formatInr } from "../../lib/format";
import type { Money } from "../../types";

export function Amount({ value, direction, strong }: { value: Money; direction?: "DR" | "CR"; strong?: boolean }) {
  return (
    <span className={`tnum whitespace-nowrap ${strong ? "font-semibold text-navy" : ""}`}>
      {formatInr(value)}
      {direction && <span className="ml-1 text-xs text-ink-2">{direction === "DR" ? "Debit" : "Credit"}</span>}
    </span>
  );
}

export const Mono = ({ children }: { children: React.ReactNode }) => (
  <span className="font-mono text-[13px]">{children}</span>
);
