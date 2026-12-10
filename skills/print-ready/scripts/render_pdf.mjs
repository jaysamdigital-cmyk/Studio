#!/usr/bin/env node
// HTML -> PDF at an exact page size in mm (Chromium). node render_pdf.mjs in.html out.pdf <width_mm> <height_mm>
import {createRequire} from 'module'; import path from 'path';
const require = createRequire(import.meta.url); const {chromium} = require('playwright');
const [inp, out, w, h] = process.argv.slice(2);
const b = await chromium.launch(); const p = await b.newPage();
await p.goto('file://' + path.resolve(inp), {waitUntil: 'networkidle'});
await p.evaluate(() => document.fonts.ready);
await p.pdf({path: out, width: `${w}mm`, height: `${h}mm`, printBackground: true, margin: {top: 0, right: 0, bottom: 0, left: 0}, preferCSSPageSize: false});
await b.close();
