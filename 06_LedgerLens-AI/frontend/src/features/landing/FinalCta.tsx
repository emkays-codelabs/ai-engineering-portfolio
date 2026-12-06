import { ArrowRight } from "lucide-react";
import { Link } from "react-router-dom";
import { useAuth } from "../../app/Auth";
import { Reveal } from "../../components/Reveal";

export function FinalCta() {
  const { user } = useAuth();
  return (
    <section className="relative overflow-hidden bg-gradient-to-br from-[#0b1f3a] via-[#123b63] to-[#0f4a6e]">
      <div className="pointer-events-none absolute -right-24 -top-24 h-96 w-96 rounded-full bg-teal/20 blur-3xl" aria-hidden />
      <svg className="pointer-events-none absolute inset-0 h-full w-full opacity-[0.06]" aria-hidden><defs><pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M40 0H0V40" fill="none" stroke="#fff" /></pattern></defs><rect width="100%" height="100%" fill="url(#grid)" /></svg>
      <Reveal className="relative mx-auto max-w-4xl px-4 py-24 text-center">
        <h2 className="font-display text-4xl font-semibold leading-tight text-white sm:text-6xl">Make every financial decision traceable.</h2>
        <p className="mx-auto mt-5 max-w-2xl text-lg text-slate-200">Bring documents, reconciliation, exception intelligence and audit evidence into one connected workflow.</p>
        <Link to={user ? "/overview" : "/login"} className="mt-9 inline-flex items-center gap-2 rounded-xl bg-teal px-8 py-4 text-lg font-semibold text-navy shadow-[0_12px_30px_-10px_rgba(0,168,143,0.9)] transition hover:-translate-y-0.5 hover:bg-[#00bfa3]">Explore the Demo<ArrowRight size={20} aria-hidden /></Link>
      </Reveal>
    </section>
  );
}
