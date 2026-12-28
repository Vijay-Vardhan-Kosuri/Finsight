import { test, expect } from "@playwright/test";

test.describe("RBAC Admin E2E", () => {
  test("protects admin user management route when unauthenticated", async ({ page }) => {
    await page.goto("/admin/users");
    await expect(page).toHaveURL(/\/login/);
  });
});
