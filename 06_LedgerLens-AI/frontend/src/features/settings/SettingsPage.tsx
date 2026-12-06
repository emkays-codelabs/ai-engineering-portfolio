import { useState } from "react";
import { useDemo } from "../../app/DemoState";
import { Button } from "../../components/ui/Button";
import { Card, PageTitle } from "../../components/ui/Card";
import { SelectField } from "../../components/ui/Fields";
import { Tabs } from "../../components/ui/Tabs";

const thresholds: [string, string][] = [
  ["AMOUNT_TOLERANCE_INR", "0.00"], ["TAX_TOLERANCE_INR", "0.01"], ["DATE_WINDOW_DAYS", "5"], ["RETRY_DATE_WINDOWS", "[10, 15]"],
  ["MAX_EXTRACTION_REPAIRS", "2"], ["MAX_RECONCILIATION_RETRIES", "2"], ["DUPLICATE_CLOSE_DAYS", "3"], ["DUPLICATE_LOOKBACK_DAYS", "30"], ["LLM_ENABLED", "false"], ["EURI_VISION_ENABLED", "false"],
];

export function SettingsPage() {
  const { notify } = useDemo();
  const [tab, setTab] = useState<"company" | "prefs" | "profile" | "config">("company");
  const [density, setDensity] = useState("comfortable");
  const [tz, setTz] = useState("Asia/Kolkata");
  const save = () => notify("Preferences saved locally (demo). Nothing is sent anywhere.");
  const input = "mt-1 block h-9 w-full rounded-lg border border-slate-400 bg-white px-2 text-sm text-ink";
  return (
    <>
      <PageTitle title="Settings" subtitle="Prototype settings. Values are not persisted." />
      <Card>
        <div className="px-5"><Tabs tabs={[{ id: "company", label: "Company" }, { id: "prefs", label: "Workspace" }, { id: "profile", label: "Profile" }, { id: "config", label: "Configuration" }]} value={tab} onChange={setTab} /></div>
        <div className="p-5">
          {tab === "company" && (
            <dl className="grid gap-4 text-sm sm:grid-cols-2">
              {[["Product", "LedgerLens AI"], ["Descriptor", "Autonomous Financial Intelligence & Audit Platform"], ["Company", "By Saffronyx.in"], ["Tagline", "Designing Intelligent Systems That Last."], ["Workspace company (synthetic)", "Northwind Learning Labs Pvt. Ltd."], ["Currency", "INR (₹)"]].map(([k, v]) => <div key={k}><dt className="text-xs text-ink-2">{k}</dt><dd className="text-navy">{v}</dd></div>)}
            </dl>
          )}
          {tab === "prefs" && (
            <div className="grid max-w-xl gap-4">
              <SelectField label="Table density" value={density} onChange={setDensity} options={[{ value: "comfortable", label: "Comfortable" }, { value: "compact", label: "Compact" }]} />
              <SelectField label="Time zone" value={tz} onChange={setTz} options={[{ value: "Asia/Kolkata", label: "India (IST)" }, { value: "UTC", label: "UTC" }]} />
              <div><Button onClick={save}>Save preferences</Button></div>
            </div>
          )}
          {tab === "profile" && (
            <div className="grid max-w-xl gap-4">
              <label className="text-xs font-medium text-ink-2">Display name<input className={input} defaultValue="Demo User" /></label>
              <label className="text-xs font-medium text-ink-2">Role (mock, no login system in this release)<input className={input} defaultValue="Reviewer" readOnly /></label>
              <div><Button onClick={save}>Save profile</Button></div>
            </div>
          )}
          {tab === "config" && (
            <div>
              <p className="mb-3 text-sm text-ink-2">Read-only view of the default thresholds (uncalibrated; docs/LLD.md section 2).</p>
              <table className="w-full max-w-xl text-sm"><tbody>{thresholds.map(([k, v]) => <tr key={k} className="border-b border-line"><td className="py-2 font-mono text-[13px]">{k}</td><td className="py-2 text-right font-mono text-[13px]">{v}</td></tr>)}</tbody></table>
            </div>
          )}
        </div>
      </Card>
    </>
  );
}
