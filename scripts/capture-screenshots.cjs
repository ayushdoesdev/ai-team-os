/**
 * Capture portfolio screenshots for README.
 * Usage: NODE_PATH=frontend/node_modules node scripts/capture-screenshots.cjs
 */
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");

const OUT = path.resolve(__dirname, "../docs/screenshots");
fs.mkdirSync(OUT, { recursive: true });

const BASE = process.env.BASE_URL || "http://127.0.0.1:3000";

async function shot(page, name, opts = {}) {
  await page.waitForTimeout(600);
  await page.screenshot({
    path: path.join(OUT, `${name}.png`),
    fullPage: opts.fullPage ?? false,
  });
  console.log("saved", name);
}

(async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({
    viewport: { width: 1440, height: 900 },
  });

  await page.goto(`${BASE}/login`, { waitUntil: "networkidle" });
  await shot(page, "01-login");

  await page.getByRole("button", { name: /demo workspace/i }).click();
  await page.waitForURL("**/dashboard**");
  await page.waitForTimeout(800);
  await shot(page, "02-dashboard");

  await page.goto(`${BASE}/projects/proj-1`, { waitUntil: "networkidle" });
  await page.waitForTimeout(500);
  await shot(page, "03-project");

  await page.goto(`${BASE}/projects/proj-1/board`, { waitUntil: "networkidle" });
  await page.waitForTimeout(500);
  await shot(page, "04-kanban");

  await page.goto(`${BASE}/chat/conv-1`, { waitUntil: "networkidle" });
  await page.waitForTimeout(500);
  await shot(page, "05-chat");

  await page.goto(`${BASE}/settings`, { waitUntil: "networkidle" });
  await page.waitForTimeout(500);
  await shot(page, "06-settings");

  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(`${BASE}/dashboard`, { waitUntil: "networkidle" });
  await page.waitForTimeout(500);
  await shot(page, "07-mobile");

  await browser.close();
  console.log("All screenshots written to", OUT);
})().catch((err) => {
  console.error(err);
  process.exit(1);
});
