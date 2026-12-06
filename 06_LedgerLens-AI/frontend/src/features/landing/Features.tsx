import type { ReactNode } from "react";
import { Reveal } from "../../components/Reveal";

const S = { fill: "none", strokeLinecap: "round" as const, strokeLinejoin: "round" as const };

function Doc() {
  return (
    <svg viewBox="0 0 360 220" className="h-auto w-full" role="img" aria-label="A document being scanned and fields extracted">
      <rect x="40" y="20" width="150" height="180" rx="12" fill="#fff" stroke="#dfe7f0" />
      {[50, 70, 90, 110, 130, 150].map((y, i) => <rect key={y} x="58" y={y} width={i % 3 === 1 ? 70 : 110} height="7" rx="3.5" fill="#dfe7f0" />)}
      <rect x="46" y="34" width="138" height="3" fill="#00a88f" className="scanline" opacity=".8" />
      {["Vendor", "Total ₹", "GST ₹", "Page 1"].map((t, i) => (<g key={t}><path d={`M190 ${52 + i * 36} H238`} stroke="#00a88f" strokeWidth="2" className="flow" /><rect x="240" y={38 + i * 36} width="90" height="28" rx="8" fill="#e8f6f3" stroke="#00a88f" /><text x="285" y={56 + i * 36} textAnchor="middle" fontSize="11" fontWeight="600" fill="#007a68">{t}</text></g>))}
    </svg>
  );
}
function Recon() {
  return (
    <svg viewBox="0 0 360 220" className="h-auto w-full" role="img" aria-label="Invoices matched to payments by lines">
      {[40, 100, 160].map((y, i) => (<g key={y}><rect x="30" y={y - 4} width="92" height="40" rx="10" fill="#fff" stroke="#dfe7f0" /><text x="76" y={y + 21} textAnchor="middle" fontSize="12" fontWeight="600" fill="#0b1f3a">INV-10{i + 1}</text><rect x="238" y={y - 4} width="92" height="40" rx="10" fill="#fff" stroke="#dfe7f0" /><text x="284" y={y + 21} textAnchor="middle" fontSize="12" fontWeight="600" fill="#0b1f3a">TXN-0{i + 1}</text><path d={`M122 ${y + 16} C180 ${y + 16} 180 ${y + 16} 238 ${y + 16}`} stroke="#00a88f" strokeWidth="2.5" className="flow" /></g>))}
      <circle cx="180" cy="116" r="22" fill="#e8f6f3" stroke="#00a88f" strokeWidth="2" /><path d="M170 116l7 7 13-14" {...S} stroke="#007a68" strokeWidth="3.5" />
      <text x="180" y="206" textAnchor="middle" fontSize="11" fill="#566579">vendor · reference · direction · date</text>
    </svg>
  );
}
function Anomaly() {
  const h = [60, 72, 58, 140, 66, 150, 62];
  return (
    <svg viewBox="0 0 360 220" className="h-auto w-full" role="img" aria-label="Bar chart with two spikes flagged as anomalies">
      <line x1="30" y1="190" x2="330" y2="190" stroke="#dfe7f0" />
      {h.map((v, i) => (<rect key={i} x={44 + i * 40} y={190 - v} width="26" height={v} rx="5" fill={v > 100 ? "#d97706" : "#123b63"} opacity={v > 100 ? 1 : 0.85} className="bar in" style={{ ["--d" as string]: i }} />))}
      {[3, 5].map((i) => (<g key={i}><circle cx={57 + i * 40} cy={190 - h[i] - 14} r="7" fill="#dc2626" /><circle cx={57 + i * 40} cy={190 - h[i] - 14} r="6" fill="none" stroke="#dc2626" className="pulse-ring" /></g>))}
      <text x="180" y="212" textAnchor="middle" fontSize="11" fill="#566579">candidates for review, not verdicts</text>
    </svg>
  );
}
function Tax() {
  return (
    <svg viewBox="0 0 360 220" className="h-auto w-full" role="img" aria-label="Invoice tax 9,000 versus booked tax 8,000, difference 1,000">
      <rect x="70" y="40" width="80" height="140" rx="8" fill="#123b63" className="bar in" /><rect x="210" y="75" width="80" height="105" rx="8" fill="#00a88f" className="bar in" style={{ ["--d" as string]: 2 }} />
      <path d="M300 40 V75" stroke="#d97706" strokeWidth="3" /><path d="M292 40h16M292 75h16" stroke="#d97706" strokeWidth="3" strokeLinecap="round" />
      <text x="110" y="30" textAnchor="middle" fontSize="12" fontWeight="700" fill="#0b1f3a">₹9,000 invoice</text><text x="250" y="66" textAnchor="middle" fontSize="12" fontWeight="700" fill="#0b1f3a">₹8,000 booked</text>
      <text x="320" y="62" fontSize="12" fontWeight="700" fill="#b45309">₹1,000</text>
      <line x1="40" y1="180" x2="330" y2="180" stroke="#dfe7f0" />
    </svg>
  );
}
function Evidence() {
  return (
    <svg viewBox="0 0 360 220" className="h-auto w-full" role="img" aria-label="A finding linked to its source transaction, invoice and document page">
      <rect x="120" y="76" width="120" height="68" rx="12" fill="#fff" stroke="#00a88f" strokeWidth="2" /><text x="180" y="104" textAnchor="middle" fontSize="12" fontWeight="700" fill="#0b1f3a">EXC-006</text><text x="180" y="124" textAnchor="middle" fontSize="11" fill="#566579">Unmatched debit</text>
      {[["TXN-008", 40, 24], ["INV-105", 40, 150], ["Statement · p.1", 232, 24], ["Invoices · p.4", 232, 150]].map(([t, x, y]) => (<g key={String(t)}><rect x={Number(x)} y={Number(y)} width="96" height="36" rx="9" fill="#e8f6f3" stroke="#bfe6df" /><text x={Number(x) + 48} y={Number(y) + 22} textAnchor="middle" fontSize="11" fontWeight="600" fill="#007a68">{t}</text><path d={`M${Number(x) < 100 ? Number(x) + 96 : Number(x)} ${Number(y) + 18} L${Number(x) < 100 ? 120 : 240} 110`} stroke="#00a88f" strokeWidth="2" className="flow" /></g>))}
    </svg>
  );
}
function Review() {
  return (
    <svg viewBox="0 0 360 220" className="h-auto w-full" role="img" aria-label="A reviewer approves or rejects an exception; no payment is made">
      <rect x="50" y="26" width="260" height="140" rx="14" fill="#fff" stroke="#dfe7f0" /><text x="70" y="54" fontSize="12" fontWeight="700" fill="#0b1f3a">Review exception EXC-003</text>
      <rect x="70" y="66" width="180" height="6" rx="3" fill="#dfe7f0" /><rect x="70" y="82" width="130" height="6" rx="3" fill="#dfe7f0" />
      <rect x="70" y="110" width="96" height="38" rx="10" fill="#00a88f" /><text x="118" y="134" textAnchor="middle" fontSize="12" fontWeight="700" fill="#0b1f3a">Approve</text>
      <rect x="178" y="110" width="86" height="38" rx="10" fill="#fff" stroke="#dc2626" /><text x="221" y="134" textAnchor="middle" fontSize="12" fontWeight="700" fill="#dc2626">Reject</text>
      <g className="floaty"><circle cx="300" cy="40" r="22" fill="#e8f6f3" stroke="#00a88f" strokeWidth="2" /><path d="M290 40l7 7 13-14" {...S} stroke="#007a68" strokeWidth="3.5" /></g>
      <text x="180" y="196" textAnchor="middle" fontSize="11" fill="#566579">recorded decision · no payment, no refund</text>
    </svg>
  );
}

