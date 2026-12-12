import { defineConfig } from "@playwright/test";

// The base URL is supplied by tests/integration/test_browser_journey.py, which starts the API and
// serves a build of this app against it. Run that pytest file rather than this command directly.
export default defineConfig({
  testDir: "e2e",
  timeout: 120_000,
  reporter: [["list"]],
  use: { baseURL: process.env.E2E_BASE_URL ?? "http://127.0.0.1:4173", acceptDownloads: true },
});
