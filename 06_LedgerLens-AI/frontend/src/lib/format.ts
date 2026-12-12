import type { Money } from "../types";

// Display formatting only. Values arrive as decimal strings and are never added or compared here.

// Grouped in the Indian style (12,34,567.00) by string handling, so no amount is rounded by a float.
export function formatInr(value: Money | null | undefined): string {
  const text = (value ?? "").trim();
  const m = /^(-?)(\d+)(?:\.(\d+))?$/.exec(text);
  if (!m) return text === "" ? "-" : text;
  const [, sign, whole, frac = ""] = m;
  const head = whole.slice(0, -3);
  const grouped = (head ? head.replace(/\B(?=(\d{2})+(?!\d))/g, ",") + "," : "") + whole.slice(-3);
  return `${sign}₹${grouped}.${(frac + "00").slice(0, 2)}`;
}

export function formatDate(iso: string): string {
  const d = new Date(iso + "T00:00:00");
  return d.toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" });
}

export const label = (s: string): string =>
  s.toLowerCase().split("_").map((w) => w.charAt(0).toUpperCase() + w.slice(1)).join(" ");

/** File size for the upload dialog (a byte count, not money). */
export function formatBytes(n: number): string {
  return n >= 1048576 ? `${(n / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(n / 1024))} KB`;
}
