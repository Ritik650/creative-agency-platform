import { expect, type Page } from "@playwright/test";

export const PASSWORD = "123456";

export async function signIn(page: Page, email: string) {
  await page.goto("/auth/signin");
  await page.locator("#email").fill(email);
  await page.locator("#password").fill(PASSWORD);
  await page.getByRole("button", { name: /sign in/i }).click();
  await expect(page).not.toHaveURL(/\/auth\/signin/);
}
