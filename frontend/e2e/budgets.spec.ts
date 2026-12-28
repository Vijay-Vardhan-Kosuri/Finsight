import { test, expect } from "@playwright/test";

test.describe("Budgets E2E", () => {
  test("protects budgets route when unauthenticated", async ({ page }) => {
    await page.goto("/budgets");
    await expect(page).toHaveURL(/\/login/);
  });
});
