import { useMemo, useState } from "react";
import { useData } from "../../app/LiveData";
import { TxnStatusBadge } from "../../components/DomainBadges";
import { Amount, Mono } from "../../components/ui/Amount";
import { RankedBars, chartColors } from "../../components/charts/Charts";
import { Card, CardHeader, PageTitle } from "../../components/ui/Card";
import { DataTable, type Column } from "../../components/ui/DataTable";
import { EmptyState } from "../../components/ui/EmptyState";
import { SearchInput, SelectField } from "../../components/ui/Fields";
import { formatDate, label } from "../../lib/format";
import type { Transaction } from "../../types";

export function Reconciliation() {
  const { transactions } = useData();
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("ALL");
  const [dir, setDir] = useState("ALL");
  const rows = useMemo(
    () => transactions.filter((t) => (status === "ALL" || t.status === status) && (dir === "ALL" || t.direction === dir) && `${t.id} ${t.counterparty} ${t.reference} ${t.invoiceId ?? ""}`.toLowerCase().includes(q.toLowerCase())),
    [transactions, q, status, dir],
  );
  const palette: Record<string, string> = { MATCHED: chartColors.TEAL, PARTIAL: chartColors.AMBER, UNMATCHED: chartColors.RED, NON_INVOICE: chartColors.GREY, REVIEW: chartColors.NAVY };
  const mix = useMemo(() => {
    const n: Record<string, number> = {};
    for (const t of transactions) n[t.status] = (n[t.status] ?? 0) + 1;
    return Object.entries(n).sort((a, b) => b[1] - a[1]).map(([k, v]) => ({ name: label(k), value: v, color: palette[k] }));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [transactions]);
  const cols: Column<Transaction>[] = [
    { key: "id", header: "Txn", render: (t) => <Mono>{t.id}</Mono>, sortValue: (t) => t.id },
    { key: "date", header: "Date", render: (t) => formatDate(t.date), sortValue: (t) => t.date },
    { key: "cp", header: "Description", render: (t) => t.counterparty, sortValue: (t) => t.counterparty },
    { key: "ref", header: "Reference", render: (t) => <Mono>{t.reference || "none"}</Mono> },
    { key: "amt", header: "Amount", render: (t) => <Amount value={t.amount} direction={t.direction} />, align: "right" },
    { key: "mt", header: "Match strategy", render: (t) => <span className="text-xs">{label(t.matchType)}</span> },
    { key: "inv", header: "Invoice", render: (t) => (t.invoiceId ? <Mono>{t.invoiceId}</Mono> : <span className="text-ink-2">none</span>) },
    { key: "st", header: "Status", render: (t) => <TxnStatusBadge status={t.status} /> },
  ];
  return (
    <>
      <PageTitle title="Reconciliation" subtitle="Transactions matched to invoices by deterministic rules. A fuzzy candidate is never confirmed automatically." guide={{ what: "Shows each bank transaction and the invoice it was matched to, with the match type and amount from the backend.", todo: "Filter or search the table, and open a row to see why it matched. Unmatched and partial rows become findings.", next: "Check Anomalies for duplicates and overpayments, and Tax Intelligence for tax differences." }} />
      {mix.length > 1 && (
        <Card className="mb-3">
          <CardHeader title="How the statement lines were classified" subtitle="Count per status" />
          <div className="p-4"><RankedBars data={mix} /></div>
        </Card>
      )}
      <Card>
        {transactions.length === 0 ? <EmptyState title="No transactions" text="Run an audit first." /> : (
          <>
            <div className="grid gap-3 border-b border-line p-4 sm:grid-cols-[1fr_180px_160px]">
              <SearchInput value={q} onChange={setQ} placeholder="Search ID, description, reference or invoice" />
              <SelectField label="Status" value={status} onChange={setStatus} options={[{ value: "ALL", label: "All" }, { value: "MATCHED", label: "Matched" }, { value: "PARTIAL", label: "Partial payment" }, { value: "REVIEW", label: "Candidate under review" }, { value: "UNMATCHED", label: "Unmatched" }, { value: "NON_INVOICE", label: "Non-invoice" }]} />
              <SelectField label="Direction" value={dir} onChange={setDir} options={[{ value: "ALL", label: "All" }, { value: "DR", label: "Debit" }, { value: "CR", label: "Credit" }]} />
            </div>
            <DataTable columns={cols} rows={rows} rowKey={(t) => t.id} />
          </>
        )}
      </Card>
    </>
  );
}
