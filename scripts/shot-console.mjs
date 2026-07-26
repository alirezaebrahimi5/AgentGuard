// Walks the platform console in a real browser: login, overview, users, plans, settings.
// Proves the separation too — a customer session must bounce off /platform.
import { chromium } from "playwright";
import { mkdirSync } from "node:fs";

const APP = process.env.APP_URL ?? "http://localhost:3000";
const API = process.env.API_URL ?? "http://127.0.0.1:8000";
const EMAIL = process.env.ADMIN_EMAIL ?? "owner@agentguard.dev";
const PASSWORD = process.env.ADMIN_PASSWORD ?? "agentguard-admin";
const OUT = "docs/screenshots";

mkdirSync(OUT, { recursive: true });

const problems = [];
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
page.on("pageerror", (e) => problems.push(`pageerror: ${e.message}`));
page.on("console", (m) => {
  if (m.type() === "error") problems.push(`console: ${m.text()}`);
});

async function shot(name) {
  await page.waitForTimeout(900);
  await page.screenshot({ path: `${OUT}/${name}.png`, fullPage: true });
  console.log(`  saved ${name}.png`);
}

console.log("1. console login page");
await page.goto(`${APP}/platform/login`, { waitUntil: "networkidle" });
await shot("console-1-login");

console.log("2. signing in");
await page.fill("#email", EMAIL);
await page.fill("#password", PASSWORD);
await page.click('button[type="submit"]');
await page.waitForURL(/\/platform(\/password)?$/, { timeout: 15000 });
console.log(`  landed on ${new URL(page.url()).pathname}`);
await shot("console-2-after-login");

// A fresh install lands on the forced password change, and nothing else opens until it is
// done. Walk it the way an operator would. The shipped default cannot be restored
// afterwards — the server refuses to accept it as a new password, which is the point — so
// the replacement is announced instead of quietly left behind. On every later run the
// account is no longer forced, this block is skipped, and the script is idempotent.
const NEW_PASSWORD = process.env.NEW_PASSWORD ?? "agentguard-operator-1";
let rotatedTo = null;
if (page.url().endsWith("/platform/password")) {
  console.log("3. forced password change");
  await page.fill("#current", PASSWORD);
  await page.fill("#next", NEW_PASSWORD);
  await page.fill("#confirm", NEW_PASSWORD);
  await page.click('button[type="submit"]');
  await page.waitForURL(/\/platform$/, { timeout: 15000 });
  rotatedTo = NEW_PASSWORD;
}

console.log("4. overview");
await page.goto(`${APP}/platform`, { waitUntil: "networkidle" });
await shot("console-3-overview");

for (const [slug, name] of [
  ["users", "console-4-users"],
  ["plans", "console-5-plans"],
  ["settings", "console-6-settings"],
]) {
  console.log(`5. ${slug}`);
  await page.goto(`${APP}/platform/${slug}`, { waitUntil: "networkidle" });
  await shot(name);
}

console.log("6. a customer session must not reach the console");
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
const customer = await ctx.newPage();
const req = await customer.request.post(`${API}/auth/login/request`, {
  data: { email: "test@agentguard.dev" },
});
const { dev_code: code } = await req.json();
if (code) {
  const ver = await customer.request.post(`${API}/auth/login/verify`, {
    data: { email: "test@agentguard.dev", code },
  });
  const { token } = await ver.json();
  await customer.goto(APP);
  await customer.evaluate((t) => localStorage.setItem("ag_session_token", t), token);
  await customer.goto(`${APP}/platform`, { waitUntil: "networkidle" });
  await customer.waitForTimeout(1200);
  const path = new URL(customer.url()).pathname;
  if (path === "/platform/login") {
    console.log("  redirected to /platform/login as expected");
  } else {
    problems.push(`customer session reached ${path} instead of /platform/login`);
  }
  await customer.screenshot({ path: `${OUT}/console-7-customer-blocked.png` });
} else {
  console.log("  skipped (dev mode off)");
}

await browser.close();

if (rotatedTo) {
  console.log(
    `\nNOTE: the console was on the shipped default, so this run replaced it.` +
      `\n      ${EMAIL} now signs in with "${rotatedTo}".` +
      `\n      The default cannot be restored — the server refuses to accept it.`,
  );
}

if (problems.length) {
  console.log("\nProblems:");
  problems.forEach((p) => console.log(`  - ${p}`));
  process.exit(1);
}
console.log("\nConsole walkthrough clean.");
