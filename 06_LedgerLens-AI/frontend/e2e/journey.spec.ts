// T-35: the reviewer's whole journey in a real browser against a real API and database.
import { expect, test } from "@playwright/test";
import { join } from "node:path";

const material = join(import.meta.dirname, "..", "..", "material");

test("upload, review, continue, download", async ({ page }) => {
  // No login system: only a reviewer name is asked for.
  await page.goto("/login");
  await page.getByLabel("Reviewer name").fill("Browser Reviewer");
  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page).toHaveURL(/overview/);

  await page.goto("/audit-runs");
  await page.getByRole("button", { name: "Start audit" }).click();
  await page.getByLabel("Bank statement (PDF)").setInputFiles(join(material, "02_Synthetic_Bank_Statement.pdf"));
  await page.getByLabel("Vendor invoices (PDF)").setInputFiles(join(material, "03_Synthetic_Vendor_Invoices.pdf"));
  await page.getByRole("button", { name: "Start run" }).click();

  // The run executes in the background; the screen polls until it waits for a person.
  await expect(page.getByText("Waiting For Review").first()).toBeVisible({ timeout: 60_000 });
  const stats = page.locator("dl").filter({ hasText: "Open findings" });
  await expect(stats.getByText("Findings", { exact: true }).locator("xpath=following-sibling::dd")).toHaveText("8");

  // The oracle's tax difference is shown exactly as the server computed it.
  await page.goto("/tax-intelligence");
  await expect(page.getByText("₹1,000.00").first()).toBeVisible();
  await expect(page.getByText("Tax mismatch").first()).toBeVisible();

  await page.goto("/human-review");
  for (let n = 0; n < 8; n++) {
    await page.getByRole("button", { name: "Approve", exact: true }).click();
    await expect(page.getByLabel(/Reviewer name/)).toHaveValue("Browser Reviewer");
    await page.getByRole("button", { name: /Confirm approve/ }).click();
    await expect(page.getByRole("dialog")).toHaveCount(0);
  }
  await expect(page.getByText("Queue is empty")).toBeVisible();
  await expect(page.getByText("by Browser Reviewer").first()).toBeVisible();

  await page.goto("/audit-runs");
  await page.getByRole("button", { name: "Continue run" }).click();
  await expect(page.getByText("Completed", { exact: true }).first()).toBeVisible({ timeout: 60_000 });

  await page.goto("/reports");
  const links = page.getByRole("link", { name: "Download" });
  await expect(links).toHaveCount(2);
  for (let i = 0; i < 2; i++) {
    const [dl] = await Promise.all([page.waitForEvent("download"), links.nth(i).click()]);
    expect(dl.suggestedFilename()).toMatch(/audit_report_[0-9a-f]+\.(csv|pdf)$/);
  }
});
