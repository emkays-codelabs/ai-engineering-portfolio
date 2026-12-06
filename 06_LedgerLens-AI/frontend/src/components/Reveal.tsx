import type { ReactNode } from "react";
import { useInView } from "../lib/useInView";

export function Reveal({ children, delay = 0, className = "", as: Tag = "div" }: { children: ReactNode; delay?: number; className?: string; as?: "div" | "li" | "article" | "section" }) {
  const { ref, inView } = useInView<HTMLElement>(0.15);
  return (
    <Tag ref={ref as never} className={`reveal ${inView ? "in" : ""} ${className}`} style={{ ["--d" as string]: delay }}>
      {children}
    </Tag>
  );
}
