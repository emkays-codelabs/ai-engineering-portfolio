# LedgerLens AI — frontend prototype (demo data only)

React, Vite, TypeScript, Tailwind CSS, Lucide icons and Recharts. Light theme per `docs/FRONTEND_DESIGN_SPEC.md`. Works without a backend: every screen reads centralised mock data from `src/data/` and keeps review actions in local browser state. Nothing here reads or changes a financial record. The app is labelled **DEMO DATA**.

```powershell
cd frontend
npm install
npm run dev        # http://127.0.0.1:5173
npm run build      # type check + production build
```

Data: the 12 bank transactions, 7 invoices and the 8 expected exceptions come from `material/` and `docs/LLD.md` section 14. `RUN-001` and `RUN-002` and the sample documents are invented demo history. Money is a decimal string everywhere; `src/lib/format.ts` only formats it. Logos are copied from `assets/branding/` (the source of truth).

Routes: `/` landing page (sticky nav with active-section indicator, animated SVG hero, counting stats, six feature sections, six-agent ecosystem, scroll-revealed workflow, product preview from the mock data, trust section, final call to action and footer; the final call to action and footer are the only dark areas), `/login` demo sign-in (published demo credentials, no real authentication, session in `sessionStorage`), `/overview` and the other screens behind the demo sign-in. Light theme only; display type is Fraunces, UI type Inter, identifiers JetBrains Mono.

Replace `src/data/` and `src/app/DemoState.tsx` with the typed API client in Phase 11/12. No tests exist yet (Phase 12 task P12-09).
