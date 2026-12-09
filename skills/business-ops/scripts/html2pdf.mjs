#!/usr/bin/env node
// HTML -> PDF with Chromium (A4, print backgrounds). Usage: node html2pdf.mjs in.html out.pdf [A4|Letter] [landscape]
import {createRequire} from 'module';
import path from 'path';
const require = createRequire(import.meta.url);
const {chromium} = require('playwright');
const [inp, out, format = 'A4', orient] = process.argv.slice(2);
const b = await chromium.launch();
const p = await b.newPage();
await p.goto('file://' + path.resolve(inp), {waitUntil: 'networkidle'});
await p.evaluate(() => document.fonts.ready);
await p.pdf({path: out, format, landscape: orient === 'landscape', printBackground: true, preferCSSPageSize: true});
await b.close();
console.log(`Wrote ${out}`);
