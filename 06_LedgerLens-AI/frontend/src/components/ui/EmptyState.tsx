import { Inbox } from "lucide-react";

export function EmptyState({ title, text }: { title: string; text?: string }) {
  return (
    <div className="flex flex-col items-center px-6 py-10 text-center">
      <Inbox className="mb-2 text-ink-2" size={28} aria-hidden />
      <p className="font-medium text-navy">{title}</p>
      {text && <p className="mt-1 max-w-sm text-sm text-ink-2">{text}</p>}
    </div>
  );
}
