import { expect, test } from "@playwright/test";

import { signIn } from "./helpers";

const CLIENT_EMAIL = `Hi team,
We want to launch our new cold-brew coffee range in Bengaluru and increase trial among young professionals.
Our target audience is working professionals aged 22-35.
We need:
- 3 Instagram reels
- A launch landing page
Please keep to our brand colours (forest green and cream).
Deadline: assets live by 15 January 2027.
Budget is around INR 6 lakh.`;

test("AI assistant drafts a brief from a client email and the PM saves it", async ({ page }) => {
  // prj_004 has no brief in the seed data; its manager is pm2@agency.com.
  await signIn(page, "pm2@agency.com");
  await page.goto("/projects/prj_004/brief/new");

  const assistant = page.getByTestId("brief-assistant");
  await expect(assistant).toBeVisible();
  await assistant.locator("#client-email").fill(CLIENT_EMAIL);
  await assistant.getByRole("button", { name: "Draft brief" }).click();

  const result = page.getByTestId("brief-draft-result");
  await expect(result).toBeVisible();
  await expect(result).toContainText("Not in the email");

  await assistant.getByRole("button", { name: "Copy into the form" }).click();
  await expect(page.getByTestId("ai-applied-notice")).toBeVisible();
  await expect(page.locator("#deliverables")).toHaveValue(/3 Instagram reels/);
  await expect(page.locator("#budgetNotes")).toHaveValue(/6 lakh/);
  await expect(page.locator("#channels")).toHaveValue(/Instagram/);

  await page.getByRole("button", { name: "Create Brief" }).click();
  await expect(page).toHaveURL(/\/projects\/prj_004\/brief\/[^/]+$/);
});

test("team members do not see the AI assistant", async ({ page }) => {
  await signIn(page, "team@agency.com");
  await page.goto("/projects/prj_004/brief/new");
  await expect(page.getByText(/do not have permission to create briefs|Project not found/i)).toBeVisible();
  await expect(page.getByTestId("brief-assistant")).toHaveCount(0);
});
