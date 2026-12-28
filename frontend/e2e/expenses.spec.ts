import { test, expect } from "@playwright/test";

test.describe("Expenses E2E", () => {
  test("protects expenses route when unauthenticated", async ({ page }) => {
    await page.goto("/expenses");
    await expect(page).toHaveURL(/\/login/);
  });
});
