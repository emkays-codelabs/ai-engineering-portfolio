import { StatusBadge } from "../../components/ui/Badge";
import { Amount, Mono } from "../../components/ui/Amount";
import { Card, CardHeader, PageTitle } from "../../components/ui/Card";
import { DataTable, type Column } from "../../components/ui/DataTable";
import { KpiCard } from "../../components/ui/KpiCard";
import { invoices } from "../../data";
import { Receipt } from "lucide-react";
import type { Invoice } from "../../types";

export function TaxIntelligence() {
  const mismatches = invoices.filter((i) => i.taxVariance !== "0.00");
  const cols: Column<Invoice>[] = [
    { key: "id", header: "Invoice", render: (i) => <Mono>{i.id}</Mono>, sortValue: (i) => i.id },
    { key: "v", header: "Vendor", render: (i) => i.vendor },
    { key: "tax", header: "Taxable value", render: (i) => <Amount value={i.taxable} />, align: "right", sortValue: (i) => Number(i.taxable) },
    { key: "c", header: "CGST", render: (i) => <Amount value={i.cgst} />, align: "right" },
    { key: "s", header: "SGST", render: (i) => <Amount value={i.sgst} />, align: "right" },
    { key: "b", header: "Accounting tax", render: (i) => <Amount value={i.bookedTax} />, align: "right" },
    { key: "d", header: "Difference", render: (i) => <Amount value={i.taxVariance} strong={i.taxVariance !== "0.00"} />, align: "right", sortValue: (i) => Number(i.taxVariance) },
    { key: "st", header: "Status", render: (i) => (i.taxVariance === "0.00" ? <StatusBadge tone="success">Ties</StatusBadge> : <StatusBadge tone="warning">Tax mismatch</StatusBadge>) },
  ];
  return (
    <>
      <PageTitle title="Tax Intelligence" subtitle="Invoice GST compared with the accounting entry. Differences are computed by the backend; this screen only shows them." />
      <div className="grid gap-4 sm:grid-cols-3">
        <KpiCard label="Invoices reviewed" value={invoices.length} icon={<Receipt size={16} />} />
        <KpiCard label="Tie to accounting" value={invoices.length - mismatches.length} icon={<Receipt size={16} />} tone="teal" />
        <KpiCard label="Tax discrepancies" value={mismatches.length} icon={<Receipt size={16} />} tone="warn" hint="INV-106: invoice GST 9,000.00 vs booked 8,000.00" />
      </div>
      <Card className="mt-6">
        <CardHeader title="GST breakdown by invoice" subtitle="CGST and SGST from the invoice versus tax booked in accounting" />
        <DataTable columns={cols} rows={invoices} rowKey={(i) => i.id} />
      </Card>
      <Card className="mt-6">
        <CardHeader title="Tax discrepancy" />
        <DataTable columns={cols.slice(0, 8)} rows={mismatches} rowKey={(i) => i.id} />
      </Card>
    </>
  );
}
