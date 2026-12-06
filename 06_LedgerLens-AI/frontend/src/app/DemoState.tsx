import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";
import { documents as seedDocs, exceptions as seedExc, runs as seedRuns } from "../data";
import type { AuditException, AuditRun, DocumentRecord, ReviewStatus } from "../types";

interface Toast { id: number; text: string }
export interface Decision { exceptionId: string; status: ReviewStatus; reviewer: string; comment: string; at: string }

interface DemoState {
  exceptions: AuditException[];
  runs: AuditRun[];
  documents: DocumentRecord[];
  decisions: Decision[];
  toasts: Toast[];
  notify: (text: string) => void;
  decide: (exceptionId: string, status: ReviewStatus, reviewer: string, comment: string) => void;
  uploadDocument: (name: string, kind: DocumentRecord["kind"]) => void;
  startRun: () => void;
}

const Ctx = createContext<DemoState | null>(null);
export const useDemo = (): DemoState => {
  const v = useContext(Ctx);
  if (!v) throw new Error("useDemo outside DemoProvider");
  return v;
};

const stamp = () => new Date().toISOString().slice(0, 16).replace("T", " ");

// All state is local to this browser tab. Nothing here touches a financial record.
export function DemoProvider({ children }: { children: ReactNode }) {
  const [exceptions, setExceptions] = useState(seedExc);
  const [runs, setRuns] = useState(seedRuns);
  const [documents, setDocuments] = useState(seedDocs);
  const [decisions, setDecisions] = useState<Decision[]>([]);
  const [toasts, setToasts] = useState<Toast[]>([]);

  const notify = useCallback((text: string) => {
    const id = Date.now() + Math.random();
    setToasts((t) => [...t, { id, text }]);
    setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 4000);
  }, []);

  const decide: DemoState["decide"] = useCallback((exceptionId, status, reviewer, comment) => {
    setExceptions((xs) => xs.map((x) => (x.id === exceptionId ? { ...x, review: status } : x)));
    setDecisions((d) => [{ exceptionId, status, reviewer, comment, at: stamp() }, ...d]);
  }, []);

  const uploadDocument: DemoState["uploadDocument"] = useCallback((name, kind) => {
    const id = `DOC-${String(Date.now()).slice(-5)}`;
    setDocuments((d) => [{ id, name, kind, pages: 1, records: 0, extraction: "PROCESSING", validation: "PENDING", validationNote: "Simulated upload; no file was read", uploadedAt: stamp(), simulated: true }, ...d]);
    setTimeout(() => {
      setDocuments((d) => d.map((x) => (x.id === id ? { ...x, extraction: "EXTRACTED", validation: "PASSED", validationNote: "Simulated result (demo)" } : x)));
    }, 2000);
  }, []);

  const startRun = useCallback(() => {
    const id = `RUN-${String(Date.now()).slice(-3)}`;
    const base = seedRuns[0];
    setRuns((r) => [{ ...base, id, status: "RUNNING", startedAt: stamp(), period: "simulated run (demo)", exceptions: 0, retries: 0, sample: true, steps: base.steps.map((s, i) => ({ ...s, status: i === 0 ? "ACTIVE" : "PENDING" })) }, ...r]);
    [1, 2, 3, 4].forEach((n) =>
      setTimeout(() => {
        setRuns((r) => r.map((x) => (x.id === id ? { ...x, steps: x.steps.map((s, i) => ({ ...s, status: i < n ? "DONE" : i === n ? "ACTIVE" : "PENDING" })) } : x)));
      }, n * 1200),
    );
    setTimeout(() => setRuns((r) => r.map((x) => (x.id === id ? { ...x, status: "COMPLETED", steps: x.steps.map((s) => ({ ...s, status: "DONE" })) } : x))), 6000);
  }, []);

  const value = useMemo(() => ({ exceptions, runs, documents, decisions, toasts, notify, decide, uploadDocument, startRun }), [exceptions, runs, documents, decisions, toasts, notify, decide, uploadDocument, startRun]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}
