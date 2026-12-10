// End-to-end test in a real, throwaway n8n (no network, telemetry off).
// External services (HubSpot, Slack, SMTP, GA4) are swapped for HTTP Request nodes that post to a local mock,
// so every expression, branch and Code node runs inside n8n and the mock records what each service would get.
// Needs N8N_HOME = folder with node_modules/n8n (and node_modules/node for Node 24). Skips (exit 0) without it.
//   N8N_HOME=/path/to/n8n-sandbox node test/n8n_live.mjs
import { readFileSync, writeFileSync, mkdtempSync, mkdirSync, existsSync, rmSync } from 'node:fs';
import { spawn, spawnSync } from 'node:child_process';
import { createServer } from 'node:http';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import assert from 'node:assert/strict';

const HOME = process.env.N8N_HOME;
if (!HOME || !existsSync(join(HOME, 'node_modules/n8n'))) { console.log('n8n-live: SKIP (set N8N_HOME to an n8n install)'); process.exit(0); }
const nodeBin = existsSync(join(HOME, 'node_modules/node/bin/node')) ? join(HOME, 'node_modules/node/bin/node') : process.execPath;
const n8nBin = join(HOME, 'node_modules/n8n/bin/n8n');
const work = mkdtempSync(join(tmpdir(), 'n8n-live-'));
const MOCK = 5679 + Math.floor(Math.random() * 200), PORT = MOCK + 300;
const env = { ...process.env, N8N_USER_FOLDER: join(work, 'home'), N8N_PORT: String(PORT), N8N_LISTEN_ADDRESS: '127.0.0.1',
  N8N_DIAGNOSTICS_ENABLED: 'false', N8N_VERSION_NOTIFICATIONS_ENABLED: 'false', N8N_PERSONALIZATION_ENABLED: 'false',
  N8N_TEMPLATES_ENABLED: 'false', N8N_DYNAMIC_BANNERS_ENABLED: 'false', N8N_AI_ENABLED: 'false', N8N_HIRING_BANNER_ENABLED: 'false', DO_NOT_TRACK: '1', N8N_RUNNERS_ENABLED: 'true', N8N_LOG_LEVEL: process.env.N8N_LOG_LEVEL || 'warn',
  N8N_BLOCK_ENV_ACCESS_IN_NODE: 'true', N8N_SECURE_COOKIE: 'false', GENERIC_TIMEZONE: 'Europe/London' };
// async on purpose: the mock server lives in this process, so a blocking spawnSync would starve it
const n8n = args => new Promise(resolve => {
  const p = spawn(nodeBin, [n8nBin, ...args], { env, stdio: ['ignore', 'pipe', 'pipe'] });
  let stdout = '', stderr = ''; p.stdout.on('data', d => (stdout += d)); p.stderr.on('data', d => (stderr += d));
  const t = setTimeout(() => p.kill('SIGKILL'), 240000);
  p.on('close', status => { clearTimeout(t); resolve({ status, stdout, stderr }); });
});

// --- mock services
const captured = {}; let approve = true;
const ga4 = { rows: [
  { dimensionValues: [{ value: 'date_range_0' }], metricValues: ['1200', '900', '30', '0.61'].map(value => ({ value })) },
  { dimensionValues: [{ value: 'date_range_1' }], metricValues: ['1000', '950', '30', '0.6'].map(value => ({ value })) }] };
const mock = createServer((req, res) => {
  let b = ''; req.on('data', d => (b += d)); req.on('end', () => {
    const key = decodeURIComponent(req.url.split('/')[2] || '');
    res.setHeader('content-type', 'application/json');
    if (req.url.startsWith('/v1beta/properties/')) { captured.ga4 = { url: req.url, body: JSON.parse(b) }; return res.end(JSON.stringify(ga4)); }
    (captured[key] ??= []).push(JSON.parse(b || '{}'));
    res.setHeader('content-type', 'application/json');
    res.end(JSON.stringify(key === 'Ask approver in Slack' ? { data: { approved: approve } } : { ok: true }));
  });
}).listen(MOCK, '127.0.0.1');

// --- test copies of the workflows
const flat = (o, pre = '') => Object.entries(o).flatMap(([k, v]) =>
  v && typeof v === 'object' && !v.__rl ? flat(v, `${pre}${k}.`) : [[`${pre}${k}`, v?.__rl ? v.value : v]]);
const toMock = n => ({ ...n, type: 'n8n-nodes-base.httpRequest', typeVersion: 4.2, credentials: undefined,
  parameters: { method: 'POST', url: `http://127.0.0.1:${MOCK}/capture/${encodeURIComponent(n.name)}`, sendBody: true, contentType: 'json',
    specifyBody: 'keypair', bodyParameters: { parameters: flat(n.parameters).filter(([, v]) => typeof v === 'string').map(([name, value]) => ({ name, value })) },
    options: {} } });
