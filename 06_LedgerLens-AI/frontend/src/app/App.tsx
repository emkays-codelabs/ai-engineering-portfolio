import { lazy } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { RequireAuth } from "./Auth";
import { Landing } from "../features/landing/Landing";
import { Login } from "../features/auth/Login";
import { AppLayout } from "../layouts/AppLayout";
const Dashboard = lazy(() => import("../features/dashboard/Dashboard").then((m) => ({ default: m.Dashboard })));
const AuditRuns = lazy(() => import("../features/audit-runs/AuditRuns").then((m) => ({ default: m.AuditRuns })));
const Documents = lazy(() => import("../features/documents/Documents").then((m) => ({ default: m.Documents })));
const Reconciliation = lazy(() => import("../features/reconciliation/Reconciliation").then((m) => ({ default: m.Reconciliation })));
const Anomalies = lazy(() => import("../features/anomalies/Anomalies").then((m) => ({ default: m.Anomalies })));
const TaxIntelligence = lazy(() => import("../features/tax-intelligence/TaxIntelligence").then((m) => ({ default: m.TaxIntelligence })));
const AuditFindings = lazy(() => import("../features/audit-findings/AuditFindings").then((m) => ({ default: m.AuditFindings })));
const HumanReview = lazy(() => import("../features/human-review/HumanReview").then((m) => ({ default: m.HumanReview })));
const Reports = lazy(() => import("../features/reports/Reports").then((m) => ({ default: m.Reports })));
const Metrics = lazy(() => import("../features/metrics/Metrics").then((m) => ({ default: m.Metrics })));
const SettingsPage = lazy(() => import("../features/settings/SettingsPage").then((m) => ({ default: m.SettingsPage })));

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
        <Route path="metrics" element={<Metrics />} />
        <Route path="settings" element={<SettingsPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
