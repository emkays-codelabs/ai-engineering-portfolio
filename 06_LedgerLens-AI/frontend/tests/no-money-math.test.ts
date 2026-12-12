// T-33: the UI displays server strings. Money is never added, compared or parsed outside the
// display formatter (src/lib/format.ts) and sort keys.
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

const root = join(import.meta.dirname, "..", "src");
function files(dir: string): string[] {
  return readdirSync(dir).flatMap((n) => {
    const p = join(dir, n);
    return statSync(p).isDirectory() ? files(p) : /\.(ts|tsx)$/.test(n) ? [p] : [];
  });
}
// The landing page shows invented marketing numbers from src/data and is outside the app screens.
const scope = files(root).filter((p) => !/[\\/](data|landing)[\\/]/.test(p) && !p.endsWith("format.ts"));

describe("no screen computes money", () => {
  it.each(scope.map((p) => [p.slice(root.length + 1), readFileSync(p, "utf-8")]))("%s", (_name, src) => {
    // Only the sort-key arrow is exempt (ordering is display-only); the rest of the line is checked.
    const code = String(src)
      .split("\n")
      .filter((l) => !l.trim().startsWith("//"))
      .join("\n")
      .replace(/sortValue:\s*\([^)]*\)\s*=>\s*[^,}]+/g, "");
    expect(code).not.toMatch(/parseFloat|parseInt\(\s*\w*amount/i);
    expect(code).not.toMatch(/\+\s*\w+\.(amount|total|tax|difference|matched)\b/i); // unary plus
    expect(code).not.toMatch(/\.(amount|total|difference)\s*[<>]=?\s*\S/i); // comparisons
    expect(code).not.toMatch(/\b(amount|total|tax|difference)\w*\.toFixed|toFixed\(/i);
    expect(code).not.toMatch(/Number\(\s*[\w.]*(amount|total|tax|difference|matched)/i);
    expect(code).not.toMatch(/\.reduce\([^)]*(amount|total)/i);
    expect(code).not.toMatch(/(amount|total|difference)\s*[-+*/]\s*\w*(amount|total|difference)/i);
  });
});
