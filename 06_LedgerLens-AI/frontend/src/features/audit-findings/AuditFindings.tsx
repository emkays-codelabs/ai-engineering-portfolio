import { useMemo, useState } from "react";
import { useData } from "../../app/LiveData";
import { ReviewBadge } from "../../components/DomainBadges";
import { SeverityBadge } from "../../components/ui/Badge";
import { Amount, Mono } from "../../components/ui/Amount";
import { Card, PageTitle } from "../../components/ui/Card";
import { DataTable, type Column } from "../../components/ui/DataTable";
import { SearchInput, SelectField } from "../../components/ui/Fields";
import { Modal } from "../../components/ui/Modal";
import { Button } from "../../components/ui/Button";
import { label } from "../../lib/format";
import { ActionsPanel } from "./ActionsPanel";
import type { AuditException } from "../../types";

export function AuditFindings() {
  const { exceptions, runId } = useData();
  const [q, setQ] = useState("");
  const [sev, setSev] = useState("ALL");
  const [st, setSt] = useState("ALL");
  const [open, setOpen] = useState<AuditException | null>(null);
  const rows = useMemo(() => exceptions.filter((e) => (sev === "ALL" || e.severity === sev) && (st === "ALL" || e.review === st) && `${e.id} ${e.subject} ${e.type}`.toLowerCase().includes(q.toLowerCase())), [exceptions, q, sev, st]);
  const cols: Column<AuditException>[] = [
    { key: "id", header: "Finding", render: (e) => <Mono>{e.id}</Mono>, sortValue: (e) => e.id },
    { key: "t", header: "Exception type", render: (e) => label(e.type), sortValue: (e) => e.type },
    { key: "sub", header: "Subject", render: (e) => <Mono>{e.subject}</Mono> },
    { key: "sev", header: "Severity", render: (e) => <SeverityBadge severity={e.severity} />, sortValue: (e) => e.severity },
    { key: "a", header: "Financial impact", render: (e) => <span className="flex flex-col items-end"><Amount value={e.amount} />{e.amountNote && <span className="text-xs text-ink-2">{e.amountNote}</span>}</span>, align: "right", sortValue: (e) => Number(e.amount) },
    { key: "ev", header: "Evidence", render: (e) => <Button variant="ghost" onClick={() => setOpen(e)}>{e.evidence.length} items</Button> },
    { key: "r", header: "Resolution status", render: (e) => <ReviewBadge status={e.review} /> },
  ];
  return (
    <>
      <PageTitle title="Audit Findings" subtitle="Every finding lists its source records. Resolution needs a recorded human decision." guide={{ what: "The complete list of findings for the selected run, each with its severity, financial impact and evidence.", todo: "Search or filter, and press the Evidence button on a row to see the source file and page.", next: "Findings are closed only by a human decision in Human Review." }} />
      <Card>
        <div className="grid gap-3 border-b border-line p-4 sm:grid-cols-[1fr_160px_220px]">
          <SearchInput value={q} onChange={setQ} placeholder="Search finding, subject or type" />
          <SelectField label="Severity" value={sev} onChange={setSev} options={[{ value: "ALL", label: "All" }, { value: "HIGH", label: "High" }, { value: "MEDIUM", label: "Medium" }]} />
          <SelectField label="Resolution status" value={st} onChange={setSt} options={[{ value: "ALL", label: "All" }, { value: "PENDING", label: "Pending review" }, { value: "APPROVED", label: "Approved" }, { value: "REJECTED", label: "Rejected" }]} />
        </div>
        <DataTable columns={cols} rows={rows} rowKey={(e) => e.id} />
      </Card>
      <Modal open={!!open} title={`Evidence for ${open?.id ?? ""}`} onClose={() => setOpen(null)} footer={<Button variant="secondary" onClick={() => setOpen(null)}>Close</Button>}>
        <ul className="space-y-3">
          {open?.evidence.map((e) => (
            <li key={e.label} className="rounded-lg border border-line p-3">
              <p className="text-xs font-medium text-ink-2">{e.label} · <span className="font-mono">{e.file}</span></p>
              <p className="mt-1 font-mono text-[13px] text-navy">{e.excerpt}</p>
            </li>
          ))}
        </ul>
        {open && runId && <ActionsPanel runId={runId} findingId={Number(open.id)} />}
      </Modal>
    </>
  );
}
