import type { CSSProperties, ReactNode } from "react";

export function Card({ children, className = "", style }: { children: ReactNode; className?: string; style?: CSSProperties }) {
  return (
    <section style={style} className={`fade-in rounded-2xl border border-line bg-white shadow-[0_1px_2px_rgba(11,31,58,0.05),0_8px_24px_-16px_rgba(18,59,99,0.18)] ${className}`}>
      {children}
    </section>
  );
}

export function CardHeader({ title, subtitle, action }: { title: string; subtitle?: string; action?: ReactNode }) {
  return (
    <div className="flex items-start justify-between gap-3 border-b border-line px-4 py-2.5">
      <div>
        <h2 className="font-display text-base font-semibold text-navy">{title}</h2>
        {subtitle && <p className="mt-0.5 text-xs text-ink-2">{subtitle}</p>}
      </div>
      {action}
    </div>
  );
}

export interface PageGuideText { what: string; todo: string; next?: string }

export function PageTitle({ title, subtitle, action, guide }: { title: string; subtitle?: string; action?: ReactNode; guide?: PageGuideText }) {
  return (
    <>
      <div className="rise mb-3 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="font-display text-[26px] font-semibold leading-tight text-navy">{title}</h1>
          <span className="mt-1 block h-0.5 w-10 rounded-full bg-teal" aria-hidden />
          {subtitle && <p className="mt-0.5 text-sm text-ink-2">{subtitle}</p>}
        </div>
        {action}
      </div>
      {guide && (
        <details open className="mb-4 rounded-lg border border-teal/30 bg-teal/5 px-3 py-2 text-[13px]" data-testid="page-guide">
          <summary className="cursor-pointer font-medium text-navy">How to use this page</summary>
          <dl className="mt-1.5 grid gap-x-4 gap-y-1.5 sm:grid-cols-3">
            <div><dt className="text-xs font-semibold uppercase tracking-wide text-teal-text">What it does</dt><dd className="mt-0.5 text-ink">{guide.what}</dd></div>
            <div><dt className="text-xs font-semibold uppercase tracking-wide text-teal-text">What to do here</dt><dd className="mt-0.5 text-ink">{guide.todo}</dd></div>
            {guide.next && <div><dt className="text-xs font-semibold uppercase tracking-wide text-teal-text">Next step</dt><dd className="mt-0.5 text-ink">{guide.next}</dd></div>}
          </dl>
        </details>
      )}
    </>
  );
}
