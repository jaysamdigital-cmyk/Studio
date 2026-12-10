#!/usr/bin/env node
// Measure CSS selectors in an HTML UI fragment at its native size -> fractions [x, y, w, h] of the screen.
// node measure.mjs fragment.html <w> <h> '<json array of selectors>'
import {createRequire} from 'module'; import fs from 'fs'; import path from 'path';
const require = createRequire(import.meta.url); const {chromium} = require('playwright');
const [frag, w, h, sels] = process.argv.slice(2); const W = +w, H = +h;
const b = await chromium.launch(); const p = await b.newPage({viewport: {width: W, height: H}});
await p.setContent(`<html><head><base href="file://${path.dirname(path.resolve(frag))}/"><style>html,body{margin:0}</style></head><body><div style="width:${W}px;height:${H}px;overflow:hidden">${fs.readFileSync(frag, 'utf8')}</div></body></html>`, {waitUntil: 'networkidle'});
await p.evaluate(() => document.fonts.ready);
const out = {};
for (const s of JSON.parse(sels)) {
  const r = await p.evaluate(sel => { const e = document.querySelector(sel); if (!e) return null; const b = e.getBoundingClientRect(); return [b.x, b.y, b.width, b.height]; }, s);
  out[s] = r && [r[0] / W, r[1] / H, r[2] / W, r[3] / H];
}
console.log(JSON.stringify(out)); await b.close();
