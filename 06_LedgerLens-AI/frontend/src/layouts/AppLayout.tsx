import { Bell, ChevronRight, LogOut, FileSearch, FileText, FlaskConical, LayoutDashboard, Menu, PlayCircle, Receipt, ScanSearch, Scale, Settings, ShieldAlert, UserCheck, X, BarChart3, Activity } from "lucide-react";
import { Suspense, useEffect, useRef, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../app/Auth";
import { Toaster } from "../components/ui/Toaster";
import { ScrollControls } from "../components/ScrollControls";
import { useData } from "../app/LiveData";
import { NextAction, PrevNext, Stepper } from "./WorkflowGuide";

export const nav = [
  { to: "/overview", label: "Dashboard", icon: LayoutDashboard },
  { to: "/documents", label: "Upload & Documents", icon: FileText },
  { to: "/audit-runs", label: "Audit Runs", icon: PlayCircle },
  { to: "/reconciliation", label: "Reconciliation", icon: Scale },
  { to: "/anomalies", label: "Anomalies", icon: ScanSearch },
  { to: "/tax-intelligence", label: "Tax Intelligence", icon: Receipt },
  { to: "/audit-findings", label: "Audit Findings", icon: ShieldAlert },
  { to: "/human-review", label: "Human Review", icon: UserCheck },
  { to: "/reports", label: "Reports", icon: BarChart3 },
  { to: "/metrics", label: "Metrics & Observability", icon: Activity },
  { to: "/settings", label: "Settings", icon: Settings },
];

// The menu follows the order of the workflow: put documents in, start the run, read the analysis,
// decide, report.
const groups: { title: string; items: string[] }[] = [
  { title: "Overview", items: ["/overview"] },
  { title: "1 · Ingest", items: ["/documents", "/audit-runs"] },
  { title: "2 · Analyse", items: ["/reconciliation", "/anomalies", "/tax-intelligence"] },
  { title: "3 · Review", items: ["/audit-findings", "/human-review"] },
  { title: "4 · Report", items: ["/reports"] },
  { title: "System", items: ["/metrics", "/settings"] },
];

function Sidebar({ onNavigate }: { onNavigate?: () => void }) {
  const { reviewItems } = useData();
  const pending = reviewItems.length;
  return (
    <nav aria-label="Main" className="flex h-full flex-col bg-white">
      <div className="border-b border-line bg-gradient-to-b from-teal/10 to-transparent px-5 py-2">
        <Link to="/" aria-label="LedgerLens AI home"><img src="/logo/ledgerlens-logo.png" alt="LedgerLens AI" className="h-12 w-auto" /></Link>
      </div>
      <div className="flex-1 space-y-2 overflow-y-auto px-3 py-2">
        {groups.map((g) => (
          <div key={g.title}>
            <h2 className="mb-1 border-b border-teal/30 px-3 pb-0.5 font-display text-sm font-semibold text-teal-text">{g.title}</h2>
            <ul className="space-y-0.5">
              {g.items.map((to) => {
                const item = nav.find((n) => n.to === to)!;
                const Icon = item.icon;
                return (
                  <li key={to}>
                    <NavLink
                      to={to}
                      onClick={onNavigate}
                      className={({ isActive }) =>
                        `group relative flex items-center gap-3 rounded-lg px-2.5 py-1 text-sm transition-colors ${
                          isActive ? "bg-teal/12 font-semibold text-navy shadow-[inset_0_0_0_1px_rgba(0,168,143,0.25)]" : "font-medium text-ink-2 hover:bg-surface-2 hover:text-navy"
                        }`
                      }
                    >
                      {({ isActive }) => (
                        <>
                          {isActive && <span className="absolute -left-3 top-2 bottom-2 w-1 rounded-r-full bg-teal" aria-hidden />}
                          <span className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-md transition-colors ${isActive ? "bg-teal text-white" : "bg-surface-2 text-ink-2 group-hover:bg-white group-hover:text-teal-text"}`}>
                            <Icon size={16} aria-hidden />
                          </span>
                          <span className="flex-1">{item.label}</span>
                          {to === "/human-review" && pending > 0 && (
                            <span className="rounded-full bg-bad px-1.5 py-0.5 text-[10px] font-semibold leading-none text-white" aria-label={`${pending} pending`}>{pending}</span>
                          )}
                        </>
                      )}
                    </NavLink>
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
      </div>
      <div className="m-3 rounded-xl border border-line bg-gradient-to-br from-teal/10 to-white p-3 text-xs text-ink-2">
        <p className="flex items-center gap-1.5 font-semibold text-navy"><span className="h-1.5 w-1.5 rounded-full bg-ok" aria-hidden />Local workspace</p>
        <p className="mt-1">No payments are ever made.</p>
        <p className="mt-2 border-t border-line pt-2 font-medium text-navy">By Saffronyx.in</p>
      </div>
    </nav>
  );
}

export function AppLayout() {
  const [open, setOpen] = useState(false);
  const [bell, setBell] = useState(false);
  const { pathname } = useLocation();
  const { reviewItems, phase, error, refresh } = useData();
  const current = nav.find((n) => pathname.startsWith(n.to));
  const { user, signOut } = useAuth();
  const go = useNavigate();
  const pending = reviewItems.length;
  const bellRef = useRef<HTMLDivElement>(null);
  // Escape or a click outside closes the notifications menu.
  useEffect(() => {
    if (!bell) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setBell(false);
    const onDown = (e: MouseEvent) => { if (!bellRef.current?.contains(e.target as Node)) setBell(false); };
    window.addEventListener("keydown", onKey);
    window.addEventListener("mousedown", onDown);
    return () => { window.removeEventListener("keydown", onKey); window.removeEventListener("mousedown", onDown); };
  }, [bell]);

  return (
    <div className="paper-dots min-h-full">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:rounded focus:bg-white focus:p-2">Skip to content</a>
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-60 border-r border-line lg:block"><Sidebar /></aside>
      {open && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <div className="absolute inset-0 bg-slate-500/30" onClick={() => setOpen(false)} />
          <aside className="absolute inset-y-0 left-0 w-64 shadow-xl">
            <button className="absolute right-2 top-3 rounded p-1" aria-label="Close menu" onClick={() => setOpen(false)}><X size={18} /></button>
            <Sidebar onNavigate={() => setOpen(false)} />
          </aside>
        </div>
      )}
      <div className="lg:pl-60">
        <header className="sticky top-0 z-20 border-b border-line bg-white/95 backdrop-blur">
          <div className="flex h-14 items-center gap-3 px-4 lg:px-8">
            <button className="rounded p-1.5 hover:bg-surface-2 lg:hidden" aria-label="Open menu" onClick={() => setOpen(true)}><Menu size={20} /></button>
            <nav aria-label="Breadcrumb" className="flex items-center gap-1 text-sm text-ink-2">
              <span>LedgerLens</span><ChevronRight size={14} aria-hidden />
              <span className="font-medium text-navy">{current?.label ?? "Dashboard"}</span>
            </nav>
            <span className="ml-2 hidden items-center gap-1 rounded-full border border-line bg-surface-2 px-2.5 py-0.5 text-xs text-ink-2 sm:inline-flex">Data: live from the local API</span>
            <div className="ml-auto flex items-center gap-2">
              <span className="inline-flex items-center gap-1 rounded-full border border-teal/40 bg-white px-2.5 py-0.5 text-xs font-semibold text-teal-text"><FlaskConical size={13} aria-hidden />LIVE API</span>
              <div className="relative" ref={bellRef}>
                <button className="relative rounded p-2 hover:bg-surface-2" aria-expanded={bell} aria-haspopup="true" aria-label={`Notifications, ${pending} pending reviews`} onClick={() => setBell((b) => !b)}>
                  <Bell size={18} />
                  {pending > 0 && <span className="absolute right-0.5 top-0.5 rounded-full bg-bad px-1 text-[10px] font-semibold text-white">{pending}</span>}
                </button>
                {bell && (
                  <div className="absolute right-0 mt-2 w-72 rounded-xl border border-line bg-white p-3 text-sm shadow-lg">
                    <p className="font-medium text-navy">Notifications</p>
                    <p className="mt-1 text-ink-2">{pending} items wait for a human decision.</p>
                    <NavLink to="/human-review" onClick={() => setBell(false)} className="mt-2 inline-flex items-center gap-1 text-teal-text hover:underline"><FileSearch size={14} />Open human review</NavLink>
                  </div>
                )}
              </div>
              <div className="flex items-center gap-2 rounded-full border border-line py-1 pl-1 pr-3">
                <span className="flex h-7 w-7 items-center justify-center rounded-full bg-teal/20 text-xs font-semibold text-teal-text">{(user ?? "DU").slice(0, 2).toUpperCase()}</span>
                <span className="hidden text-sm text-navy sm:inline">{user}</span>
              </div>
              <button className="rounded p-2 text-ink-2 hover:bg-surface-2" aria-label="Change reviewer" title="Change reviewer" onClick={() => { signOut(); go("/"); }}><LogOut size={18} /></button>
            </div>
          </div>
        </header>
        <main id="main" className="mx-auto max-w-[1400px] px-4 py-4 lg:px-8">
          {phase === "loading" && <p role="status" className="py-16 text-center text-ink-2">Loading from the API…</p>}
          {phase === "error" && (
            <div role="alert" className="mx-auto max-w-lg rounded-xl border border-red-200 bg-red-50 p-6 text-center text-bad">
              <p className="font-semibold">The API could not be reached or returned an error.</p>
              <p className="mt-1 text-sm">{error}</p>
              <button className="mt-4 rounded-lg border border-red-300 bg-white px-4 py-2 text-sm font-medium" onClick={() => void refresh()}>Try again</button>
            </div>
          )}
          {phase === "ready" && <><Stepper pathname={pathname} /><NextAction pathname={pathname} /><div key={pathname} className="page-enter"><Suspense fallback={<p role="status" className="p-8 text-sm text-ink-2">Loading…</p>}><Outlet /></Suspense></div><PrevNext pathname={pathname} /></>}
        </main>
        <footer className="border-t border-line px-4 py-4 text-xs text-ink-2 lg:px-8">
          LedgerLens AI — Autonomous Financial Intelligence &amp; Audit Platform · By Saffronyx.in · Findings are evidence-backed; a person approves what matters; no payment is ever initiated.
        </footer>
      </div>
      <Toaster />
      <ScrollControls />
    </div>
  );
}
