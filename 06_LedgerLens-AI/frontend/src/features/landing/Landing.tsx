import { ArrowRight } from "lucide-react";
import { useEffect } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../../app/Auth";
import { AgentEcosystem } from "./AgentEcosystem";
import { ScrollControls } from "../../components/ScrollControls";
import { Divider } from "./Divider";
import { Features } from "./Features";
import { FinalCta } from "./FinalCta";
import { Footer } from "./Footer";
import { LensLedger } from "../../components/LensLedger";
import { Navbar } from "./Navbar";
import { ProductPreview } from "./ProductPreview";
import { Stats } from "./Stats";
import { Trust } from "./Trust";
import { Workflow } from "./Workflow";

const ticker = [
  "TXN-008 · ₹35,400.00 · unmatched debit · no invoice", "INV-101 · overpaid by ₹1,18,000.00", "INV-102 · duplicate candidate · same day",
  "INV-103 · partial · ₹59,000.00 outstanding", "INV-106 · GST differs by ₹1,000.00", "INV-107 · unpaid · ₹29,500.00",
];

export function Landing() {
  const { user } = useAuth();
  // After a refresh, always start at the hero: no restored scroll position, no leftover #section.
  useEffect(() => {
    if ("scrollRestoration" in history) history.scrollRestoration = "manual";
    if (window.location.hash) history.replaceState(null, "", window.location.pathname);
    window.scrollTo({ top: 0, left: 0, behavior: "instant" });
  }, []);
  const cta = user ? { to: "/overview", text: "Open dashboard" } : { to: "/login", text: "Open the app" };
  return (
    <div id="top" className="paper min-h-full text-ink">
      <Navbar />
      <main>
        <section aria-label="Introduction">
        <div aria-label="Sample findings" className="overflow-hidden border-b border-line bg-white py-2.5">
          <div className="marquee">{[...ticker, ...ticker].map((t, i) => <span key={i} className="mx-6 whitespace-nowrap font-mono text-[13px] text-navy"><span className="mr-3 text-teal">◆</span>{t}</span>)}</div>
        </div>
        <div className="mx-auto grid max-w-7xl items-center gap-10 px-4 pb-5 sm:px-6 lg:grid-cols-[1fr_1.05fr]" style={{ paddingTop: "clamp(1rem, 5vh, 4rem)" }}>
          <div>
            <p className="rise mb-3 inline-flex items-center gap-2 rounded-full border border-teal/40 bg-white px-3 py-1 text-xs font-semibold text-teal-text"><span className="h-1.5 w-1.5 rounded-full bg-teal" />Synthetic dataset · runs locally, no login</p>
            <h1 className="rise font-display font-semibold leading-[1.04] text-navy" style={{ ["--d" as string]: 1, fontSize: "clamp(2.1rem, 2.4vw + 3.6vh, 4.25rem)" }}>Financial clarity. Intelligent audits. <span className="text-teal-text">Complete control.</span></h1>
            <p className="rise max-w-xl text-lg text-ink-2" style={{ marginTop: "clamp(0.75rem, 2.5vh, 1.5rem)", ["--d" as string]: 2 }}>Turn financial documents into audit-ready intelligence. Reconcile transactions, detect discrepancies and investigate exceptions through deterministic financial controls and evidence-backed AI.</p>
            <div className="rise flex flex-wrap gap-3" style={{ ["--d" as string]: 3, marginTop: "clamp(1rem, 3.5vh, 2rem)" }}>
              <Link to={cta.to} className="card-lift inline-flex items-center gap-2 rounded-xl bg-teal px-6 py-3.5 font-semibold text-navy shadow-[0_8px_20px_-8px_rgba(0,168,143,0.8)] hover:bg-[#00bfa3]">{cta.text}<ArrowRight size={18} aria-hidden /></Link>
              <a href="#how" className="inline-flex items-center rounded-xl border border-line bg-white px-6 py-3.5 font-medium text-navy hover:bg-surface-2">See how it works</a>
            </div>
            <p className="rise mt-6 text-sm text-ink-2" style={{ ["--d" as string]: 4 }}>By <span className="font-semibold text-navy">Saffronyx.in</span> · Designing Intelligent Systems That Last.</p>
          </div>
          <div className="rise lg:pl-4" style={{ ["--d" as string]: 3 }}><LensLedger /></div>
        </div>
        <Stats />
        </section>
        <Divider />
        <Features />
        <AgentEcosystem />
        <Workflow />
        <Divider />
        <ProductPreview />
        <Trust />
        <FinalCta />
      </main>
      <Footer />
      <ScrollControls />
    </div>
  );
}
