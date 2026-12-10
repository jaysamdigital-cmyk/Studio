#!/usr/bin/env node
// consent_check.cjs - prove a built site loads no consent-requiring trackers before opt-in or after "Reject".
// NODE_PATH=$(npm root -g) node consent_check.cjs dist [--port 8877]
// Exit 1 if GA4/Meta/other ad trackers are requested before consent or after rejecting. Cookieless analytics are allowed.
const {chromium} = require('playwright'); const http = require('http'); const fs = require('fs'); const path = require('path');
const root = path.resolve(process.argv[2] || 'dist'); const port = +(process.argv[process.argv.indexOf('--port') + 1] || 8877) || 8877;
const TYPES = {'.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg'};
const srv = http.createServer((q, r) => { let f = path.join(root, decodeURIComponent(q.url.split('?')[0])); if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html');
  if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, {'content-type': TYPES[path.extname(f)] || 'application/octet-stream'}); r.end(fs.readFileSync(f)); }).listen(port);
const CONSENT = /googletagmanager\.com|google-analytics\.com|doubleclick\.net|connect\.facebook\.net|facebook\.com\/tr|analytics\.tiktok\.com|snap\.licdn\.com|hotjar\.com|clarity\.ms/;
const ANY = /^https?:\/\/(?!localhost|127\.0\.0\.1)/;
(async () => {
  const b = await chromium.launch(); const out = {}; let fail = false;
  async function run(name, act) {
    const ctx = await b.newContext({viewport: {width: 390, height: 844}}); const p = await ctx.newPage(); const hits = [];
    await p.route(ANY, (r) => { hits.push(new URL(r.request().url()).host); r.fulfill({status: 200, contentType: 'text/javascript', body: ''}); });
    await p.goto(`http://localhost:${port}/`); await p.waitForTimeout(500);
    const banner = await p.locator('#consent').isVisible().catch(() => false);
    if (act) await p.click(`[data-consent=${act}]`).catch(() => {});
    await p.waitForTimeout(500);
    const consentHits = [...new Set(hits)].filter((h) => CONSENT.test(h + '/'));
    out[name] = {banner, thirdParties: [...new Set(hits)], consentTrackers: consentHits};
    await ctx.close(); return consentHits;
  }
  const before = await run('before-choice');
  if (before.length) { fail = true; console.error('FAIL trackers before consent:', before); }
  if (out['before-choice'].banner) {
    const rej = await run('reject', 'reject'); if (rej.length) { fail = true; console.error('FAIL trackers after reject:', rej); }
    await run('accept', 'accept');
  }
  console.log(JSON.stringify(out, null, 1)); console.log(fail ? 'consent check: FAIL' : 'consent check: PASS');
  await b.close(); srv.close(); process.exit(fail ? 1 : 0);
})();
