/**
 * Walk the buy-a-plan and help-centre journeys in a browser and screenshot each step.
 *
 * Signs in with a dev-mode code, so the backend must have dev mode on.
 * Usage: node scripts/shot-billing-help.mjs
 */

import { chromium } from "playwright";
import { mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const UI = process.env.UI_URL ?? "http://localhost:3000";
const API = process.env.API_URL ?? "http://127.0.0.1:8000";
const EMAIL = "billing-walkthrough@agentguard.dev";
// Anchored to the repo, not the shell's directory, so it lands in one place either way.
const OUT = join(dirname(fileURLToPath(import.meta.url)), "..", "docs", "screens");

mkdirSync(OUT, { recursive: true });

async function signIn(page) {
  const request = await fetch(`${API}/auth/login/request`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email: EMAIL }),
  });
  const { dev_code: code } = await request.json();
  if (!code) throw new Error("No dev code returned — is dev mode on?");

  const verify = await fetch(`${API}/auth/login/verify`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email: EMAIL, code }),
  });
  const { token } = await verify.json();
  if (!token) throw new Error("Sign-in failed");

  await page.goto(`${UI}/login`);
  await page.evaluate(
    ([t, api]) => {
      localStorage.setItem("ag_session_token", t);
      localStorage.setItem("ag_api_url", api);
    },
    [token, API],
  );
  return token;
}

async function shot(page, name) {
  await page.waitForTimeout(1200);
  await page.screenshot({ path: `${OUT}/${name}.png`, fullPage: true });
  console.log(`  ${name}.png`);
}

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
page.on("console", (m) => m.type() === "error" && console.log(`  [console] ${m.text()}`));

try {
  await signIn(page);

  console.log("Dashboard");
  await page.goto(`${UI}/dashboard`, { waitUntil: "networkidle" });
  await shot(page, "billing-01-dashboard");

  console.log("Plans");
  await page.goto(`${UI}/billing`, { waitUntil: "networkidle" });
  await shot(page, "billing-02-plans");

  console.log("Checkout");
  await page.getByRole("button", { name: /Upgrade to Pro/i }).click();
  await page.waitForURL(/\/billing\/checkout\//, { timeout: 15000 });
  await shot(page, "billing-03-checkout");

  console.log("Paying");
  await page.getByRole("button", { name: /Pay \$49/i }).click();
  await page.waitForURL(/\/billing(\?|$)/, { timeout: 15000 });
  await shot(page, "billing-04-upgraded");

  console.log("Dashboard on Pro");
  await page.goto(`${UI}/dashboard`, { waitUntil: "networkidle" });
  await shot(page, "billing-05-dashboard-pro");

  console.log("Help centre");
  await page.goto(`${UI}/help`, { waitUntil: "networkidle" });
  await shot(page, "help-01-index");

  await page.getByPlaceholder(/Search help/i).fill("api key");
  await shot(page, "help-02-search");

  await page.goto(`${UI}/help/dashboard-tour`, { waitUntil: "networkidle" });
  await shot(page, "help-03-tour");

  await page.goto(`${UI}/help/quickstart`, { waitUntil: "networkidle" });
  await shot(page, "help-04-quickstart");

  console.log("Resetting to Free");
  await page.goto(`${UI}/billing`, { waitUntil: "networkidle" });
  page.once("dialog", (d) => d.accept());
  await page.getByRole("button", { name: /Switch to Free/i }).click();
  await page.waitForTimeout(1500);

  console.log("\nDone.");
} catch (err) {
  console.error("\nFailed:", err.message);
  await page.screenshot({ path: `${OUT}/billing-failure.png`, fullPage: true });
  process.exitCode = 1;
} finally {
  await browser.close();
}
