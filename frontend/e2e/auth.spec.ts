import { expect, test } from "@playwright/test";

import { signIn } from "./helpers";

test("signed-out users are sent to sign in", async ({ page }) => {
  await page.goto("/projects");
  await expect(page).toHaveURL(/\/auth\/signin/);
});

test("wrong password shows an error and stays on sign in", async ({ page }) => {
  await page.goto("/auth/signin");
  await page.locator("#email").fill("pm@agency.com");
  await page.locator("#password").fill("not-the-password");
  await page.getByRole("button", { name: /sign in/i }).click();
  await expect(page.getByText(/invalid email or password/i)).toBeVisible();
  await expect(page).toHaveURL(/\/auth\/signin/);
});

test("project manager signs in and sees the dashboard", async ({ page }) => {
  await signIn(page, "pm@agency.com");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Vikram Patel");
});

test("settings page loads the profile through the server", async ({ page }) => {
  await signIn(page, "pm@agency.com");
  await page.goto("/settings");
  await expect(page.getByRole("textbox", { name: "Email" })).toHaveValue("pm@agency.com");
  await expect(page.getByRole("textbox", { name: "Name" })).toHaveValue("Vikram Patel");
});
