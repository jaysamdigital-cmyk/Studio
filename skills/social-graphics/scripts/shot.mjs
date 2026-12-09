#!/usr/bin/env node
// Screenshot an HTML file or URL. Usage: node shot.mjs <file|url> <out.png> [width=1200] [height=0(full page)] [scale=1]
import {createRequire} from 'module';
const require = createRequire(import.meta.url);
const {chromium} = require('playwright');
import path from 'path';
const [src, out, w = '1200', h = '0', s = '1'] = process.argv.slice(2);
const url = /^https?:/.test(src) ? src : 'file://' + path.resolve(src);
const browser = await chromium.launch();
const page = await browser.newPage({viewport: {width: +w, height: +h || 800}, deviceScaleFactor: +s});
await page.goto(url, {waitUntil: 'networkidle'});
await page.evaluate(() => document.fonts.ready);
await page.screenshot({path: out, fullPage: !+h});
await browser.close();
console.log(`Wrote ${out}`);
