// Runs each Code-node script as n8n would (an async function body with $input), outside n8n.
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
const dir = new URL('../code/', import.meta.url);
const run = async (file, items) => {
  const body = readFileSync(new URL(file, dir), 'utf8');
  const fn = new Function('$input', `return (async () => {${body}\n})();`);
  return fn({ all: () => items.map(json => ({ json })) });
};

// --- lead_validate
const good = { body: { name: 'Priya Shah', email: ' Priya@Example.co.uk ', phone: '+44 (0)113 496 0000', company: 'Northfield Coffee',
  message: 'We need a new site and a local SEO push before spring, around 8 pages plus a booking form for tastings.',
  service: 'Website', budget: '£5k-£10k', consent: 'on' }, query: { utm_source: 'google', utm_campaign: 'brand' }, headers: { referer: 'https://example.com/contact' } };
let [r] = await run('lead_validate.js', [good]);
assert.equal(r.json.valid, true, r.json.errors.join());
assert.equal(r.json.lead.email, 'priya@example.co.uk');
assert.equal(r.json.crm.firstname, 'Priya'); assert.equal(r.json.crm.lastname, 'Shah');
assert.equal(r.json.tier, 'hot'); assert.match(r.json.slackText, /:fire: New hot lead/);
assert.equal(r.json.lead.source, 'google'); assert.equal(r.json.lead.phone, '+4401134960000');
const bad = await run('lead_validate.js', [
  { body: { ...good.body, website_url: 'http://spam' } },
  { body: { name: '', email: 'nope', consent: false } },
  { body: { ...good.body, message: 'Cheap SEO backlinks package!!' } },
]);
assert.deepEqual(bad.map(x => x.json.valid), [false, false, false]);
assert.ok(bad[0].json.errors.includes('honeypot'));
assert.deepEqual(bad[1].json.errors, ['name required', 'valid email required', 'consent required']);
assert.ok(bad[2].json.errors.includes('spam'));
assert.ok(!(await run('lead_validate.js', [{ body: { name: 'A\u0000B', email: 'a@b.io', consent: true } }]))[0].json.lead.name.includes('\u0000'));

// --- weekly_report (GA4 runReport shape with two date ranges)
const row = (rng, vals) => ({ dimensionValues: [{ value: `date_range_${rng}` }], metricValues: vals.map(v => ({ value: String(v) })) });
const [w] = await run('weekly_report.js', [{ client: { name: 'Northfield <Coffee>', reviewer: 'am@agency.test', contact: 'Sam', ga4_property: '123' },
  report: { rows: [row(0, [1200, 900, 30, 0.61]), row(1, [1000, 950, 30, 0.6])] } }]);
assert.equal(w.json.to, 'am@agency.test');
assert.match(w.json.subject, /^\[Draft\]/);
assert.match(w.json.html, /Northfield &lt;Coffee&gt;/);            // escaped
assert.match(w.json.text, /Sessions: 1,200 \(\+20\.0%\)/);
assert.match(w.json.text, /Users: 900 \(-5\.3%\)/);
assert.match(w.json.text, /Key events: 30 \(\+0\.0%\)/);
assert.match(w.json.text, /Engagement rate: 61\.0%/);
const [empty] = await run('weekly_report.js', [{ client: { name: 'X' }, report: {} }]);
assert.match(empty.json.text, /Sessions: 0 \(n\/a\)/);

// --- social_prepare
const [ok] = await run('social_prepare.js', [{ body: { client: 'Northfield', platform: 'LinkedIn', text: 'Spring menu is live. #coffee', publish_at: '2026-12-14T09:00:00Z' } }]);
assert.equal(ok.json.ok, true, ok.json.problems.join());
assert.match(ok.json.approvalMessage, /Mon, 14 Dec 2026 09:00:00 GMT/);
const [no] = await run('social_prepare.js', [{ client: 'N', platform: 'x', text: 'x'.repeat(281) + ' guaranteed results #a #b #c #d #e #f', media_url: 'http://x' }]);
assert.equal(no.json.ok, false);
for (const p of [/allows 280/, /hashtags/, /substantiation/, /https/]) assert.ok(no.json.problems.some(s => p.test(s)), p);
const [ig] = await run('social_prepare.js', [{ client: 'N', platform: 'instagram', text: 'hi' }]);
assert.ok(ig.json.problems.includes('instagram needs media'));
console.log('n8n code nodes: all tests passed');
