// Original animated SVG: documents -> platform -> matching -> exceptions -> findings -> verified report.
export function HeroFlow() {
  return (
    <svg viewBox="0 0 620 540" role="img" aria-label="Animated illustration: statements and invoices enter LedgerLens, transactions are matched to invoices, exceptions are flagged, findings are generated and a verified report is produced" className="h-auto w-full">
      <defs>
        <linearGradient id="g-core" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#123b63" /><stop offset="1" stopColor="#0b1f3a" /></linearGradient>
        <linearGradient id="g-teal" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stopColor="#00a88f" stopOpacity=".25" /><stop offset="1" stopColor="#00a88f" /></linearGradient>
        <filter id="soft" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="10" stdDeviation="10" floodColor="#123b63" floodOpacity=".18" /></filter>
        <marker id="arr" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto"><path d="M0 0L8 4L0 8z" fill="#00a88f" /></marker>
      </defs>
      <circle cx="310" cy="270" r="250" fill="#e8f6f3" opacity=".7" />
      <circle cx="310" cy="270" r="190" fill="none" stroke="#dfe7f0" strokeDasharray="3 8" />

      {/* documents */}
      <g className="floaty" style={{ ["--d" as string]: 0 }} filter="url(#soft)">
        <rect x="18" y="44" width="116" height="84" rx="10" fill="#fff" stroke="#dfe7f0" />
        <text x="30" y="66" fontSize="10" fontWeight="700" fill="#0b1f3a">BANK STATEMENT</text>
        {[80, 92, 104, 116].map((y, i) => <rect key={y} x="30" y={y} width={i % 2 ? 60 : 84} height="5" rx="2.5" fill="#dfe7f0" />)}
      </g>
      <g className="floaty" style={{ ["--d" as string]: 1 }} filter="url(#soft)">
        <rect x="18" y="150" width="116" height="84" rx="10" fill="#fff" stroke="#dfe7f0" />
        <text x="30" y="172" fontSize="10" fontWeight="700" fill="#0b1f3a">VENDOR INVOICES</text>
        {[186, 198, 210, 222].map((y, i) => <rect key={y} x="30" y={y} width={i % 2 ? 70 : 50} height="5" rx="2.5" fill="#dfe7f0" />)}
      </g>
      <path d="M134 86 C170 86 170 150 206 150" fill="none" stroke="#00a88f" strokeWidth="2.5" className="flow" markerEnd="url(#arr)" />
      <path d="M134 192 C170 192 170 160 206 160" fill="none" stroke="#00a88f" strokeWidth="2.5" className="flow" markerEnd="url(#arr)" />

      {/* platform core */}
      <g filter="url(#soft)">
        <rect x="208" y="104" width="130" height="100" rx="16" fill="url(#g-core)" />
        <circle cx="262" cy="148" r="22" fill="none" stroke="#00a88f" strokeWidth="4" />
        <line x1="278" y1="164" x2="294" y2="180" stroke="#00a88f" strokeWidth="5" strokeLinecap="round" />
        <path d="M253 148l7 7 11-13" fill="none" stroke="#fff" strokeWidth="3.5" strokeLinecap="round" strokeLinejoin="round" />
        <text x="273" y="124" textAnchor="middle" fontSize="10" fontWeight="700" fill="#fff" opacity=".9">LEDGERLENS</text>
      </g>
      <circle cx="338" cy="104" r="6" fill="#00a88f"><animate attributeName="opacity" values="1;.3;1" dur="1.8s" repeatCount="indefinite" /></circle>

      {/* matching */}
      <path d="M338 154 H420" fill="none" stroke="#00a88f" strokeWidth="2.5" className="flow" markerEnd="url(#arr)" />
      <text x="500" y="66" textAnchor="middle" fontSize="10" fontWeight="700" fill="#566579">INVOICES</text>
      <text x="586" y="66" textAnchor="middle" fontSize="10" fontWeight="700" fill="#566579">PAYMENTS</text>
      {[92, 142, 192].map((y, i) => (
        <g key={y}>
          <rect x="426" y={y - 16} width="70" height="32" rx="8" fill="#fff" stroke="#dfe7f0" filter="url(#soft)" />
          <text x="461" y={y + 4} textAnchor="middle" fontSize="10" fontWeight="600" fill="#0b1f3a">INV-10{i + 1}</text>
          <rect x="530" y={y - 16} width="70" height="32" rx="8" fill="#fff" stroke="#dfe7f0" filter="url(#soft)" />
          <text x="565" y={y + 4} textAnchor="middle" fontSize="10" fontWeight="600" fill="#0b1f3a">TXN-0{i + 1}</text>
        </g>
      ))}
      <path d="M496 92 H530" stroke="#00a88f" strokeWidth="2.5" className="flow" />
      <path d="M496 142 H530" stroke="#00a88f" strokeWidth="2.5" className="flow" />
      <path d="M496 192 C510 192 516 142 530 142" stroke="#d97706" strokeWidth="2.5" fill="none" className="flow" />

      {/* anomaly */}
      <path d="M565 220 C565 270 420 250 390 316" fill="none" stroke="#d97706" strokeWidth="2.5" className="flow" markerEnd="url(#arr)" />
      <g transform="translate(60 330)" className="floaty" style={{ ["--d" as string]: 2 }}>
        <rect x="0" y="0" width="150" height="110" rx="14" fill="#fff" stroke="#dfe7f0" filter="url(#soft)" />
        <text x="14" y="24" fontSize="10" fontWeight="700" fill="#566579">EXCEPTIONS DETECTED</text>
        <circle cx="34" cy="66" r="8" fill="#dc2626" /><circle cx="34" cy="66" r="6" fill="none" stroke="#dc2626" className="pulse-ring" />
        <circle cx="78" cy="66" r="8" fill="#d97706" /><circle cx="78" cy="66" r="6" fill="none" stroke="#d97706" className="pulse-ring" style={{ animationDelay: ".6s" }} />
        <circle cx="122" cy="66" r="8" fill="#d97706" /><circle cx="122" cy="66" r="6" fill="none" stroke="#d97706" className="pulse-ring" style={{ animationDelay: "1.2s" }} />
        <text x="14" y="98" fontSize="11" fontWeight="700" fill="#0b1f3a">8 findings · 4 high</text>
      </g>

      {/* findings */}
      <path d="M210 386 H262" fill="none" stroke="#00a88f" strokeWidth="2.5" className="flow" markerEnd="url(#arr)" />
      <g transform="translate(264 330)" filter="url(#soft)">
        <rect width="150" height="110" rx="14" fill="#fff" stroke="#dfe7f0" />
        <text x="14" y="24" fontSize="10" fontWeight="700" fill="#566579">AUDIT FINDINGS</text>
        {["Overpayment", "Duplicate candidate", "Tax mismatch"].map((t, i) => (
          <g key={t}><rect x="14" y={38 + i * 22} width="8" height="8" rx="2" fill={i === 2 ? "#d97706" : "#dc2626"} /><text x="30" y={46 + i * 22} fontSize="10" fill="#0b1f3a">{t}</text><rect x="104" y={39 + i * 22} width="32" height="6" rx="3" fill="url(#g-teal)" /></g>
        ))}
      </g>

      {/* verified report */}
      <path d="M414 386 H462" fill="none" stroke="#00a88f" strokeWidth="2.5" className="flow" markerEnd="url(#arr)" />
      <g transform="translate(464 318)" className="floaty" style={{ ["--d" as string]: 3 }} filter="url(#soft)">
        <rect width="132" height="136" rx="14" fill="#fff" stroke="#00a88f" strokeWidth="2" />
        <text x="14" y="26" fontSize="10" fontWeight="700" fill="#0b1f3a">AUDIT REPORT</text>
        {[40, 54, 68].map((y) => <rect key={y} x="14" y={y} width="104" height="5" rx="2.5" fill="#dfe7f0" />)}
        <circle cx="66" cy="104" r="20" fill="#e8f6f3" stroke="#00a88f" strokeWidth="2.5" />
        <path d="M56 104l8 8 14-16" fill="none" stroke="#007a68" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" />
      </g>
      <text x="530" y="480" textAnchor="middle" fontSize="11" fontWeight="700" fill="#007a68">Verified · human reviewed</text>
    </svg>
  );
}
