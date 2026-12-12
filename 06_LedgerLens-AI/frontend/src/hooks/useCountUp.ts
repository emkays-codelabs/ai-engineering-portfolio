import { useEffect, useState } from "react";

/** Animates a whole-number count from 0 to `target`. Counts only, never money. Honors reduced motion. */
export function useCountUp(target: number, ms = 700): number {
  const [shown, setShown] = useState(0);
  useEffect(() => {
    const reduce = typeof window.matchMedia === "function" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduce || !Number.isInteger(target) || typeof requestAnimationFrame !== "function") { setShown(target); return; }
    let raf = 0;
    const t0 = performance.now();
    const tick = (now: number) => {
      const p = Math.min(1, (now - t0) / ms);
      setShown(Math.round(target * (1 - (1 - p) ** 3)));
      if (p < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [target, ms]);
  return shown;
}
