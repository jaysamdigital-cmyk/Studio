// preview.mjs - screenshots of a built email: desktop (640) and mobile (375) widths, full page.
// node preview.mjs dist/promo.html shots/ [--real-images]
// Remote images are replaced with labelled grey placeholders unless --real-images (cloud sandboxes can't fetch them).
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const { chromium } = require("playwright");   // resolved via NODE_PATH (CommonJS), like web-qa
import { mkdirSync } from "node:fs";
import { resolve, basename } from "node:path";
const [html, outDir = "shots", flag] = process.argv.slice(2);
if (!html) { console.error("usage: node preview.mjs email.html outdir [--real-images]"); process.exit(2); }
mkdirSync(outDir, { recursive: true });
const browser = await chromium.launch();
for (const [label, width] of [["desktop", 640], ["mobile", 375]]) {
  const page = await browser.newPage({ viewport: { width, height: 900 }, deviceScaleFactor: 1 });
  if (flag !== "--real-images") {
    await page.route(/^https?:\/\/.*\.(png|jpe?g|gif|webp|svg)(\?.*)?$/i, (route) => {
      const name = basename(new URL(route.request().url()).pathname);
      const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="${/logo/i.test(name) ? 240 : 675}">` +
        `<rect width="100%" height="100%" fill="#C9C9C9"/><text x="50%" y="50%" font-family="sans-serif" font-size="48" ` +
        `text-anchor="middle" dominant-baseline="middle" fill="#555">${name}</text></svg>`;
      route.fulfill({ status: 200, contentType: "image/svg+xml", body: svg });
    });
    await page.route(/fonts\.(googleapis|gstatic)\.com/, (r) => r.abort());
  }
  await page.goto("file://" + resolve(html));
  await page.waitForTimeout(300);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  const out = `${outDir}/${basename(html, ".html")}_${label}.png`;
  await page.screenshot({ path: out, fullPage: true });
  console.log(`${out}${overflow > 1 ? `  WARNING: ${overflow}px horizontal overflow` : ""}`);
  await page.close();
}
await browser.close();
