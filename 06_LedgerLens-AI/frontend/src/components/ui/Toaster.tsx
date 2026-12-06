import { useDemo } from "../../app/DemoState";

export function Toaster() {
  const { toasts } = useDemo();
  return (
    <div className="fixed bottom-4 right-4 z-[60] flex w-80 max-w-[calc(100vw-2rem)] flex-col gap-2" role="status" aria-live="polite">
      {toasts.map((t) => (
        <div key={t.id} className="rounded-lg border border-teal/40 bg-white px-4 py-3 text-sm text-navy shadow-lg">{t.text}</div>
      ))}
    </div>
  );
}
