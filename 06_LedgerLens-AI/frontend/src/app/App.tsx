import { Navigate, Route, Routes } from "react-router-dom";
import { RequireAuth } from "./Auth";
import { Landing } from "../features/landing/Landing";
import { Login } from "../features/auth/Login";
import { AppLayout } from "../layouts/AppLayout";
import { Dashboard } from "../features/dashboard/Dashboard";
import { AuditRuns } from "../features/audit-runs/AuditRuns";
import { Documents } from "../features/documents/Documents";
import { Reconciliation } from "../features/reconciliation/Reconciliation";
import { Anomalies } from "../features/anomalies/Anomalies";
import { TaxIntelligence } from "../features/tax-intelligence/TaxIntelligence";
import { AuditFindings } from "../features/audit-findings/AuditFindings";
import { HumanReview } from "../features/human-review/HumanReview";
import { Reports } from "../features/reports/Reports";
import { SettingsPage } from "../features/settings/SettingsPage";

export function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/login" element={<Login />} />
      <Route element={<RequireAuth><AppLayout /></RequireAuth>}>
        <Route path="overview" element={<Dashboard />} />
        <Route path="audit-runs" element={<AuditRuns />} />
        <Route path="documents" element={<Documents />} />
        <Route path="reconciliation" element={<Reconciliation />} />
        <Route path="anomalies" element={<Anomalies />} />
        <Route path="tax-intelligence" element={<TaxIntelligence />} />
        <Route path="audit-findings" element={<AuditFindings />} />
        <Route path="human-review" element={<HumanReview />} />
        <Route path="reports" element={<Reports />} />
        <Route path="settings" element={<SettingsPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
