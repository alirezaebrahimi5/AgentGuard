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
];

await mkdir(OUT, { recursive: true });

const browser = await chromium.launch({ headless: true });
const context = await browser.newContext({
  viewport: { width: 1440, height: 900 },
  deviceScaleFactor: 2,
  colorScheme: "dark",
});

// Seed demo credentials before any app page loads.
await context.addInitScript(() => {
  localStorage.setItem("ag_api_url", "http://localhost:8000");
  localStorage.setItem("ag_api_key", "agk_demo_local_key");
  localStorage.setItem("theme", "dark");
});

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
