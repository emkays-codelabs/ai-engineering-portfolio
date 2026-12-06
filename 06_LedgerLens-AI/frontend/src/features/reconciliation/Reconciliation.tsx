import { useMemo, useState } from "react";
import { TxnStatusBadge } from "../../components/DomainBadges";
import { StatusBadge } from "../../components/ui/Badge";
import { Amount, Mono } from "../../components/ui/Amount";
import { Card, CardHeader, PageTitle } from "../../components/ui/Card";
import { DataTable, type Column } from "../../components/ui/DataTable";
import { SearchInput, SelectField } from "../../components/ui/Fields";
import { Tabs } from "../../components/ui/Tabs";
import { invoices, transactions } from "../../data";
import { formatDate, label } from "../../lib/format";
import type { Invoice, Transaction } from "../../types";

export function Reconciliation() {
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("ALL");
  const [dir, setDir] = useState("ALL");
  const [tab, setTab] = useState<"txn" | "inv">("txn");

  const rows = useMemo(
    () => transactions.filter((t) => (status === "ALL" || t.status === status) && (dir === "ALL" || t.direction === dir) && `${t.id} ${t.counterparty} ${t.reference} ${t.invoiceId ?? ""}`.toLowerCase().includes(q.toLowerCase())),
    [q, status, dir],
  );

  const tcols: Column<Transaction>[] = [
    { key: "id", header: "Txn", render: (t) => <Mono>{t.id}</Mono>, sortValue: (t) => t.id },
    { key: "date", header: "Date", render: (t) => formatDate(t.date), sortValue: (t) => t.date },
    { key: "cp", header: "Counterparty", render: (t) => t.counterparty, sortValue: (t) => t.counterparty },
    { key: "ref", header: "Reference", render: (t) => <Mono>{t.reference}</Mono> },
    { key: "amt", header: "Amount", render: (t) => <Amount value={t.amount} direction={t.direction} />, align: "right", sortValue: (t) => Number(t.amount) },
    { key: "mt", header: "Match strategy", render: (t) => <span className="text-xs">{label(t.matchType)}</span> },
    { key: "inv", header: "Invoice", render: (t) => (t.invoiceId ? <Mono>{t.invoiceId}</Mono> : <span className="text-ink-2">none</span>) },
    { key: "st", header: "Status", render: (t) => <span className="flex flex-col items-start gap-1"><TxnStatusBadge status={t.status} />{t.duplicateOf && <span className="text-xs text-warn">Repeats {t.duplicateOf}</span>}</span> },
  ];
  const icols: Column<Invoice>[] = [
    { key: "id", header: "Invoice", render: (i) => <Mono>{i.id}</Mono>, sortValue: (i) => i.id },
    { key: "v", header: "Vendor", render: (i) => i.vendor },
    { key: "t", header: "Invoice total", render: (i) => <Amount value={i.total} />, align: "right", sortValue: (i) => Number(i.total) },
    { key: "m", header: "Matched payments", render: (i) => <Amount value={i.matched} />, align: "right", sortValue: (i) => Number(i.matched) },
    { key: "o", header: "Outstanding", render: (i) => <Amount value={i.outstanding} strong={i.outstanding !== "0.00"} />, align: "right", sortValue: (i) => Number(i.outstanding) },
    { key: "s", header: "State", render: (i) => <StatusBadge tone={i.state === "SETTLED" ? "success" : i.state === "UNPAID" ? "danger" : "warning"}>{label(i.state)}</StatusBadge> },
  ];

  return (
    <>
      <PageTitle title="Reconciliation" subtitle="Transactions matched to invoices by deterministic rules. A fuzzy candidate is never confirmed automatically." />
      <Card>
        <div className="px-5"><Tabs tabs={[{ id: "txn", label: "Bank transactions", count: transactions.length }, { id: "inv", label: "Invoices", count: invoices.length }]} value={tab} onChange={setTab} /></div>
        {tab === "txn" ? (
          <>
            <div className="grid gap-3 border-b border-line p-4 sm:grid-cols-[1fr_180px_160px]">
              <SearchInput value={q} onChange={setQ} placeholder="Search ID, vendor, reference or invoice" />
              <SelectField label="Status" value={status} onChange={setStatus} options={[{ value: "ALL", label: "All" }, { value: "MATCHED", label: "Matched" }, { value: "PARTIAL", label: "Partial payment" }, { value: "REVIEW", label: "Duplicate candidate" }, { value: "UNMATCHED", label: "Unmatched" }, { value: "NON_INVOICE", label: "Non-invoice" }]} />
              <SelectField label="Direction" value={dir} onChange={setDir} options={[{ value: "ALL", label: "All" }, { value: "DR", label: "Debit" }, { value: "CR", label: "Credit" }]} />
            </div>
            <DataTable columns={tcols} rows={rows} rowKey={(t) => t.id} />
          </>
        ) : <DataTable columns={icols} rows={invoices} rowKey={(i) => i.id} />}
      </Card>
      <Card className="mt-6">
        <CardHeader title="Unmatched queue" subtitle="Debits with no invoice" />
        <DataTable columns={tcols.slice(0, 5)} rows={transactions.filter((t) => t.status === "UNMATCHED")} rowKey={(t) => t.id} />
      </Card>
    </>
  );
}
