import { FileText, Upload } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { useData } from "../../app/LiveData";
import { StatusBadge } from "../../components/ui/Badge";
import { Mono } from "../../components/ui/Amount";
import { Button } from "../../components/ui/Button";
import { StartRunDialog } from "../audit-runs/StartRunDialog";
import { Card, CardHeader, PageTitle } from "../../components/ui/Card";
import { DataTable, type Column } from "../../components/ui/DataTable";
import { EmptyState } from "../../components/ui/EmptyState";
import type { ApiDocument, ApiIssue } from "../../api/types";

export function Documents() {
  const { docs } = useData();
  const [upload, setUpload] = useState(false);
  const cols: Column<ApiDocument>[] = [
    { key: "n", header: "Document", render: (d) => <span className="flex items-center gap-2"><FileText size={15} className="text-ink-2" aria-hidden /><Mono>{d.file_name}</Mono></span>, sortValue: (d) => d.file_name },
    { key: "t", header: "Type", render: (d) => (d.doc_type === "BANK_STATEMENT" ? "Bank statement" : "Vendor invoices") },
    { key: "p", header: "Pages", render: (d) => <span className="tnum">{d.page_count ?? "-"}</span>, align: "right" },
    { key: "h", header: "SHA-256", render: (d) => <Mono>{d.sha256.slice(0, 12)}…</Mono> },
  ];
  const icols: Column<ApiIssue>[] = [
    { key: "c", header: "Code", render: (i) => <Mono>{i.code}</Mono> },
    { key: "s", header: "Severity", render: (i) => <StatusBadge tone={i.severity === "ERROR" ? "danger" : "warning"}>{i.severity}</StatusBadge> },
    { key: "r", header: "Record", render: (i) => <Mono>{i.record_ref ?? "-"}</Mono> },
    { key: "m", header: "Message", render: (i) => i.message },
  ];
  return (
    <>
      <PageTitle title="Documents" subtitle="Upload the source PDFs and see what was read from them, with validation issues." action={<Button icon={<Upload size={16} />} onClick={() => setUpload(true)}>Upload documents</Button>} guide={{ what: "This is where documents come in. Uploading a bank statement and vendor invoices starts an audit run. The table lists the files of the selected run and any validation issue found while reading them.", todo: "Press Upload documents and pick both PDFs. Files must be PDFs under the size limit. Review the validation issues: an arithmetic error here sends the run to review.", next: "Watch the run in Audit Runs, then open Reconciliation." }} />
      <Card>
        <CardHeader title="Source documents" action={<Link to="/audit-runs" className="text-sm text-teal-text hover:underline">Start a run</Link>} />
        {!docs || docs.documents.length === 0 ? <EmptyState title="No documents" text="Press Upload documents to add a bank statement and vendor invoices." /> : <DataTable columns={cols} rows={docs.documents} rowKey={(d) => String(d.document_id)} />}
      </Card>
      <Card className="mt-4">
        <CardHeader title="Validation issues" subtitle="Arithmetic and field checks run by deterministic code" />
        {!docs || docs.validation_issues.length === 0 ? <EmptyState title="No validation issues" /> : <DataTable columns={icols} rows={docs.validation_issues} rowKey={(i) => `${i.code}-${i.record_ref}-${i.message}`} />}
      </Card>
      <StartRunDialog open={upload} onClose={() => setUpload(false)} />
    </>
  );
}
