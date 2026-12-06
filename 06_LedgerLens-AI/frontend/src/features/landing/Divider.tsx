// Ledger-style section divider: a fine rule with a teal diamond.
export function Divider() {
  return (
    <div role="separator" aria-hidden className="mx-auto flex max-w-6xl items-center gap-4 px-4">
      <span className="h-px flex-1 bg-gradient-to-r from-transparent via-line to-line" />
      <span className="flex items-center gap-1.5"><span className="h-1.5 w-1.5 rotate-45 bg-teal/50" /><span className="h-2.5 w-2.5 rotate-45 bg-teal" /><span className="h-1.5 w-1.5 rotate-45 bg-teal/50" /></span>
      <span className="h-px flex-1 bg-gradient-to-l from-transparent via-line to-line" />
    </div>
  );
}
