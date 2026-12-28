import { test, expect } from "@playwright/test";

test.describe("Authentication E2E", () => {
  test("displays login form and validates empty submission", async ({ page }) => {
    await page.goto("/login");
    await expect(page.getByRole("heading", { name: /sign in to finsight/i })).toBeVisible();
    await page.getByRole("button", { name: /sign in/i }).click();
    await expect(page.getByText(/valid email address/i)).toBeVisible();
  });

  test("navigates to registration and forgot password pages", async ({ page }) => {
    await page.goto("/login");
    await page.getByRole("link", { name: /create an account/i }).click();
    await expect(page).toHaveURL(/\/register/);
    await page.getByRole("link", { name: /sign in/i }).click();
    await page.getByRole("link", { name: /forgot password/i }).click();
    await expect(page).toHaveURL(/\/forgot-password/);
  });
});