const items: { id: string; n: string; title: string; text: string; visual: ReactNode }[] = [
  { id: "document-intelligence", n: "01", title: "Document Intelligence", text: "Reads bank statements and vendor invoices, validates totals and balances, and keeps the file and page for every value it extracts.", visual: <Doc /> },
  { id: "reconciliation", n: "02", title: "Deterministic Reconciliation", text: "Matches payments to invoices by vendor, reference, direction and date. Never on amount alone, and never decided by an AI.", visual: <Recon /> },
  { id: "anomaly-detection", n: "03", title: "Anomaly Detection", text: "Surfaces duplicate-payment candidates, overpayments, partial payments and unmatched debits, without presuming fraud.", visual: <Anomaly /> },
  { id: "tax-intelligence", n: "04", title: "Tax Intelligence", text: "Compares invoice GST with the accounting entry and reports the exact difference, down to the paisa.", visual: <Tax /> },
  { id: "evidence", n: "05", title: "Evidence-Backed Findings", text: "Every finding lists the transactions, invoices, file and page it came from, so a reviewer can verify it at the source.", visual: <Evidence /> },
  { id: "human-review", n: "06", title: "Human Review", text: "Material exceptions wait for a recorded human decision. The system never initiates a payment or a refund.", visual: <Review /> },
];

export function Features() {
  return (
    <section id="features" className="mx-auto max-w-6xl scroll-mt-40 px-4 py-24">
      <Reveal><p className="text-sm font-semibold uppercase tracking-widest text-teal-text">Features</p>
        <h2 className="mt-2 max-w-3xl font-display text-4xl font-semibold leading-tight text-navy sm:text-5xl">Deterministic where money is involved. Intelligent where it helps.</h2></Reveal>
      <div className="mt-16 space-y-20">
        {items.map((f, i) => (
          <Reveal key={f.id}>
            <article id={f.id} className={`grid scroll-mt-44 items-center gap-10 lg:grid-cols-2 ${i % 2 ? "lg:[&>div:first-child]:order-2" : ""}`}>
              <div className="rounded-3xl border border-line bg-white p-6 shadow-[0_24px_50px_-30px_rgba(18,59,99,0.35)] transition-transform duration-300 hover:-translate-y-1">{f.visual}</div>
              <div>
                <span className="font-display text-6xl font-semibold text-teal/30">{f.n}</span>
                <h3 className="font-display text-3xl font-semibold text-navy">{f.title}</h3>
                <p className="mt-3 max-w-md text-lg text-ink-2">{f.text}</p>
              </div>
            </article>
          </Reveal>
        ))}
      </div>
    </section>
  );
}
