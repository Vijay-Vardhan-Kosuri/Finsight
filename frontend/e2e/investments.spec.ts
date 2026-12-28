import { test, expect } from "@playwright/test";

test.describe("Investments E2E", () => {
  test("protects investments route when unauthenticated", async ({ page }) => {
    await page.goto("/investments");
    await expect(page).toHaveURL(/\/login/);
  });
});
