import { StatusBadge } from "./ui/Badge";
import { label } from "../lib/format";
import type { DocumentRecord, ReviewStatus, RunStatus, TxnStatus } from "../types";

export function TxnStatusBadge({ status }: { status: TxnStatus }) {
  const map = {
    MATCHED: ["success", "Matched"],
    PARTIAL: ["warning", "Partial payment"],
    UNMATCHED: ["danger", "Unmatched"],
    NON_INVOICE: ["neutral", "Non-invoice"],
    REVIEW: ["warning", "Duplicate candidate"],
  } as const;
  const [tone, text] = map[status];
  return <StatusBadge tone={tone}>{text}</StatusBadge>;
}

export function ReviewBadge({ status, simulated }: { status: ReviewStatus; simulated?: boolean }) {
  const map = {
    PENDING: ["neutral", "Pending review"],
    APPROVED: ["success", "Approved (simulated)"],
    REJECTED: ["danger", "Rejected (simulated)"],
    INVESTIGATION_REQUESTED: ["info", "Investigation requested (simulated)"],
  } as const;
  const [tone, text] = map[status];
  return <StatusBadge tone={tone}>{simulated === false ? label(status) : text}</StatusBadge>;
}

export function RunStatusBadge({ status }: { status: RunStatus }) {
  const map = {
    COMPLETED: ["success", "Completed"],
    WAITING_FOR_REVIEW: ["warning", "Waiting for review"],
    RUNNING: ["info", "Running"],
    FAILED: ["danger", "Failed"],
  } as const;
  const [tone, text] = map[status];
  return <StatusBadge tone={tone}>{text}</StatusBadge>;
}

export function DocBadge({ value }: { value: DocumentRecord["extraction"] | DocumentRecord["validation"] }) {
  const map = {
    EXTRACTED: ["success", "Extracted"],
    PASSED: ["success", "Passed"],
    PROCESSING: ["info", "Processing"],
    PENDING: ["neutral", "Pending"],
    FAILED: ["danger", "Failed"],
  } as const;
  const [tone, text] = map[value];
  return <StatusBadge tone={tone}>{text}</StatusBadge>;
}
