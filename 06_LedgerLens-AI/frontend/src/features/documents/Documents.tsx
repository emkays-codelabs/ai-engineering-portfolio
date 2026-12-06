import { FileText, Upload } from "lucide-react";
import { useRef, useState } from "react";
import { useDemo } from "../../app/DemoState";
import { DocBadge } from "../../components/DomainBadges";
import { Button } from "../../components/ui/Button";
import { Card, CardHeader, PageTitle } from "../../components/ui/Card";
import { DataTable, type Column } from "../../components/ui/DataTable";
import { Mono } from "../../components/ui/Amount";
import { Modal } from "../../components/ui/Modal";
import { SelectField } from "../../components/ui/Fields";
import { Tabs } from "../../components/ui/Tabs";
import { invoices, transactions } from "../../data";
import { formatInr } from "../../lib/format";
import type { DocumentRecord } from "../../types";

export function Documents() {
  const { documents, uploadDocument, notify } = useDemo();
  const [tab, setTab] = useState<"ALL" | "BANK_STATEMENT" | "VENDOR_INVOICE">("ALL");
  const [kind, setKind] = useState<DocumentRecord["kind"]>("BANK_STATEMENT");
  const [preview, setPreview] = useState<DocumentRecord | null>(null);
  const file = useRef<HTMLInputElement>(null);
  const rows = documents.filter((d) => tab === "ALL" || d.kind === tab);

  const cols: Column<DocumentRecord>[] = [
    { key: "name", header: "Document", render: (d) => <span className="flex items-center gap-2"><FileText size={15} className="text-ink-2" aria-hidden /><Mono>{d.name}</Mono>{d.simulated && <span className="text-xs text-warn">simulated</span>}</span>, sortValue: (d) => d.name },
    { key: "kind", header: "Type", render: (d) => (d.kind === "BANK_STATEMENT" ? "Bank statement" : "Vendor invoices"), sortValue: (d) => d.kind },
    { key: "records", header: "Records", render: (d) => <span className="tnum">{d.records}</span>, align: "right", sortValue: (d) => d.records },
    { key: "ext", header: "Extraction", render: (d) => <DocBadge value={d.extraction} /> },
    { key: "val", header: "Validation", render: (d) => <DocBadge value={d.validation} /> },
    { key: "prev", header: "", render: (d) => <Button variant="ghost" onClick={() => setPreview(d)}>Preview</Button> },
  ];

  const onPick = (f?: File) => {
    if (!f) return;
    uploadDocument(f.name, kind);
    notify(`"${f.name}" added as a simulated upload. The file was not read or stored.`);
    if (file.current) file.current.value = "";
  };

  return (
    <>
      <PageTitle title="Documents" subtitle="Bank statements and vendor invoices with extraction and validation status." />
      <Card className="mb-6">
        <CardHeader title="Upload a document" subtitle="Simulated: the file name is recorded locally, the file itself is not read" />
        <div className="flex flex-wrap items-end gap-4 p-5">
          <div className="w-52"><SelectField label="Document type" value={kind} onChange={(v) => setKind(v as DocumentRecord["kind"])} options={[{ value: "BANK_STATEMENT", label: "Bank statement" }, { value: "VENDOR_INVOICE", label: "Vendor invoices" }]} /></div>
          <input ref={file} type="file" accept="application/pdf" className="sr-only" id="pick" onChange={(e) => onPick(e.target.files?.[0])} />
          <Button icon={<Upload size={16} />} onClick={() => file.current?.click()}>Choose PDF</Button>
          <Button variant="secondary" onClick={() => { uploadDocument(kind === "BANK_STATEMENT" ? "demo_statement.pdf" : "demo_invoices.pdf", kind); notify("Demo document added (simulated)."); }}>Add demo file</Button>
        </div>
      </Card>
      <Card>
        <div className="px-5"><Tabs tabs={[{ id: "ALL", label: "All", count: documents.length }, { id: "BANK_STATEMENT", label: "Bank statements" }, { id: "VENDOR_INVOICE", label: "Vendor invoices" }]} value={tab} onChange={setTab} /></div>
        <DataTable columns={cols} rows={rows} rowKey={(d) => d.id} />
      </Card>

      <Modal open={!!preview} title={preview?.name ?? ""} onClose={() => setPreview(null)} footer={<Button variant="secondary" onClick={() => setPreview(null)}>Close</Button>}>
        {preview && (
          <div className="space-y-3">
            <p className="text-ink-2">{preview.validationNote}</p>
            {preview.kind === "BANK_STATEMENT" && preview.records === 12 ? (
              <ul className="max-h-56 overflow-auto rounded-lg border border-line text-xs">
                {transactions.map((t) => <li key={t.id} className="flex justify-between gap-2 border-b border-line px-3 py-1.5 last:border-0"><Mono>{t.id}</Mono><span className="truncate">{t.counterparty}</span><span className="tnum">{formatInr(t.amount)}</span></li>)}
              </ul>
            ) : preview.kind === "VENDOR_INVOICE" && preview.records === 7 ? (
              <ul className="max-h-56 overflow-auto rounded-lg border border-line text-xs">
                {invoices.map((i) => <li key={i.id} className="flex justify-between gap-2 border-b border-line px-3 py-1.5 last:border-0"><Mono>{i.id}</Mono><span className="truncate">{i.vendor}</span><span className="tnum">{formatInr(i.total)}</span></li>)}
              </ul>
            ) : <p className="rounded-lg bg-surface-2 p-3 text-ink-2">No extracted preview for this demo entry.</p>}
          </div>
        )}
      </Modal>
    </>
  );
}
