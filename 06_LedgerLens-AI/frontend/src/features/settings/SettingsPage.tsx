import { useData } from "../../app/LiveData";
import { StatusBadge } from "../../components/ui/Badge";
import { Card, CardHeader, PageTitle } from "../../components/ui/Card";
import { EmptyState } from "../../components/ui/EmptyState";

// Plain-language names for the backend thresholds. The values themselves are shown as sent.
const THRESHOLDS: Record<string, { label: string; hint: string }> = {
  amount_tolerance_inr: { label: "Amount tolerance (INR)", hint: "A payment within this amount of an invoice still counts as the same amount." },
  tax_tolerance_inr: { label: "Tax tolerance (INR)", hint: "A tax difference up to this amount is not reported." },
  date_window_days: { label: "Date window (days)", hint: "How far apart a payment and an invoice may be dated and still be matched." },
  max_extraction_repairs: { label: "Extraction repair attempts", hint: "Automatic retries to read a document before it goes to a person." },
  max_reconciliation_retries: { label: "Reconciliation retries", hint: "Extra matching passes with changed parameters, stopped early if nothing improves." },
  max_reviewer_investigations: { label: "Evidence requests", hint: "How many times a reviewer's Request more evidence can trigger a wider search." },
  high_risk_severities: { label: "Severities needing review", hint: "Findings of these severities pause the run until a person decides." },
};

export function SettingsPage() {
  const { settings } = useData();
  const switches = settings && [
    { key: "llm_enabled", label: "AI-written explanations", on: settings.llm_enabled, hint: "Off: findings use fixed templates. On: model text is checked against the evidence and labelled." },
    { key: "euri_vision_enabled", label: "Scanned-page reading (EURI Vision)", on: settings.euri_vision_enabled, hint: "Not verified yet; scanned pages are reported as incomplete." },
    { key: "reference_loaded", label: "Reference data loaded", on: settings.reference_loaded as boolean | undefined, hint: "Vendor list and accounting entries. Without them there is no booked tax, so no tax mismatch can appear." },
  ];
  return (
    <>
      <PageTitle title="Settings" subtitle="Read-only view of the backend configuration. Values are set in the environment, never here."
        guide={{ what: "Shows the thresholds and switches the backend is running with (tolerances, retry limits, whether an AI model is used).", todo: "Nothing to change here. To change a value, edit the environment file and restart the API.", next: "reference_loaded must be true for tax checks to work." }} />
      {!settings ? <Card><EmptyState title="Not loaded" text="The settings could not be read from the API." /></Card> : (
        <div className="grid gap-4 lg:grid-cols-2">
          <Card>
            <CardHeader title="Switches" subtitle="What the backend has turned on" />
            <ul className="divide-y divide-line">
              {switches!.map((s) => (
                <li key={s.key} className="flex items-start justify-between gap-3 px-4 py-2">
                  <div><p className="text-sm font-medium text-navy">{s.label} <span className="font-mono text-[11px] text-ink-2">{s.key}</span></p><p className="text-xs text-ink-2">{s.hint}</p></div>
                  <StatusBadge tone={s.on === undefined ? "warning" : s.on ? "success" : "neutral"}>{s.on === undefined ? "Unknown" : s.on ? "On" : "Off"}</StatusBadge>
                </li>
              ))}
            </ul>
          </Card>
          <Card>
            <CardHeader title="Thresholds and limits" subtitle="From GET /api/v1/settings" />
            <ul className="divide-y divide-line">
              {Object.entries(settings.thresholds).map(([k, v]) => (
                <li key={k} className="flex items-start justify-between gap-3 px-4 py-2">
                  <div><p className="text-sm font-medium text-navy">{THRESHOLDS[k]?.label ?? k} <span className="font-mono text-[11px] text-ink-2">{k}</span></p>{THRESHOLDS[k] && <p className="text-xs text-ink-2">{THRESHOLDS[k].hint}</p>}</div>
                  <span className="tnum shrink-0 font-mono text-[13px] text-navy">{v}</span>
                </li>
              ))}
            </ul>
          </Card>
        </div>
      )}
      <p className="mt-3 text-xs text-ink-2">LedgerLens AI · By Saffronyx.in · Designing Intelligent Systems That Last. Currency INR.</p>
    </>
  );
}
