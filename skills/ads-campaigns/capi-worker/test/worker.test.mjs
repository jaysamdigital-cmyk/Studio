// node test/worker.test.mjs : runs the Worker against a local mock of the Graph API (no network, no real token).
import http from 'node:http'; import assert from 'node:assert/strict';
import worker, { sha256, norm } from '../src/index.js';
let got = null;
const srv = http.createServer((q, s) => { let b = ''; q.on('data', c => b += c); q.on('end', () => {
  got = { url: q.url, body: JSON.parse(b) }; s.writeHead(got.body.data[0].event_name === 'Fail' ? 400 : 200, { 'Content-Type': 'application/json' });
  s.end(JSON.stringify(got.body.data[0].event_name === 'Fail' ? { error: { message: 'bad' } } : { events_received: 1 })); }); });
await new Promise(r => srv.listen(0, r));
const env = { META_ACCESS_TOKEN: 'tok', PIXEL_ID: '123', GRAPH_API_VERSION: 'v23.0', ALLOWED_ORIGINS: 'https://shop.example', COUNTRY_CODE: '44', GRAPH_BASE: `http://127.0.0.1:${srv.address().port}`, TEST_EVENT_CODE: 'TEST1' };
const req = (body, origin = 'https://shop.example', extra = {}) => new Request('https://shop.example/e', { method: 'POST', body: JSON.stringify(body),
  headers: { Origin: origin, 'Content-Type': 'application/json', 'CF-Connecting-IP': '203.0.113.7', 'User-Agent': 'UA/1', Cookie: '_fbp=fb.1.1.123', ...extra } });
const base = { event_name: 'Lead', event_id: 'abc-1', event_source_url: 'https://shop.example/contact?fbclid=XYZ&utm=1', consent: true,
  user: { email: '  Jane@Example.COM ', phone: '07700 900123', unknown: 'x' }, custom_data: { value: 50, currency: 'GBP', secret: 'drop' } };

let r = await worker.fetch(req(base), env); assert.equal(r.status, 200, await r.clone().text());
const ev = got.body.data[0];
assert.equal(got.url, '/v23.0/123/events?access_token=tok'); assert.equal(got.body.test_event_code, 'TEST1');
assert.equal(ev.event_id, 'abc-1'); assert.equal(ev.action_source, 'website'); assert.equal(ev.event_source_url, 'https://shop.example/contact');
assert.deepEqual(ev.user_data.em, [await sha256('jane@example.com')]);
assert.deepEqual(ev.user_data.ph, [await sha256('447700900123')]);
assert.equal(ev.user_data.client_ip_address, '203.0.113.7'); assert.equal(ev.user_data.fbp, 'fb.1.1.123'); assert.match(ev.user_data.fbc, /^fb\.1\.\d+\.XYZ$/);
assert.ok(!JSON.stringify(ev).includes('jane@'), 'plain email leaked'); assert.ok(!('secret' in ev.custom_data)); assert.ok(!('unknown' in ev.user_data));
got = null; r = await worker.fetch(req({ ...base, consent: false }), env); assert.equal(r.status, 202); assert.equal(got, null, 'sent without consent');
r = await worker.fetch(req(base, 'https://evil.example'), env); assert.equal(r.status, 403);
r = await worker.fetch(req({ ...base, event_id: undefined }), env); assert.equal(r.status, 400);
r = await worker.fetch(req({ ...base, custom_data: { value: 5 } }), env); assert.equal(r.status, 400);
r = await worker.fetch(req({ ...base, event_name: 'Fail' }), env); assert.equal(r.status, 502);
r = await worker.fetch(new Request('https://shop.example/e', { method: 'OPTIONS', headers: { Origin: 'https://shop.example' } }), env); assert.equal(r.status, 204);
assert.equal(norm.ph('+44 (0)20 7946 0000'.replace('(0)', '')), '442079460000');
srv.close(); console.log('capi-worker: all tests passed');
