// node test_harness.mjs : runs each script in a sandbox with mocked AdsApp / MailApp / UrlFetchApp / SpreadsheetApp / Utilities.
import vm from 'node:vm'; import fs from 'node:fs'; import assert from 'node:assert/strict';
const day = 864e5, fmt = (d, tz, p) => { const z = new Date(d); return p === 'd' ? String(z.getUTCDate()) : p === 'M' ? String(z.getUTCMonth() + 1) : p === 'yyyy' ? String(z.getUTCFullYear()) : z.toISOString().slice(0, 10); };
function run(file, searchRows, opts = {}) {
  const mails = [], sheets = {};
  const iter = rows => { let i = 0; return { hasNext: () => i < rows.length, next: () => rows[i++] }; };
  const sheet = name => (sheets[name] = sheets[name] || { rows: [], clear() { this.rows = []; }, appendRow(r) { this.rows.push(r); } });
  const ctx = {
    AdsApp: { currentAccount: () => ({ getName: () => 'Acme', getTimeZone: () => 'UTC', getCurrencyCode: () => 'GBP' }), search: q => iter(searchRows(q)) },
    MailApp: { sendEmail: (to, s, b) => mails.push({ to, s, b }) }, Logger: { log: m => (opts.log || []).push(m) },
    Utilities: { formatDate: fmt }, UrlFetchApp: { fetch: u => ({ getResponseCode: () => (opts.codes || {})[u] || 200 }) },
    SpreadsheetApp: { openByUrl: () => ({ getSheetByName: n => sheets[n], insertSheet: sheet }) }, Date, Math, Number, Object, String,
  };
  vm.createContext(ctx); vm.runInContext(fs.readFileSync(file, 'utf8') + (opts.config ? `\nObject.assign(CONFIG, ${JSON.stringify(opts.config)});` : '') + '\nmain();', ctx);
  return { mails, sheets };
}
// pacing: 1500 spent mid-month against 3000 is fine; 2900 is overspend
const mid = new Date(); const d = Number(fmt(mid, 'UTC', 'd'));
let r = run('budget_pacing.js', () => [{ metrics: { costMicros: String(3000e6 * (d - 0.5) / 30) } }], { config: { MIN_DAY: 0 } });
assert.equal(r.mails.length, 0, 'on pace should not alert');
r = run('budget_pacing.js', () => [{ metrics: { costMicros: String(3000e6 * 2 * (d - 0.5) / 30) } }], { config: { MIN_DAY: 0 } });
assert.equal(r.mails.length, 1); assert.match(r.mails[0].s, /over/);
// anomalies: yesterday clicks collapse to 10 vs usual 100
const y = new Date(Date.now() - day), rows = [];
for (let w = 0; w <= 4; w++) rows.push({ segments: { date: fmt(y.getTime() - w * 7 * day, 'UTC') }, metrics: { clicks: w ? 100 : 10, impressions: 1000, costMicros: 50e6, conversions: 5 } });
r = run('anomaly_alerts.js', () => rows); assert.equal(r.mails.length, 1); assert.match(r.mails[0].b, /clicks: 10\.00 vs usual 100/); assert.doesNotMatch(r.mails[0].b, /impressions/);
// link checker: one 404 among duplicates
r = run('link_checker.js', q => q.includes('ad_group_ad') ? [{ adGroupAd: { ad: { finalUrls: ['https://a.example/', 'https://a.example/#x'] } } }, { adGroupAd: { ad: { finalUrls: ['https://b.example/gone'] } } }]
  : [{ adGroupCriterion: { finalUrls: ['https://b.example/gone'] } }], { codes: { 'https://b.example/gone': 404 } });
assert.equal(r.mails.length, 1); assert.match(r.mails[0].b, /404 {2}https:\/\/b\.example\/gone/); assert.doesNotMatch(r.mails[0].b, /a\.example/);
// negatives: brand protected, low-cost skipped, sheet written
r = run('search_terms_negatives.js', () => [
  { searchTermView: { searchTerm: 'free plumbing course' }, campaign: { name: 'C' }, adGroup: { name: 'G' }, metrics: { clicks: 30, costMicros: 45e6 } },
  { searchTermView: { searchTerm: 'brandname reviews' }, campaign: { name: 'C' }, adGroup: { name: 'G' }, metrics: { clicks: 30, costMicros: 90e6 } },
  { searchTermView: { searchTerm: 'plumber jobs' }, campaign: { name: 'C' }, adGroup: { name: 'G' }, metrics: { clicks: 12, costMicros: 5e6 } }], { config: { SHEET_URL: 'x' } });
assert.equal(r.sheets.Negatives.rows.length, 2); assert.equal(r.sheets.Negatives.rows[1][0], 'free plumbing course'); assert.equal(r.mails.length, 1);
console.log('google-ads-scripts: all tests passed');
