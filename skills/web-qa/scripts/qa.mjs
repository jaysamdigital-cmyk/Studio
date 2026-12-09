#!/usr/bin/env node
/*
 Website QA: crawl a site (URL or local build dir) and report problems.

 node qa.mjs <url|dist-dir> [--pages 25] [--out qa-report] [--widths 375,768,1440] [--no-shots]

 Per page: full-page screenshots per width, console errors, failed/4xx/5xx requests, broken internal links,
 axe-core WCAG 2.2 AA violations, LCP / CLS / transfer size / request count, missing <title>/<h1>/alt,
 horizontal overflow on mobile. Writes <out>/report.md + report.json + screenshots. Exit code 1 if serious issues.
*/
import {createRequire} from 'module';
import fs from 'fs';
import path from 'path';
import http from 'http';
const require = createRequire(import.meta.url);
const {chromium} = require('playwright');
const axeSource = fs.readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8');

const argv = process.argv.slice(2);
const opt = (k, d) => { const i = argv.indexOf('--' + k); return i >= 0 ? argv[i + 1] : d; };
const target = argv[0];
if (!target) { console.error('usage: qa.mjs <url|dir> [--pages N] [--out dir]'); process.exit(2); }
const maxPages = +opt('pages', 25);
const out = opt('out', 'qa-report');
const widths = opt('widths', '375,768,1440').split(',').map(Number);
const shots = !argv.includes('--no-shots');
fs.mkdirSync(out, {recursive: true});

// Serve a local build directory if given a path
let base = target, server;
if (!/^https?:/.test(target)) {
  const root = path.resolve(target);
  const types = {'.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript', '.png': 'image/png', '.jpg': 'image/jpeg',
    '.svg': 'image/svg+xml', '.webp': 'image/webp', '.ico': 'image/x-icon', '.xml': 'application/xml', '.txt': 'text/plain', '.json': 'application/json', '.woff2': 'font/woff2'};
  server = http.createServer((req, res) => {
    let p = decodeURIComponent(new URL(req.url, 'http://x').pathname);
    let f = path.join(root, p);
    if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html');
    if (!fs.existsSync(f) && fs.existsSync(f + '.html')) f += '.html';
    if (!fs.existsSync(f)) { res.writeHead(404, {'content-type': 'text/html'}); res.end(fs.existsSync(path.join(root, '404.html')) ? fs.readFileSync(path.join(root, '404.html')) : 'not found'); return; }
    res.writeHead(200, {'content-type': types[path.extname(f)] || 'application/octet-stream'}); res.end(fs.readFileSync(f));
  });
  await new Promise((r) => server.listen(0, '127.0.0.1', r));
  base = `http://127.0.0.1:${server.address().port}/`;
}
const origin = new URL(base).origin;
const browser = await chromium.launch();
const queue = [new URL(base).href], seen = new Set(queue), results = [];
const linkStatus = new Map();

async function checkLink(ctx, href) {
  if (linkStatus.has(href)) return linkStatus.get(href);
  let status;
  try { const r = await ctx.request.get(href, {maxRedirects: 5, timeout: 15000}); status = r.status(); }
  catch (e) { status = 'ERR ' + e.message.split('\n')[0]; }
  linkStatus.set(href, status); return status;
}

