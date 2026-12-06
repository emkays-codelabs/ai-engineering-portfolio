import { useState } from "react";
import { Reveal } from "../../components/Reveal";

const agents = [
  { id: "DOCUVISION", role: "Document intelligence", x: 400, y: 70 },
  { id: "RECONEX", role: "Financial reconciliation", x: 640, y: 215 },
  { id: "SENTRIX", role: "Fraud and anomaly detection", x: 560, y: 450 },
  { id: "TAXORA", role: "Tax intelligence", x: 240, y: 450 },
  { id: "AUDITRA", role: "Audit review", x: 160, y: 215 },
];

export function AgentEcosystem() {
  const [hover, setHover] = useState<string | null>(null);
  return (
    <section id="agents" className="mint scroll-mt-40 border-y border-line">
      <div className="mx-auto max-w-6xl px-4 py-24">
        <Reveal>
          <p className="text-sm font-semibold uppercase tracking-widest text-teal-text">Agents</p>
          <h2 className="mt-2 max-w-3xl font-display text-4xl font-semibold text-navy sm:text-5xl">Six logical agents. One orchestrated workflow.</h2>
          <p className="mt-3 max-w-2xl text-lg text-ink-2">NEXUS coordinates five specialists through a LangGraph workflow with durable checkpoints. Report generation is a service, not a seventh agent.</p>
        </Reveal>
        <Reveal className="mt-12 hidden md:block">
          <svg viewBox="0 0 800 520" role="img" aria-label="NEXUS at the centre connected to DOCUVISION, RECONEX, SENTRIX, TAXORA and AUDITRA" className="mx-auto h-auto w-full max-w-3xl">
            <defs><filter id="ag" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="8" stdDeviation="8" floodColor="#123b63" floodOpacity=".2" /></filter></defs>
            {agents.map((a) => (
              <line key={a.id} x1="400" y1="265" x2={a.x} y2={a.y} stroke={hover === a.id ? "#007a68" : "#00a88f"} strokeWidth={hover === a.id ? 4 : 2.5} className="flow" />
            ))}
            {agents.map((a, i) => (
              <circle key={a.id + "d"} r="5" fill="#00a88f"><animateMotion dur={`${3 + i * 0.4}s`} repeatCount="indefinite" path={`M400 265 L${a.x} ${a.y}`} /></circle>
            ))}
            <circle cx="400" cy="265" r="62" fill="#fff" stroke="#00a88f" strokeWidth="3" filter="url(#ag)" />
            <circle cx="400" cy="265" r="62" fill="none" stroke="#00a88f" className="pulse-ring" />
            <text x="400" y="262" textAnchor="middle" fontSize="18" fontWeight="800" fill="#0b1f3a">NEXUS</text>
            <text x="400" y="282" textAnchor="middle" fontSize="11" fill="#566579">Supervisor</text>
            {agents.map((a) => (
              <g key={a.id} tabIndex={0} onMouseEnter={() => setHover(a.id)} onMouseLeave={() => setHover(null)} onFocus={() => setHover(a.id)} onBlur={() => setHover(null)} style={{ cursor: "pointer" }}>
                <rect x={a.x - 82} y={a.y - 32} width="164" height="64" rx="16" fill="#fff" stroke={hover === a.id ? "#00a88f" : "#dfe7f0"} strokeWidth="2" filter="url(#ag)" />
                <text x={a.x} y={a.y - 4} textAnchor="middle" fontSize="15" fontWeight="800" fill="#0b1f3a">{a.id}</text>
                <text x={a.x} y={a.y + 16} textAnchor="middle" fontSize="11" fill="#566579">{a.role}</text>
              </g>
            ))}
          </svg>
        </Reveal>
        <ul className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {[{ id: "NEXUS", role: "Supervisor and orchestration" }, ...agents].map((a, i) => (
            <Reveal as="li" key={a.id} delay={i} className="card-lift rounded-2xl border border-white bg-white/90 p-5">
              <p className="flex items-center gap-2 font-mono text-sm font-bold text-navy"><span className="flex h-7 w-7 items-center justify-center rounded-full bg-teal/15 text-xs text-teal-text">{i + 1}</span>{a.id}</p>
              <p className="mt-1 text-sm text-ink-2">{a.role}</p>
            </Reveal>
          ))}
        </ul>
      </div>
    </section>
  );
}
