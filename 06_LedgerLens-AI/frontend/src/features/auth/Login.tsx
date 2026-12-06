import { AlertCircle, FlaskConical, LockKeyhole } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { DEMO_PASSWORD, DEMO_USER, useAuth } from "../../app/Auth";
import { LensLedger } from "../../components/LensLedger";

export function Login() {
  const { user, signIn } = useAuth();
  const nav = useNavigate();
  const from = (useLocation().state as { from?: string } | null)?.from ?? "/overview";
  // Prefilled for the demo: press "Sign in".
  const [name, setName] = useState(DEMO_USER);
  const [pw, setPw] = useState(DEMO_PASSWORD);
  const [error, setError] = useState("");

  if (user) return <Navigate to="/overview" replace />;

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!name.trim() || !pw) return setError("Enter a username and a password.");
    if (!signIn(name, pw)) return setError("Those demo credentials are not recognised. Use the ones shown below.");
    nav(from, { replace: true });
  };
  const input = "mt-1.5 block h-11 w-full rounded-xl border border-slate-400 bg-white px-3.5 text-sm text-ink shadow-sm focus:border-teal";

  return (
    <div className="grid min-h-full lg:grid-cols-[minmax(420px,520px)_1fr]">
      <div className="paper flex flex-col justify-center px-6 py-10 sm:px-14">
        <div className="mx-auto w-full max-w-sm">
          <Link to="/" aria-label="LedgerLens AI home" className="rise inline-block" style={{ ["--d" as string]: 0 }}><img src="/logo/ledgerlens-logo.png" alt="LedgerLens AI" className="h-28 w-auto" /></Link>
          <h1 className="rise mt-10 font-display text-[40px] font-semibold leading-tight text-navy" style={{ ["--d" as string]: 1 }}>Welcome back.</h1>
          <p className="rise mt-2 text-ink-2" style={{ ["--d" as string]: 2 }}>Sign in to review the audit. This is a demo sign-in.</p>
          <form onSubmit={submit} className="rise mt-7 space-y-4" noValidate style={{ ["--d" as string]: 3 }}>
            {error && <p role="alert" className="flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-sm text-bad"><AlertCircle size={16} className="mt-0.5 shrink-0" aria-hidden />{error}</p>}
            <label className="block text-xs font-medium text-ink-2">Username
              <input className={input} value={name} onChange={(e) => setName(e.target.value)} autoComplete="username" />
            </label>
            <label className="block text-xs font-medium text-ink-2">Password
              <input className={input} type="password" value={pw} onChange={(e) => setPw(e.target.value)} autoComplete="current-password" />
            </label>
            <button type="submit" autoFocus className="card-lift inline-flex h-11 w-full items-center justify-center gap-2 rounded-xl bg-teal font-semibold text-navy shadow-[0_8px_20px_-8px_rgba(0,168,143,0.8)] hover:bg-[#00bfa3]"><LockKeyhole size={16} aria-hidden />Sign in</button>
          </form>
          <div className="rise mt-6 rounded-xl border border-amber-300 bg-amber-50/90 p-3.5 text-sm text-warn" style={{ ["--d" as string]: 4 }}>
            <p className="flex items-center gap-1.5 font-semibold"><FlaskConical size={14} aria-hidden />Demo credentials · no real authentication</p>
            <p className="mt-1">Username <code className="font-mono">{DEMO_USER}</code></p>
            <p>Password <code className="font-mono">{DEMO_PASSWORD}</code></p>
            <button type="button" className="mt-2 font-medium text-teal-text underline" onClick={() => { setName(DEMO_USER); setPw(DEMO_PASSWORD); setError(""); }}>Fill in the demo credentials</button>
          </div>
          <p className="mt-8 text-xs text-ink-2">By Saffronyx.in · Designing Intelligent Systems That Last.</p>
        </div>
      </div>
      <aside className="mint hidden items-center justify-center p-12 lg:flex" aria-label="About LedgerLens AI">
        <div className="w-full max-w-xl">
          <h2 className="font-display text-4xl font-semibold leading-tight text-navy">Autonomous Financial Intelligence &amp; Audit Platform</h2>
          <p className="mt-3 mb-10 text-ink-2">Evidence on every finding. Deterministic arithmetic. A person approves what matters.</p>
          <LensLedger />
        </div>
      </aside>
    </div>
  );
}
