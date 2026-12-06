import { Download, FileSpreadsheet, FileText } from "lucide-react";
import { useDemo } from "../../app/DemoState";
import { Button } from "../../components/ui/Button";
import { Card, PageTitle } from "../../components/ui/Card";
import { exceptions as seedExceptions, invoices, transactions } from "../../data";
import { downloadCsv, downloadSamplePdf } from "../../lib/download";
import { formatInr, label } from "../../lib/format";

interface ReportDef { id: string; title: string; text: string; build: () => { header: string[]; rows: string[][]; lines: string[] } }

export function Reports() {
  const { notify, exceptions } = useDemo();
  const reports: ReportDef[] = [
    { id: "audit-summary", title: "Audit summary", text: "All eight findings with severity, impact and review status.", build: () => ({ header: ["Finding", "Type", "Subject", "Severity", "Amount", "Review status", "Sources"], rows: exceptions.map((e) => [e.id, e.type, e.subject, e.severity, e.amount, e.review, e.sources.join(" ")]), lines: exceptions.map((e) => `${e.id}  ${label(e.type)}  ${e.subject}  ${e.severity}  ${formatInr(e.amount)}`) }) },
    { id: "reconciliation", title: "Reconciliation report", text: "Every statement line with its match strategy and invoice.", build: () => ({ header: ["Txn", "Date", "Counterparty", "Direction", "Amount", "Match type", "Invoice", "Status"], rows: transactions.map((t) => [t.id, t.date, t.counterparty, t.direction, t.amount, t.matchType, t.invoiceId ?? "", t.status]), lines: transactions.map((t) => `${t.id}  ${t.date}  ${t.counterparty}  ${t.direction}  ${formatInr(t.amount)}  ${label(t.matchType)}`) }) },
    { id: "tax", title: "Tax report", text: "Invoice tax versus accounting tax, with differences.", build: () => ({ header: ["Invoice", "Vendor", "CGST", "SGST", "Accounting tax", "Difference"], rows: invoices.map((i) => [i.id, i.vendor, i.cgst, i.sgst, i.bookedTax, i.taxVariance]), lines: invoices.map((i) => `${i.id}  ${i.vendor}  booked ${formatInr(i.bookedTax)}  difference ${formatInr(i.taxVariance)}`) }) },
    { id: "exceptions", title: "Exception report", text: "Duplicate-payment candidates and overpayments with sources.", build: () => ({ header: ["Finding", "Type", "Subject", "Amount", "Sources"], rows: seedExceptions.filter((e) => ["OVERPAYMENT", "DUPLICATE_PAYMENT_CANDIDATE"].includes(e.type)).map((e) => [e.id, e.type, e.subject, e.amount, e.sources.join(" ")]), lines: seedExceptions.filter((e) => ["OVERPAYMENT", "DUPLICATE_PAYMENT_CANDIDATE"].includes(e.type)).map((e) => `${e.id}  ${label(e.type)}  ${e.subject}  ${formatInr(e.amount)}  ${e.sources.join(" ")}`) }) },
  ];
  return (
    <>
      <PageTitle title="Reports" subtitle="Sample exports generated in your browser from the demo data. They are not audit reports." />
      <div className="grid gap-4 md:grid-cols-2">
        {reports.map((r) => (
          <Card key={r.id} className="p-5">
            <h2 className="text-base font-semibold text-navy">{r.title}</h2>
            <p className="mt-1 text-sm text-ink-2">{r.text}</p>
            <div className="mt-4 flex gap-2">
              <Button variant="secondary" icon={<FileSpreadsheet size={16} />} onClick={() => { const b = r.build(); downloadCsv(`ledgerlens-demo-${r.id}.csv`, b.header, b.rows); notify(`Sample CSV "${r.title}" downloaded (demo data).`); }}>CSV</Button>
              <Button variant="secondary" icon={<FileText size={16} />} onClick={() => { const b = r.build(); downloadSamplePdf(`ledgerlens-demo-${r.id}.pdf`, `LedgerLens AI - ${r.title}`, b.lines); notify(`Sample PDF "${r.title}" downloaded (demo data).`); }}>PDF</Button>
            </div>
          </Card>
        ))}
      </div>
      <p className="mt-4 flex items-center gap-2 text-xs text-ink-2"><Download size={13} aria-hidden />Files carry a DEMO DATA marker. The real report service (Phase 07) adds evidence references for every finding.</p>
    </>
  );
}
