import { test, expect } from "@playwright/test";

test.describe("Income E2E", () => {
  test("protects income route when unauthenticated", async ({ page }) => {
    await page.goto("/income");
    await expect(page).toHaveURL(/\/login/);
  });
});