const load = f => JSON.parse(readFileSync(new URL(`../workflows/${f}`, import.meta.url), 'utf8'));
const variants = [];
const ids = { lead: 'StudioLeadTest01', report: 'StudioReportTst1', social: 'StudioSocialTst1' };
{ const wf = load('lead-intake.json');
  wf.nodes = wf.nodes.map(n => ['hubspot', 'slack', 'emailSend'].some(t => n.type.endsWith('.' + t)) ? toMock({ ...n, disabled: n.name === 'Auto-reply to lead' ? false : n.disabled }) : n);
  wf.nodes[0].parameters.options.allowedOrigins = 'https://client.test';
  variants.push({ ...wf, id: ids.lead, active: true }); }
{ const wf = load('weekly-report.json');
  wf.nodes = wf.nodes.map(n => n.type.endsWith('scheduleTrigger') ? { ...n, type: 'n8n-nodes-base.manualTrigger', typeVersion: 1, parameters: {} }
    : n.name === 'GA4 runReport' ? { ...n, parameters: { ...n.parameters, authentication: 'none',
        url: n.parameters.url.replace('https://analyticsdata.googleapis.com', `http://127.0.0.1:${MOCK}`) } }
    : n.type.endsWith('emailSend') ? toMock(n) : n);
  wf.nodes.find(n => n.name === 'Clients').parameters.jsCode = "return [{json:{name:'Northfield Coffee',ga4_property:'123',reviewer:'am@agency.test',contact:'Sam'}},{json:{name:'Bay Dental',ga4_property:'456',reviewer:'am2@agency.test',contact:'Lee'}}];";
  variants.push({ ...wf, id: ids.report, active: false }); }
{ const wf = load('social-approval.json');
  wf.nodes = wf.nodes.map(n => n.type.endsWith('.slack') ? toMock(n) : n.type.endsWith('webhook') ? { ...n, parameters: { ...n.parameters, authentication: 'none' } } : n);
  variants.push({ ...wf, id: ids.social, active: true }); }
mkdirSync(join(work, 'wf'));
variants.forEach(v => writeFileSync(join(work, 'wf', `${v.id}.json`), JSON.stringify(v)));

