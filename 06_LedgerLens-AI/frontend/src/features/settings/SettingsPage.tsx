import { useData } from "../../app/LiveData";
import { Card, CardHeader, PageTitle } from "../../components/ui/Card";
import { EmptyState } from "../../components/ui/EmptyState";

export function SettingsPage() {
  const { settings } = useData();
  return (
    <>
      <PageTitle title="Settings" subtitle="Read-only view of the backend configuration. Values are set in the environment, never here." />
      <Card>
        <CardHeader title="Thresholds and switches" subtitle="From GET /api/v1/settings" />
        {!settings ? <EmptyState title="Not loaded" /> : (
          <table className="w-full max-w-xl text-sm"><tbody>
            {Object.entries(settings.thresholds).map(([k, v]) => <tr key={k} className="border-b border-line"><td className="px-5 py-2 font-mono text-[13px]">{k}</td><td className="px-5 py-2 text-right font-mono text-[13px]">{v}</td></tr>)}
            <tr className="border-b border-line"><td className="px-5 py-2 font-mono text-[13px]">llm_enabled</td><td className="px-5 py-2 text-right font-mono text-[13px]">{String(settings.llm_enabled)}</td></tr>
            <tr><td className="px-5 py-2 font-mono text-[13px]">euri_vision_enabled</td><td className="px-5 py-2 text-right font-mono text-[13px]">{String(settings.euri_vision_enabled)}</td></tr>
          </tbody></table>
        )}
      </Card>
      <p className="mt-4 text-xs text-ink-2">LedgerLens AI · By Saffronyx.in · Designing Intelligent Systems That Last. Currency INR.</p>
    </>
  );
}
