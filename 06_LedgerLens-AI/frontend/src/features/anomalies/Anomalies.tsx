import { useState } from "react";
import { useData } from "../../app/LiveData";
import { SeverityBadge } from "../../components/ui/Badge";
import { Amount, Mono } from "../../components/ui/Amount";
import { Card, CardHeader, PageTitle } from "../../components/ui/Card";
import { DataTable, type Column } from "../../components/ui/DataTable";
import { Tabs } from "../../components/ui/Tabs";
import { label } from "../../lib/format";
import type { AuditException } from "../../types";

type Tab = "ALL" | "UNMATCHED_BANK_DEBIT" | "DUPLICATE_PAYMENT_CANDIDATE" | "OVERPAYMENT";

export function Anomalies() {
  const { exceptions } = useData();
  const [tab, setTab] = useState<Tab>("ALL");
  const list = exceptions.filter((e) => ["UNMATCHED_BANK_DEBIT", "DUPLICATE_PAYMENT_CANDIDATE", "OVERPAYMENT"].includes(e.type));
  const rows = list.filter((e) => tab === "ALL" || e.type === tab);
  const [selId, setSelId] = useState<string | null>(null);
  const sel = exceptions.find((e) => e.id === selId) ?? null;
  const cols: Column<AuditException>[] = [
    { key: "id", header: "ID", render: (e) => <Mono>{e.id}</Mono>, sortValue: (e) => e.id },
    { key: "t", header: "Type", render: (e) => label(e.type), sortValue: (e) => e.type },
    { key: "s", header: "Subject", render: (e) => <Mono>{e.subject}</Mono> },
    { key: "a", header: "Amount", render: (e) => <Amount value={e.amount} />, align: "right", sortValue: (e) => Number(e.amount) },
    { key: "sev", header: "Severity", render: (e) => <SeverityBadge severity={e.severity} />, sortValue: (e) => e.severity },
  ];
  const count = (t: string) => list.filter((e) => e.type === t).length;
  return (
    <>
      <PageTitle title="Anomalies" subtitle="Suspicious transactions, duplicate candidates and overpayments. A candidate is not a conclusion of fraud." guide={{ what: "Lists unmatched payments, duplicate-payment candidates and overpayments found by deterministic rules.", todo: "Use the tabs to filter, then select a row to read the finding, its sources and the recommended investigation.", next: "Decide on each one in Human Review." }} />
      <div className="grid gap-4 xl:grid-cols-[1fr_380px]">
        <Card>
          <div className="px-5"><Tabs tabs={[{ id: "ALL", label: "All", count: list.length }, { id: "UNMATCHED_BANK_DEBIT", label: "Suspicious / unmatched", count: count("UNMATCHED_BANK_DEBIT") }, { id: "DUPLICATE_PAYMENT_CANDIDATE", label: "Duplicate candidates", count: count("DUPLICATE_PAYMENT_CANDIDATE") }, { id: "OVERPAYMENT", label: "Overpayments", count: count("OVERPAYMENT") }]} value={tab} onChange={setTab} /></div>
          <DataTable columns={cols} rows={rows} rowKey={(e) => e.id} onRowClick={(e) => setSelId(e.id)} selectedKey={sel?.id} />
        </Card>
        <Card>
          <CardHeader title="Investigation details" />
          {sel ? (
            <div className="space-y-2 p-4 text-sm">
              <p className="flex items-center gap-2"><Mono>{sel.id}</Mono><SeverityBadge severity={sel.severity} /></p>
              <p className="font-medium text-navy">{label(sel.type)} — {sel.subject}</p>
              {sel.amountNote && <p className="text-ink-2">{sel.amountNote}</p>}
              <div><p className="text-xs font-medium text-ink-2">Deterministic finding</p><p>{sel.deterministicFinding || `${label(sel.type)}: ${sel.subject}.`}</p></div>
              {sel.flags.length > 0 && <div className="flex flex-wrap gap-1">{sel.flags.map((f) => <span key={f} className="rounded bg-surface-2 px-1.5 py-0.5 font-mono text-xs">{f}</span>)}</div>}
              <div><p className="text-xs font-medium text-ink-2">Sources</p><p className="font-mono text-[13px]">{sel.sources.join(", ")}</p></div>
              <div><p className="text-xs font-medium text-ink-2">Recommended investigation</p><p>{sel.recommendedAction}</p></div>
            </div>
          ) : <p className="p-4 text-sm text-ink-2">Select a row to see the evidence and investigation details.</p>}
        </Card>
      </div>
    </>
  );
}