let server, log = '';
// n8n can outlive SIGTERM (and holds GBs of RAM): wait for exit, then SIGKILL; also kill on any process exit
const stopServer = async () => {
  if (!server || server.exitCode !== null || server.signalCode) return;
  const gone = new Promise(r => server.once('exit', r));
  server.kill('SIGTERM');
  if (await Promise.race([gone.then(() => true), new Promise(r => setTimeout(() => r(false), 15000))]) === false) { server.kill('SIGKILL'); await gone; }
};
process.on('exit', () => { try { server?.kill('SIGKILL'); } catch {} });
const cleanup = async () => { await stopServer(); mock.close(); rmSync(work, { recursive: true, force: true }); };
try {
  let r = await n8n(['import:workflow', '--separate', `--input=${join(work, 'wf')}`]);
  assert.equal(r.status, 0, 'import failed:\n' + r.stdout + r.stderr);
  for (const id of [ids.lead, ids.social]) { r = await n8n(['publish:workflow', `--id=${id}`]); assert.equal(r.status, 0, `publish ${id}:\n${r.stdout}${r.stderr}`); }

  // weekly report via CLI execute (manual trigger stands in for the schedule)
  r = await n8n(['execute', `--id=${ids.report}`]);
  assert.equal(r.status, 0, 'execute weekly report failed:\n' + r.stdout.slice(-2000) + r.stderr.slice(-2000));
  const mails = captured['Email draft to account manager'] || [];
  assert.equal(mails.length, 2, 'expected 2 draft emails, got ' + mails.length);
  assert.equal(mails[0].toEmail, 'am@agency.test');
  assert.match(mails[0].subject, /^\[Draft\] Northfield Coffee weekly report/);
  assert.match(mails[0].text, /Sessions: 1,200 \(\+20\.0%\)/);
  assert.match(mails[1].subject, /Bay Dental/);
  assert.deepEqual(captured.ga4.body.metrics.map(m => m.name), ['sessions', 'totalUsers', 'keyEvents', 'engagementRate']);

  // start server for webhooks
  server = spawn(nodeBin, [n8nBin, 'start'], { env, stdio: ['ignore', 'pipe', 'pipe'] });
  server.stdout.on('data', d => (log += d)); server.stderr.on('data', d => (log += d));
  const t0 = Date.now();
  while (true) {
    try { if ((await fetch(`http://127.0.0.1:${PORT}/healthz/readiness`)).ok) break; } catch {}
    if (Date.now() - t0 > 180000) throw new Error('n8n did not start:\n' + log.slice(-3000));
    await new Promise(r => setTimeout(r, 1000));
  }
  const UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15';
  const post = async (path, body, headers = {}) => {
    for (let i = 0; i < 20; i++) {   // webhooks register a moment after readiness
      const res = await fetch(`http://127.0.0.1:${PORT}/webhook/${path}`, { method: 'POST', headers: { 'content-type': 'application/json', 'user-agent': UA, ...headers }, body: JSON.stringify(body) });
      if (res.status !== 404) { const txt = await res.text(); let json = null; try { json = JSON.parse(txt); } catch {} return { status: res.status, json, txt }; }
      await new Promise(r => setTimeout(r, 1000));
    }
    throw new Error(`webhook ${path} never registered:\n` + log.slice(-2000));
  };
  // n8n reports ready before publication finishes; a request mid-registration gets 404 or an HTML 500.
  // Warm up each webhook with an invalid payload (no side effects) until it answers with JSON.
  for (const path of ['lead', 'social-post']) {
    for (let i = 0; ; i++) {
      const res = await fetch(`http://127.0.0.1:${PORT}/webhook/${path}`, { method: 'POST', headers: { 'content-type': 'application/json', 'user-agent': UA }, body: '{}' });
      if (res.status >= 400 && res.status < 500 && res.status !== 404 && /json/.test(res.headers.get('content-type') || '')) break;
      if (i > 60) throw new Error(`webhook ${path} not ready: ${res.status}`);
      await new Promise(r => setTimeout(r, 1000));
    }
  }
  const settle = async (key, n) => { for (let i = 0; i < 60 && (captured[key]?.length || 0) < n; i++) await new Promise(r => setTimeout(r, 500)); };

  // lead intake
  let res = await post('lead', { name: 'Priya Shah', email: 'Priya@Example.co.uk', company: 'Northfield', phone: '0113 496 0000', budget: '£5k-£10k',
    message: 'New site and local SEO before spring, eight pages plus a booking form for tastings please.', consent: true }, { origin: 'https://client.test' });
  assert.equal(res.status, 200, JSON.stringify(res)); assert.deepEqual(res.json, { ok: true });
  await settle('Alert #leads', 1);
  const hs = captured['Upsert HubSpot contact'][0];
  assert.equal(hs.email, 'priya@example.co.uk'); assert.equal(hs.additionalFields.firstName, 'Priya'); assert.equal(hs.additionalFields.lastName, 'Shah');
  assert.match(captured['Alert #leads'][0].text, /^:fire: New hot lead: \*Priya Shah\* \(Northfield\)/);
  assert.equal(captured['Alert #leads'][0].channelId, '#REPLACE_ME_leads');
  assert.match(captured['Auto-reply to lead'][0].text, /^Hi Priya,/);
  res = await post('lead', { name: 'Crawler', email: 'c@x.io', consent: true }, { 'user-agent': 'Googlebot/2.1 (+http://www.google.com/bot.html)' });
  assert.equal(res.status, 403, 'ignoreBots should refuse crawlers');
  res = await post('lead', { name: 'Bot', email: 'bot@spam.io', consent: true, website_url: 'http://x' });
  assert.equal(res.status, 400); assert.deepEqual(res.json, { ok: false, errors: [] });   // bots get no hints
  res = await post('lead', { name: '', email: 'nope' });
  assert.equal(res.status, 400); assert.deepEqual(res.json.errors, ['name required', 'valid email required', 'consent required']);
  assert.equal(captured['Upsert HubSpot contact'].length, 1, 'invalid leads must not reach the CRM');

  // social approval: approved, then rejected, then failing checks
  res = await post('social-post', { client: 'Northfield', platform: 'linkedin', text: 'Spring menu is live. #coffee', publish_at: '2026-12-14T09:00:00Z', author: 'jo' });
  assert.equal(res.status, 202); await settle('Queue for publishing', 1);
  assert.match(captured['Ask approver in Slack'][0].message, /^Approve this linkedin post for Northfield\?/);
  assert.match(captured['Queue for publishing'][0].text, /Approved linkedin post for Northfield, publish 2026-12-14T09:00:00Z/);
  approve = false;
  res = await post('social-post', { client: 'Northfield', platform: 'x', text: 'Short one', author: 'jo' });
  assert.equal(res.status, 202); await settle('Send back to author', 1);
  assert.match(captured['Send back to author'][0].text, /Changes requested .* x post for Northfield by jo/);
  res = await post('social-post', { client: 'Northfield', platform: 'instagram', text: 'No picture' });
  assert.equal(res.status, 422); assert.deepEqual(res.json.problems, ['instagram needs media']);
  assert.equal(captured['Ask approver in Slack'].length, 2);
  console.log(`n8n-live: all tests passed (n8n ${spawnSync(nodeBin, [n8nBin, '--version'], { env, encoding: 'utf8' }).stdout.trim()})`);
} catch (e) {
  const keep = join(tmpdir(), `n8n-live-server-${Date.now()}.log`); writeFileSync(keep, log);
  console.error(`--- n8n log tail (full log: ${keep}) ---\n` + log.slice(-4000)); throw e;
} finally { await cleanup(); }