while (queue.length && results.length < maxPages) {
  const url = queue.shift();
  const r = {url, issues: [], metrics: {}, shots: []};
  const ctx = await browser.newContext({viewport: {width: widths[widths.length - 1], height: 900}});
  const page = await ctx.newPage();
  const failed = [];
  page.on('console', (m) => { if (m.type() === 'error') r.issues.push({sev: 'serious', type: 'console', msg: m.text().slice(0, 300)}); });
  page.on('pageerror', (e) => r.issues.push({sev: 'serious', type: 'js-error', msg: e.message.slice(0, 300)}));
  page.on('requestfailed', (q) => failed.push(`${q.failure()?.errorText} ${q.url()}`));
  page.on('response', (s) => { if (s.status() >= 400) failed.push(`${s.status()} ${s.url()}`); });
  await page.addInitScript(() => {
    window.__lcp = 0; window.__cls = 0;
    new PerformanceObserver((l) => { for (const e of l.getEntries()) window.__lcp = e.startTime; }).observe({type: 'largest-contentful-paint', buffered: true});
    new PerformanceObserver((l) => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__cls += e.value; }).observe({type: 'layout-shift', buffered: true});
  });
  let resp;
  try { resp = await page.goto(url, {waitUntil: 'networkidle', timeout: 45000}); }
  catch (e) { r.issues.push({sev: 'critical', type: 'load', msg: e.message.split('\n')[0]}); results.push(r); await ctx.close(); continue; }
  r.status = resp?.status();
  if (r.status >= 400) r.issues.push({sev: 'critical', type: 'http', msg: `page returned ${r.status}`});
  await page.waitForTimeout(500);
  const m = await page.evaluate(() => {
    const nav = performance.getEntriesByType('navigation')[0];
    const res = performance.getEntriesByType('resource');
    const bytes = res.reduce((a, x) => a + (x.transferSize || x.encodedBodySize || 0), 0) + (nav?.transferSize || nav?.encodedBodySize || 0);
    return {
      lcp_ms: Math.round(window.__lcp), cls: +window.__cls.toFixed(3), requests: res.length + 1, kb: Math.round(bytes / 1024),
      title: document.title, desc: document.querySelector('meta[name=description]')?.content || '',
      h1: [...document.querySelectorAll('h1')].map((h) => h.textContent.trim()).slice(0, 3),
      imgsNoAlt: [...document.images].filter((i) => !i.hasAttribute('alt')).map((i) => i.src).slice(0, 10),
      bigImgs: [...document.images].filter((i) => i.naturalWidth > 2.2 * i.clientWidth && i.clientWidth > 0).map((i) => `${i.src} ${i.naturalWidth}px shown at ${i.clientWidth}px`).slice(0, 10),
      links: [...document.querySelectorAll('a[href]')].map((a) => a.href),
      lang: document.documentElement.lang,
    };
  });
  r.metrics = {lcp_ms: m.lcp_ms, cls: m.cls, requests: m.requests, kb: m.kb};
  if (!m.title) r.issues.push({sev: 'serious', type: 'seo', msg: 'missing <title>'});
  if (!m.desc) r.issues.push({sev: 'moderate', type: 'seo', msg: 'missing meta description'});
  if (m.h1.length !== 1) r.issues.push({sev: 'moderate', type: 'seo', msg: `${m.h1.length} <h1> elements (want 1)`});
  if (!m.lang) r.issues.push({sev: 'serious', type: 'a11y', msg: '<html> has no lang'});
  m.imgsNoAlt.forEach((s) => r.issues.push({sev: 'serious', type: 'a11y', msg: `img without alt: ${s}`}));
  m.bigImgs.forEach((s) => r.issues.push({sev: 'minor', type: 'perf', msg: `oversized image: ${s}`}));
  if (m.lcp_ms > 2500) r.issues.push({sev: 'moderate', type: 'perf', msg: `LCP ${m.lcp_ms} ms (> 2.5 s, local/no throttling)`});
  if (m.cls > 0.1) r.issues.push({sev: 'moderate', type: 'perf', msg: `CLS ${m.cls} (> 0.1)`});
  if (m.kb > 2500) r.issues.push({sev: 'moderate', type: 'perf', msg: `page weight ${m.kb} KB`});
  failed.forEach((f) => r.issues.push({sev: 'serious', type: 'request', msg: f.slice(0, 300)}));
  // accessibility
  await page.addScriptTag({content: axeSource});
  const axe = await page.evaluate(async () => (await window.axe.run(document, {runOnly: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa', 'best-practice']})).violations
    .map((v) => ({id: v.id, impact: v.impact, help: v.help, nodes: v.nodes.length, target: v.nodes[0]?.target?.join(' ')})));
  axe.forEach((v) => r.issues.push({sev: v.impact === 'critical' || v.impact === 'serious' ? 'serious' : 'moderate', type: 'a11y',
    msg: `${v.id}: ${v.help} (${v.nodes}x, e.g. ${v.target})`}));
  // responsive screenshots + horizontal overflow
  const slug = (new URL(url).pathname.replace(/\/$/, '').replace(/[^\w]+/g, '_') || 'home').replace(/^_/, '') || 'home';
  for (const w of widths) {
    await page.setViewportSize({width: w, height: 900});
    await page.waitForTimeout(200);
    const ov = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
    if (ov > 2) r.issues.push({sev: 'serious', type: 'layout', msg: `horizontal overflow ${ov}px at ${w}px wide`});
    if (shots) { const f = `${slug}_${w}.png`; await page.screenshot({path: path.join(out, f), fullPage: true}); r.shots.push(f); }
  }
  // links
  for (const href of new Set(m.links)) {
    const u = new URL(href); u.hash = '';
    if (!/^https?:/.test(u.protocol)) continue;
    const same = u.origin === origin;
    const st = await checkLink(ctx, u.href);
    if (typeof st !== 'number' || st >= 400) r.issues.push({sev: same ? 'serious' : 'moderate', type: 'link', msg: `${st} -> ${u.href}`});
    if (same && !seen.has(u.href) && !/\.(png|jpe?g|pdf|zip|xml|txt|webp|svg|ico)$/i.test(u.pathname)) { seen.add(u.href); queue.push(u.href); }
  }
  results.push(r);
  console.log(`${r.issues.length ? '✗' : '✓'} ${url}  issues=${r.issues.length} LCP=${m.lcp_ms}ms CLS=${m.cls} ${m.kb}KB`);
  await ctx.close();
}
await browser.close();
server?.close();

const all = results.flatMap((r) => r.issues.map((i) => ({...i, url: r.url})));
const count = (s) => all.filter((i) => i.sev === s).length;
let md = `# Website QA report\n\nTarget: ${target}  \nPages checked: ${results.length}  \nIssues: ${count('critical')} critical, ${count('serious')} serious, ${count('moderate')} moderate, ${count('minor')} minor\n\n`;
md += '| page | status | LCP ms | CLS | KB | requests | issues |\n|---|---|---|---|---|---|---|\n';
for (const r of results) md += `| ${new URL(r.url).pathname} | ${r.status ?? '-'} | ${r.metrics.lcp_ms ?? '-'} | ${r.metrics.cls ?? '-'} | ${r.metrics.kb ?? '-'} | ${r.metrics.requests ?? '-'} | ${r.issues.length} |\n`;
for (const r of results.filter((x) => x.issues.length)) {
  md += `\n## ${r.url}\n\n` + r.issues.sort((a, b) => ['critical', 'serious', 'moderate', 'minor'].indexOf(a.sev) - ['critical', 'serious', 'moderate', 'minor'].indexOf(b.sev))
    .map((i) => `- **${i.sev}** [${i.type}] ${i.msg}`).join('\n') + '\n';
}
md += '\nMetrics are measured locally without network/CPU throttling; confirm with PageSpeed Insights / CrUX field data for client reporting.\n';
fs.writeFileSync(path.join(out, 'report.md'), md);
fs.writeFileSync(path.join(out, 'report.json'), JSON.stringify(results, null, 1));
console.log(`\nReport: ${path.join(out, 'report.md')}  (${count('critical')} critical, ${count('serious')} serious)`);
process.exit(count('critical') + count('serious') > 0 ? 1 : 0);
