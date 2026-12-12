import { Receipt } from "lucide-react";
import { useData } from "../../app/LiveData";
import type { ApiTax } from "../../api/types";
import { StatusBadge } from "../../components/ui/Badge";
import { Amount, Mono } from "../../components/ui/Amount";
import { Card, CardHeader, PageTitle } from "../../components/ui/Card";
import { DataTable, type Column } from "../../components/ui/DataTable";
import { EmptyState } from "../../components/ui/EmptyState";
import { KpiCard } from "../../components/ui/KpiCard";

export function TaxIntelligence() {
  const { tax } = useData();
  const mismatches = tax.filter((t) => t.is_mismatch);
  const cols: Column<ApiTax>[] = [
    { key: "id", header: "Invoice", render: (t) => <Mono>{t.invoice_id}</Mono>, sortValue: (t) => t.invoice_id },
    { key: "e", header: "Accounting entry", render: (t) => <Mono>{t.entry_key}</Mono> },
    { key: "i", header: "Invoice tax", render: (t) => <Amount value={t.invoice_tax} />, align: "right" },
    { key: "b", header: "Booked tax", render: (t) => <Amount value={t.booked_tax} />, align: "right" },
    { key: "d", header: "Difference", render: (t) => <Amount value={t.difference} strong={t.is_mismatch} />, align: "right" },
    { key: "st", header: "Status", render: (t) => (t.is_mismatch ? <StatusBadge tone="warning">Tax mismatch</StatusBadge> : <StatusBadge tone="success">Ties</StatusBadge>) },
  ];
  return (
    <>
      <PageTitle title="Tax Intelligence" subtitle="Invoice tax compared with the accounting entry. The backend computes every difference; this screen only shows it." guide={{ what: "Compares the GST on each invoice with the tax booked in the accounting entry and flags any difference.", todo: "Look for rows marked Tax mismatch. If the page is empty, no accounting entries were loaded (see Settings, reference_loaded).", next: "A mismatch also appears as a finding to decide in Human Review." }} />
      <div className="grid gap-4 sm:grid-cols-3">
        <KpiCard label="Accounting entries compared" value={tax.length} icon={<Receipt size={16} />} />
        <KpiCard label="Tie to accounting" value={tax.length - mismatches.length} icon={<Receipt size={16} />} tone="teal" />
        <KpiCard label="Tax discrepancies" value={mismatches.length} icon={<Receipt size={16} />} tone="warn" />
      </div>
      <Card className="mt-4">
        <CardHeader title="Invoice tax versus booked tax" />
        {tax.length === 0 ? <EmptyState title="No accounting entries" text="Without reference data (REFERENCE_FILE) there is nothing to compare against." /> : <DataTable columns={cols} rows={tax} rowKey={(t) => t.entry_key} />}
      </Card>
    </>
  );
}
