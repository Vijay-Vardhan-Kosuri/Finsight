import { test, expect } from "@playwright/test";

test.describe("Transactions E2E", () => {
  test("protects transactions route when unauthenticated", async ({ page }) => {
    await page.goto("/transactions");
    await expect(page).toHaveURL(/\/login/);
  });
});
