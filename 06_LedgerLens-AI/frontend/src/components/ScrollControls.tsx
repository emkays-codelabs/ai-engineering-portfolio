import { ChevronDown, ChevronUp, House } from "lucide-react";

const btn = "flex h-11 w-11 items-center justify-center rounded-full border border-line bg-white/95 text-navy shadow-md backdrop-blur transition hover:-translate-y-0.5 hover:border-teal hover:text-teal-text";

// Floating page-scroll controls: up one screen, down one screen, back to the top.
export function ScrollControls() {
  const by = (dir: 1 | -1) => window.scrollBy({ top: dir * Math.round(window.innerHeight * 0.85), behavior: "smooth" });
  return (
    <div className="fixed bottom-5 right-5 z-40 flex flex-col gap-2" role="group" aria-label="Page scroll controls">
      <button className={btn} aria-label="Scroll up" title="Scroll up" onClick={() => by(-1)}><ChevronUp size={20} /></button>
      <button className={btn} aria-label="Back to top (home)" title="Home" onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}><House size={18} /></button>
      <button className={btn} aria-label="Scroll down" title="Scroll down" onClick={() => by(1)}><ChevronDown size={20} /></button>
    </div>
  );
}
