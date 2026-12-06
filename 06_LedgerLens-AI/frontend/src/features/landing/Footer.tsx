import { Link } from "react-router-dom";

const col = "mt-4 space-y-2.5 text-sm";
const link = "text-slate-300 transition-colors hover:text-teal";

export function Footer() {
  return (
    <footer className="border-t border-white/10 bg-[#0b1f3a] text-slate-300">
      <div className="mx-auto grid max-w-7xl gap-12 px-6 py-16 lg:grid-cols-[1.5fr_1fr_1fr_1fr]">
        <div>
          <img src="/logo/ledgerlens-logo-dark.png" alt="LedgerLens AI" className="h-32 w-auto sm:h-40" />
          <p className="mt-5 max-w-sm font-medium text-white">Autonomous Financial Intelligence &amp; Audit Platform</p>
          <p className="mt-2 text-sm">By Saffronyx.in</p>
          <p className="text-sm italic text-slate-400">Designing Intelligent Systems That Last.</p>
        </div>
        <nav aria-label="Product"><h2 className="text-sm font-semibold uppercase tracking-widest text-white">Product</h2>
          <ul className={col}>{[["Home", "#top"], ["Features", "#features"], ["Agents", "#agents"], ["How It Works", "#how"], ["Platform Preview", "#preview"]].map(([t, h]) => <li key={t}><a className={link} href={h}>{t}</a></li>)}<li><Link className={link} to="/login">Sign In</Link></li></ul></nav>
        <nav aria-label="Platform"><h2 className="text-sm font-semibold uppercase tracking-widest text-white">Platform</h2>
          <ul className={col}>{[["Document Intelligence", "#document-intelligence"], ["Reconciliation", "#reconciliation"], ["Anomaly Detection", "#anomaly-detection"], ["Tax Intelligence", "#tax-intelligence"], ["Audit Reporting", "#evidence"]].map(([t, h]) => <li key={t}><a className={link} href={h}>{t}</a></li>)}</ul></nav>
        <nav aria-label="Company"><h2 className="text-sm font-semibold uppercase tracking-widest text-white">Company</h2>
          <ul className={col}><li><a className={link} href="https://saffronyx.in" target="_blank" rel="noreferrer">Saffronyx.in</a></li><li><a className={link} href="#trust">Financial integrity</a></li></ul></nav>
      </div>
      <div className="border-t border-white/10">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-6 py-5 text-xs text-slate-400">
          <p>© 2026 Saffronyx.in · LedgerLens AI</p>
          <p className="max-w-xl">Prototype with synthetic demo data, for education only. Not a production financial or tax system. No payment, refund or ledger change is ever made.</p>
        </div>
      </div>
    </footer>
  );
}
