/**
 * Capture README screenshots from a running local stack.
 *
 *   cd scripts && npm i playwright@1.49.1 && npx playwright install chromium
 *   node capture-screenshots.mjs
 *
 * Requires API :8000 and frontend :3000 (docker compose or make api/frontend).
 */
import { chromium } from "playwright";
import { mkdir } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.join(__dirname, "..", "docs", "screenshots");
const BASE = process.env.AG_BASE_URL ?? "http://localhost:3000";

const PAGES = [
  { name: "01-landing", path: "/", wait: 2500, fullPage: false },
  { name: "02-dashboard", path: "/dashboard", wait: 2000 },
  { name: "03-agents", path: "/agents", wait: 2000 },
  { name: "04-runs", path: "/runs", wait: 2500 },
  { name: "05-policies", path: "/policies", wait: 2000 },
  { name: "06-analytics", path: "/analytics", wait: 2500 },
  { name: "07-replay", path: "/replay", wait: 2000 },
  { name: "08-audit", path: "/audit", wait: 2000 },
  { name: "09-settings", path: "/settings", wait: 1500 },
  // The platform console is a separate product behind a password login, and this
  // customer session cannot open it. See scripts/shot-console.mjs.
];

await mkdir(OUT, { recursive: true });

const browser = await chromium.launch({ headless: true });
const context = await browser.newContext({
  viewport: { width: 1440, height: 900 },
  deviceScaleFactor: 2,
  colorScheme: "dark",
});

// Sign in the way a person does, then hand the session to the browser. Needs dev mode
// on (the owner console toggle) so the code comes back in the response.
const API = process.env.AGENTGUARD_API_URL ?? "http://localhost:8000";
const EMAIL = process.env.AGENTGUARD_OWNER_EMAIL ?? "owner@agentguard.dev";

async function signIn() {
  const requested = await fetch(`${API}/auth/login/request`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email: EMAIL }),
  }).then((r) => r.json());

  if (!requested.dev_code) {
    throw new Error(
      `Cannot sign in as ${EMAIL}: dev mode is off, so no code was returned. ` +
        "Enable it at /platform, or set AG_SESSION_TOKEN yourself.",
    );
  }
  const verified = await fetch(`${API}/auth/login/verify`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email: EMAIL, code: requested.dev_code }),
  }).then((r) => r.json());
  return verified.token;
}

const sessionToken = process.env.AG_SESSION_TOKEN ?? (await signIn());

// addInitScript runs inside the page, so the token has to be passed in explicitly.
await context.addInitScript(
  ([apiUrl, token]) => {
    localStorage.setItem("ag_api_url", apiUrl);
    localStorage.setItem("ag_session_token", token);
    localStorage.setItem("theme", "dark");
  },
  [API, sessionToken],
);

const page = await context.newPage();

for (const shot of PAGES) {
  const url = `${BASE}${shot.path}`;
  console.log(`Capturing ${shot.name} ← ${url}`);
  await page.goto(url, { waitUntil: "networkidle", timeout: 60000 });
  await page.waitForTimeout(shot.wait);
  // Dismiss any toast noise
  await page.keyboard.press("Escape").catch(() => {});
  const file = path.join(OUT, `${shot.name}.png`);
  await page.screenshot({
    path: file,
    fullPage: Boolean(shot.fullPage),
    type: "png",
  });
  console.log(`  → ${file}`);
}

await browser.close();
console.log("Done.");
