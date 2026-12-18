import { test, expect } from "@playwright/test";
test.use({ channel: process.platform === "win32" ? "msedge" : "chromium" });
test("two editors see the same revision and keep a stale draft", async ({
  browser,
}) => {
  test.setTimeout(90000);
  const [a, b] = await Promise.all([browser.newPage(), browser.newPage()]);
  for (const [page, name] of [
    [a, "sara"],
    [b, "ali"],
  ] as const) {
    await page.goto("http://127.0.0.1:3000");
    await page.getByLabel("Staff ID").fill("sialkot-" + name);
    await page.getByLabel("Password").fill("demo");
    await page.getByText("Sign in", { exact: true }).click();
    await expect(page.getByText("Order desk")).toBeVisible();
  }
  const buyer = "Fixture " + Date.now();
  await a.getByLabel("Buyer").fill(buyer);
  await a.getByLabel("Original message").fill("1000 pieces");
  await a.getByLabel("Order note").fill("First");
  await a.getByText("Save enquiry").click();
  await b.getByRole("button", { name: buyer }).click({ timeout: 10000 });
  await b.getByLabel("Order note").fill("My draft");
  await a.getByLabel("Order note").fill("Updated");
  await a.getByText("Save revision").click();
  await expect(b.getByText(/Newer revision available/)).toContainText(
    "Updated",
  );
  await expect(b.getByLabel("Order note")).toHaveValue("My draft");
});
