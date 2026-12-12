import { Menu, X } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../../app/Auth";

export const sections = [
  { id: "top", label: "Home" },
  { id: "features", label: "Features" },
  { id: "agents", label: "Agents" },
  { id: "how", label: "How It Works" },
  { id: "preview", label: "Platform Preview" },
];

export function Navbar() {
  const { user } = useAuth();
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState("");
  useEffect(() => {
    // "Home" is active near the top; the other sections are tracked with an observer.
    const els = sections.filter((s) => s.id !== "top").map((s) => document.getElementById(s.id)).filter(Boolean) as HTMLElement[];
    let section = "";
    const sync = () => setActive(window.scrollY < 240 ? "top" : section);
    const io = new IntersectionObserver((entries) => { entries.forEach((e) => e.isIntersecting && (section = e.target.id)); sync(); }, { rootMargin: "-40% 0px -55% 0px" });
    els.forEach((el) => io.observe(el));
    window.addEventListener("scroll", sync, { passive: true });
    sync();
    return () => { io.disconnect(); window.removeEventListener("scroll", sync); };
  }, []);
  const cta = user ? { to: "/overview", text: "Dashboard" } : { to: "/login", text: "Open app" };
  return (
    <header className="sticky top-0 z-30 border-b border-line/80 bg-white/80 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-2 sm:px-6">
        <a href="#top" aria-label="LedgerLens AI, top of page"><img src="/logo/ledgerlens-logo.png" alt="LedgerLens AI" className="w-auto" style={{ height: "clamp(4.5rem, 14vh, 7.5rem)" }} /></a>
        <nav aria-label="Primary" className="hidden items-center gap-8 text-sm font-medium md:flex">
          {sections.map((s) => (
            <a key={s.id} href={`#${s.id}`} data-active={active === s.id} aria-current={active === s.id ? "true" : undefined} className="nav-link text-navy transition-colors hover:text-teal-text">{s.label}</a>
          ))}
          <Link to={cta.to} className="rounded-xl bg-teal px-5 py-2.5 font-semibold text-navy shadow-[0_8px_20px_-10px_rgba(0,168,143,0.9)] transition hover:-translate-y-0.5 hover:bg-[#00bfa3]">{cta.text}</Link>
        </nav>
        <button className="rounded-lg p-2 text-navy md:hidden" aria-label={open ? "Close menu" : "Open menu"} aria-expanded={open} onClick={() => setOpen((o) => !o)}>{open ? <X size={24} /> : <Menu size={24} />}</button>
      </div>
      <div className={`grid overflow-hidden transition-all duration-300 md:hidden ${open ? "grid-rows-[1fr] border-t border-line" : "grid-rows-[0fr]"}`}>
        <nav aria-label="Mobile" className="min-h-0">
          <ul className="space-y-1 px-4 py-3">
            {sections.map((s) => <li key={s.id}><a href={`#${s.id}`} onClick={() => setOpen(false)} className={`block rounded-lg px-3 py-2.5 font-medium ${active === s.id ? "bg-teal/12 text-navy" : "text-navy hover:bg-surface-2"}`}>{s.label}</a></li>)}
            <li><Link to={cta.to} className="mt-2 block rounded-xl bg-teal px-3 py-3 text-center font-semibold text-navy">{cta.text}</Link></li>
          </ul>
        </nav>
      </div>
    </header>
  );
}
