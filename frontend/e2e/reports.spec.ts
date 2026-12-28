import { test, expect } from "@playwright/test";

test.describe("Reports E2E", () => {
  test("protects reports route when unauthenticated", async ({ page }) => {
    await page.goto("/reports");
    await expect(page).toHaveURL(/\/login/);
  });
});
