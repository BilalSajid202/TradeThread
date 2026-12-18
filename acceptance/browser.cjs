// Separate browser profile with trust limited to the local certificate's key.
const { chromium, expect } = require("../web/node_modules/@playwright/test");
const { createHash, X509Certificate } = require("node:crypto");
const fs = require("node:fs");
const { execFileSync } = require("node:child_process");
const cert = new X509Certificate(fs.readFileSync(".staging/localhost.pem"));
const pin = createHash("sha256")
  .update(cert.publicKey.export({ format: "der", type: "spki" }))
  .digest("base64");
const site = "https://127.0.0.1:9443";
async function test() {
  const browser = await chromium.launch({
    channel: "msedge",
    args: ["--ignore-certificate-errors-spki-list=" + pin],
  });
  try {
    const page = await browser.newPage();
    const faults = [];
    page.on("pageerror", (err) => faults.push(err.message));
    page.on("console", (msg) => {
      if (msg.type() === "error")
        console.error(
          msg.location().url.split("?")[0],
          msg.text().slice(0, 180),
        );
    });
    await page.goto(site);
    const name = "other-ali";
    if (Date.now() % 30000 > 26000)
      await new Promise((resolve) => setTimeout(resolve, 4200));
    const code = execFileSync(
      ".venv/Scripts/python.exe",
      [
        "-c",
        "import pyotp,json;print(pyotp.TOTP(json.load(open('.staging/identities.json'))['other-ali']['otp']).now())",
      ],
      { encoding: "utf8" },
    ).trim();
    await page.getByLabel("Staff ID").fill(name);
    await page
      .getByLabel("Password")
      .fill(fs.readFileSync(".staging/" + name + ".password", "utf8"));
    await page.getByLabel(/Authenticator code/).fill(code);
    await page.getByRole("button", { name: "Sign in" }).click();
    await expect(page.getByRole("heading", { name: "Order desk" })).toBeVisible(
      { timeout: 12000 },
    );
    const ref = "Staging " + Date.now();
    await page.getByLabel("Buyer").fill(ref);
    await page.getByLabel("Original message").fill("Two synthetic products");
    await page.getByLabel("Order note").fill("Web acceptance");
    await page.getByText("Save enquiry").click();
    await expect(page.getByRole("heading", { name: ref })).toBeVisible();
    await page.getByText("Add or revise product", { exact: true }).click();
    const panel = page
      .locator("details")
      .filter({ hasText: "Add or revise product" });
    for (const [sku, description] of [
      ["ABC", "Ball"],
      ["XYZ", "Training kit"],
    ]) {
      await panel.locator("[name=sku]").fill(sku);
      await panel.locator("[name=description]").fill(description);
      await panel.locator("[name=quantity]").fill("10");
      await panel.locator("[name=unit]").fill("piece");
      await panel.getByRole("button").click();
      await expect(
        page.getByText(sku + " · 10 piece", { exact: true }),
      ).toBeVisible();
    }
    await page.getByRole("button", { name: "Sign out" }).click();
    await expect(page.getByLabel("Staff ID")).toBeVisible();
    if (faults.length) throw Error(faults.join(", "));
    console.log("PASS staging browser: MFA, two product lines, sign out");
  } finally {
    await browser.close();
  }
}
test().catch((err) => {
  console.error(err.message);
  process.exitCode = 1;
});
