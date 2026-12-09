#!/usr/bin/env node
/*
 Render a social/ad graphic template to PNG/JPEG in many sizes.

 node render.mjs --template templates/announce.html --data post.json [--brand brand.json]
                 --sizes ig-portrait,story,linkedin [--out out/name] [--format png|jpeg] [--scale 1]

 Template = HTML with {{key}} placeholders (data.json) and CSS variables from brand.json:
   --bg --ink --accent --alt --text --on-accent --font-display --font-body --radius
 Elements with class "fit" get their font size reduced until they fit their box (no overflow).
 Each size renders with <body class="w-{width} h-{height} {orientation}"> so templates can adapt.
*/
import {createRequire} from 'module';
import fs from 'fs';
import path from 'path';
const require = createRequire(import.meta.url);
const {chromium} = require('playwright');

export const SIZES = {
  'ig-portrait': [1080, 1350], 'ig-square': [1080, 1080], 'story': [1080, 1920], 'reel-cover': [1080, 1920],
  'linkedin': [1200, 627], 'linkedin-square': [1200, 1200], 'x': [1600, 900], 'facebook': [1200, 630],
  'og': [1200, 630], 'youtube-thumb': [1280, 720], 'pinterest': [1000, 1500], 'tiktok-cover': [1080, 1920],
  'mrec': [300, 250], 'leaderboard': [728, 90], 'skyscraper': [160, 600], 'half-page': [300, 600],
  'mobile-banner': [320, 50], 'billboard': [970, 250], 'large-rect': [336, 280],
  'email-header': [1200, 400], 'a4-portrait': [2480, 3508],
};

