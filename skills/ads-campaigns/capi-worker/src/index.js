// Meta Conversions API relay on Cloudflare Workers.
// Browser (after marketing consent) -> POST /e {event_name, event_id, event_source_url, user:{email?, phone?, external_id?}, custom_data?}
// Worker -> adds IP, user agent, _fbp/_fbc, hashes PII (SHA-256 of normalised values) -> Graph API /{PIXEL_ID}/events.
// Secrets/vars: META_ACCESS_TOKEN (secret), PIXEL_ID, GRAPH_API_VERSION (e.g. "v23.0": check Meta's changelog), ALLOWED_ORIGINS,
// optional TEST_EVENT_CODE (Events Manager > Test events), GRAPH_BASE (tests only).
const STANDARD = new Set(['PageView', 'ViewContent', 'Search', 'AddToCart', 'AddToWishlist', 'InitiateCheckout', 'AddPaymentInfo',
  'Purchase', 'Lead', 'CompleteRegistration', 'Contact', 'Schedule', 'StartTrial', 'SubmitApplication', 'Subscribe', 'FindLocation', 'CustomizeProduct', 'Donate']);

const enc = new TextEncoder();
export async function sha256(s) {
  const d = await crypto.subtle.digest('SHA-256', enc.encode(s));
  return [...new Uint8Array(d)].map(b => b.toString(16).padStart(2, '0')).join('');
}
export const norm = {
  em: v => String(v).trim().toLowerCase(),
  ph: (v, cc = '44') => { let d = String(v).replace(/\D/g, ''); if (d.startsWith('00')) d = d.slice(2); else if (d.startsWith('0')) d = cc + d.slice(1); return d; },
  fn: v => String(v).trim().toLowerCase(), ln: v => String(v).trim().toLowerCase(),
  ct: v => String(v).toLowerCase().replace(/[^a-z]/g, ''), zp: v => String(v).toLowerCase().replace(/\s/g, ''),
  country: v => String(v).trim().toLowerCase().slice(0, 2), external_id: v => String(v).trim(),
};
const KEYMAP = { email: 'em', phone: 'ph', first_name: 'fn', last_name: 'ln', city: 'ct', zip: 'zp', country: 'country', external_id: 'external_id' };

function cookie(req, name) {
  const m = (req.headers.get('Cookie') || '').match(new RegExp('(?:^|; )' + name + '=([^;]+)'));
  return m ? decodeURIComponent(m[1]) : undefined;
}
function cors(origin, allowed) {
  return allowed.includes(origin) ? { 'Access-Control-Allow-Origin': origin, 'Access-Control-Allow-Methods': 'POST, OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type', 'Access-Control-Allow-Credentials': 'true', Vary: 'Origin' } : {};
}
const json = (o, status, h = {}) => new Response(JSON.stringify(o), { status, headers: { 'Content-Type': 'application/json', ...h } });

export async function buildEvent(body, req, env) {
  if (!body || typeof body !== 'object') throw new Error('body must be JSON');
  const name = String(body.event_name || '');
  if (!STANDARD.has(name) && !/^[A-Za-z][A-Za-z0-9_]{1,39}$/.test(name)) throw new Error('bad event_name');
  if (!body.event_id || String(body.event_id).length > 100) throw new Error('event_id required (same id as the browser pixel, for deduplication)');
  const url = new URL(String(body.event_source_url || ''));
  const user_data = {
    client_ip_address: req.headers.get('CF-Connecting-IP') || undefined,
    client_user_agent: req.headers.get('User-Agent') || undefined,
    fbp: cookie(req, '_fbp'), fbc: cookie(req, '_fbc') || (url.searchParams.get('fbclid') ? `fb.1.${Date.now()}.${url.searchParams.get('fbclid')}` : undefined),
  };
  for (const [k, v] of Object.entries(body.user || {})) {
    const key = KEYMAP[k]; if (!key || v == null || v === '') continue;
    user_data[key] = [await sha256(norm[key](v, env.COUNTRY_CODE || '44'))];
  }
  const custom = {};
  for (const [k, v] of Object.entries(body.custom_data || {})) {
    if (['value', 'currency', 'content_ids', 'content_type', 'content_name', 'num_items', 'order_id', 'contents'].includes(k)) custom[k] = v;
  }
  if (custom.value != null && !custom.currency) throw new Error('currency required with value');
  const ev = { event_name: name, event_time: Math.floor(Date.now() / 1000), event_id: String(body.event_id), action_source: 'website',
    event_source_url: url.origin + url.pathname, user_data: Object.fromEntries(Object.entries(user_data).filter(([, v]) => v !== undefined)) };
  if (Object.keys(custom).length) ev.custom_data = custom;
  return ev;
}

export default {
  async fetch(req, env) {
    const allowed = String(env.ALLOWED_ORIGINS || '').split(',').map(s => s.trim()).filter(Boolean);
    const origin = req.headers.get('Origin') || '';
    const h = cors(origin, allowed);
    const path = new URL(req.url).pathname;
    if (req.method === 'OPTIONS') return new Response(null, { status: allowed.includes(origin) ? 204 : 403, headers: h });
    if (path !== '/e' || req.method !== 'POST') return json({ error: 'not found' }, 404);
    if (!allowed.includes(origin)) return json({ error: 'origin not allowed' }, 403);
    if (Number(req.headers.get('Content-Length') || 0) > 8192) return json({ error: 'too large' }, 413, h);
    let body; try { body = await req.json(); } catch { return json({ error: 'bad json' }, 400, h); }
    if (body.consent !== true) return json({ skipped: 'no marketing consent' }, 202, h);   // the browser only calls after consent; double-check
    let ev; try { ev = await buildEvent(body, req, env); } catch (e) { return json({ error: e.message }, 400, h); }
    const payload = { data: [ev] }; if (env.TEST_EVENT_CODE) payload.test_event_code = env.TEST_EVENT_CODE;
    const base = env.GRAPH_BASE || 'https://graph.facebook.com';
    const r = await fetch(`${base}/${env.GRAPH_API_VERSION}/${env.PIXEL_ID}/events?access_token=${encodeURIComponent(env.META_ACCESS_TOKEN)}`,
      { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
    const out = await r.json().catch(() => ({}));
    if (!r.ok) { console.log('meta error', r.status, JSON.stringify(out.error || out).slice(0, 300)); return json({ error: 'meta rejected the event' }, 502, h); }
    return json({ ok: true, events_received: out.events_received }, 200, h);
  },
};
