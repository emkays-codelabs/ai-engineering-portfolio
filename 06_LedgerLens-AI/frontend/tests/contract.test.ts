// T-31 drift guard: every call the client can make must exist in the backend OpenAPI document,
// with the same method, and every money field in that document must be a string.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it, vi } from "vitest";
import { api } from "../src/api/client";

const spec = JSON.parse(readFileSync(join(import.meta.dirname, "openapi.json"), "utf-8")) as {
  paths: Record<string, Record<string, unknown>>;
  components: { schemas: Record<string, { properties?: Record<string, { type?: string }> }> };
};

function matches(template: string, concrete: string): boolean {
  const re = new RegExp("^" + template.replace(/\{[^}]+\}/g, "[^/]+") + "$");
  return re.test(concrete);
}

describe("API client against the backend OpenAPI document", () => {
  it("calls only endpoints and methods that exist", async () => {
    const seen: { method: string; path: string }[] = [];
    vi.stubGlobal("fetch", vi.fn(async (url: string, init?: RequestInit) => {
      seen.push({ method: (init?.method ?? "GET").toLowerCase(), path: new URL(url).pathname });
      return new Response("[]", { status: 200, headers: { "Content-Type": "application/json" } });
    }));
    const id = "00000000-0000-0000-0000-000000000000";
    const f = new File(["x"], "a.pdf", { type: "application/pdf" });
    try {
      await Promise.all([
      api.settings(), api.metrics(), api.metrics(id), api.runs(), api.run(id), api.startRun(f, f, "2026-04-01", "2026-04-30", false), api.resume(id),
      api.documents(id), api.transactions(id), api.tax(id), api.findings(id), api.reviewItems(id), api.decisions(id),
      api.decide(id, "EXCEPTION:1", "APPROVE", "Asha", ""), api.reports(id), api.makeReports(id),
    ]);
    } finally {
      vi.unstubAllGlobals();
    }
    expect(seen.length).toBe(16);
    for (const call of seen) {
      const hit = Object.entries(spec.paths).find(([tpl]) => matches(tpl, call.path));
      expect(hit, `${call.method} ${call.path} is not in the API`).toBeDefined();
      expect(Object.keys(hit![1]), `${call.method} ${call.path}`).toContain(call.method);
    }
  });

  it("builds the download link from a path the API really serves", () => {
    expect(Object.keys(spec.paths)).toContain("/api/v1/reports/{artifact_id}/download");
    expect(api.downloadUrl("/api/v1/reports/3/download")).toMatch(/\/api\/v1\/reports\/3\/download$/);
  });

  it("types every money field as a string, never a number", () => {
    const money = ["amount", "matched_amount", "invoice_tax", "booked_tax", "difference", "total_difference"];
    let checked = 0;
    for (const schema of Object.values(spec.components.schemas)) {
      for (const [name, prop] of Object.entries(schema.properties ?? {})) {
        if (money.includes(name)) {
          const anyOf = (prop as { anyOf?: { type?: string }[] }).anyOf;
          const types = anyOf ? anyOf.map((a) => a.type) : [prop.type];
          expect(types, name).not.toContain("number");
          expect(types, name).toContain("string");
          checked++;
        }
      }
    }
    expect(checked).toBeGreaterThanOrEqual(8);
  });
});