const args = Object.fromEntries(process.argv.slice(2).reduce((acc, v, i, arr) => {
  if (v.startsWith('--')) acc.push([v.slice(2), arr[i + 1] && !arr[i + 1].startsWith('--') ? arr[i + 1] : true]);
  return acc;
}, []));
if (!args.template) { console.error('need --template'); process.exit(1); }
const tpl = fs.readFileSync(args.template, 'utf8');
const data = args.data ? JSON.parse(fs.readFileSync(args.data, 'utf8')) : {};
// resolve local image paths relative to the data file so templates can reference them
const dataDir = args.data ? path.dirname(path.resolve(args.data)) : process.cwd();
for (const k of ['image', 'logo', 'photo', 'background']) {
  if (data[k] && !/^(https?:|data:|file:)/.test(data[k])) data[k] = 'file://' + path.resolve(dataDir, data[k]);
}
const brand = args.brand ? JSON.parse(fs.readFileSync(args.brand, 'utf8')) : {};
const c = brand.colors || {};
const vars = {
  '--bg': c.bg || '#F6F3EE', '--ink': c.ink || '#141414', '--accent': c.accent || '#E4572E', '--alt': c.alt || '#2E4057',
  '--text': c.text || c.ink || '#141414', '--on-accent': c.on_accent || '#FFFFFF',
  '--accent-strong': c.accent_strong || c.accent || '#E4572E', '--accent-text': c.accent_text || c.accent || '#E4572E',
  '--font-display': `'${(brand.fonts || {}).display || 'Inter'}', 'Inter', system-ui, sans-serif`,
  '--font-body': `'${(brand.fonts || {}).body || 'Inter'}', 'Inter', system-ui, sans-serif`,
  '--radius': `${brand.radius ?? 12}px`,
};
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const fill = (html, d) => html
  .replace(/{{#each (\w+)}}([\s\S]*?){{\/each}}/g, (_, k, inner) => (d[k] || []).map((it, i) =>
    fill(inner, typeof it === 'object' ? {...it, index: i + 1} : {item: it, index: i + 1})).join(''))
  .replace(/{{#if (\w+)}}([\s\S]*?){{\/if}}/g, (_, k, inner) => (d[k] ? fill(inner, d) : ''))
  .replace(/{{{(\w+)}}}/g, (_, k) => d[k] ?? '')       // raw (trusted) HTML
  .replace(/{{(\w+)}}/g, (_, k) => esc(d[k] ?? ''));
const sizes = String(args.sizes || 'ig-square').split(',');
const outBase = args.out || path.join('out', path.basename(args.template, '.html'));
fs.mkdirSync(path.dirname(path.resolve(outBase)), {recursive: true});
const fmt = args.format || 'png';
const browser = await chromium.launch();
const baseDir = path.dirname(path.resolve(args.template));
for (const name of sizes) {
  const [w, h] = SIZES[name] || name.split('x').map(Number);
  const orient = w > h * 1.2 ? 'landscape' : h > w * 1.2 ? 'portrait' : 'square';
  const css = `:root{${Object.entries(vars).map(([k, v]) => `${k}:${v}`).join(';')};--w:${w}px;--h:${h}px;--u:${Math.min(w, h) / 100}px}`;
  let html = fill(tpl, {...data, brand_name: brand.name || data.brand_name || ''});
  html = html.replace('</head>', `<style>${css}</style></head>`)
             .replace(/<body([^>]*?)class="([^"]*)"/, `<body$1class="$2 w-${w} h-${h} ${orient} size-${name}"`);
  if (!/<body[^>]*class=/.test(html)) html = html.replace('<body', `<body class="w-${w} h-${h} ${orient} size-${name}"`);
  // write next to the template so relative assets (_base.css, fonts, images) resolve via file://
  const tmp = path.join(baseDir, `.render_${process.pid}_${name}.html`);
  fs.writeFileSync(tmp, html);
  const page = await browser.newPage({viewport: {width: w, height: h}, deviceScaleFactor: +(args.scale || 1)});
  page.on('console', (m) => { if (m.text().startsWith('fit:')) console.log(`  [${name}] ${m.text()}`); });
  await page.goto('file://' + tmp, {waitUntil: 'networkidle'});
  fs.unlinkSync(tmp);
  await page.evaluate(() => document.fonts.ready);
  const overflow = await page.evaluate(() => {
    // Shrink each .fit element (5% steps) while it, or any clipping ancestor, or the page overflows.
    const clipped = (el) => {
      // tolerance: tight line-heights let glyph ink exceed the line box by a few px
      const tol = parseFloat(getComputedStyle(el).fontSize) * 0.25;
      if (el.scrollWidth > el.clientWidth + 1 || el.scrollHeight > el.clientHeight + tol) { window.__fitWhy = 'self'; return true; }
      for (let a = el.parentElement; a; a = a.parentElement) {
        const cs = getComputedStyle(a);
        const clips = cs.overflow !== 'visible' || a === document.body;
        if (clips && (a.scrollHeight > a.clientHeight + 4 || a.scrollWidth > a.clientWidth + 1)) {
          window.__fitWhy = `${a.tagName}.${a.className} sw${a.scrollWidth}/cw${a.clientWidth} sh${a.scrollHeight}/ch${a.clientHeight}`;
          return true;
        }
      }
      const r = el.getBoundingClientRect();
      return r.bottom > innerHeight + 1 || r.right > innerWidth + 1;
    };
    for (const el of document.querySelectorAll('.fit')) {
      if (getComputedStyle(el).display === 'inline') el.style.display = 'block';
      let fs = parseFloat(getComputedStyle(el).fontSize);
      const start = fs;
      while (fs > 9 && clipped(el)) { fs *= 0.95; el.style.fontSize = fs + 'px'; }
      if (fs < start * 0.5) console.log(`fit: ${el.tagName} shrank ${start.toFixed(0)}->${fs.toFixed(0)}px; last overflow: ${window.__fitWhy || 'self'}`);
    }
    // report any element still poking outside the canvas
    return [...document.querySelectorAll('body *')].some((e) => {
      const r = e.getBoundingClientRect();
      return r.width && (r.right > innerWidth + 1 || r.bottom > innerHeight + 1);
    });
  });
  const file = `${outBase}_${name}.${fmt === 'jpeg' ? 'jpg' : 'png'}`;
  await page.screenshot({path: file, type: fmt, quality: fmt === 'jpeg' ? 90 : undefined, clip: {x: 0, y: 0, width: w, height: h}});
  console.log(`${overflow ? 'WARN overflow ' : ''}${file} (${w}x${h})`);
  await page.close();
}
await browser.close();
