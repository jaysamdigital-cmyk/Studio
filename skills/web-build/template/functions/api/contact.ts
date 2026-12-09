/**
 * Cloudflare Pages Function: POST /api/contact
 * - honeypot + optional Turnstile verification (TURNSTILE_SECRET)
 * - forwards the lead as JSON to LEAD_WEBHOOK_URL (n8n, Make, Zapier, Slack incoming webhook, CRM)
 * - optionally stores it in a D1 database bound as LEADS_DB (table: leads(id, created, name, email, message, source))
 * Secrets are set with `wrangler pages secret put NAME`, never committed.
 */
interface Env { LEAD_WEBHOOK_URL?: string; TURNSTILE_SECRET?: string; LEADS_DB?: D1Database; }

export const onRequestPost: PagesFunction<Env> = async ({request, env}) => {
  const form = await request.formData();
  if (form.get('company_website')) return Response.redirect(new URL('/thanks/', request.url), 303); // bot
  const name = String(form.get('name') || '').slice(0, 200).trim();
  const email = String(form.get('email') || '').slice(0, 200).trim();
  const message = String(form.get('message') || '').slice(0, 5000).trim();
  if (!name || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email) || !message) {
    return new Response('Please fill in all fields with a valid email.', {status: 400});
  }
  if (env.TURNSTILE_SECRET) {
    const token = String(form.get('cf-turnstile-response') || '');
    const r = await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify', {
      method: 'POST', body: new URLSearchParams({secret: env.TURNSTILE_SECRET, response: token,
        remoteip: request.headers.get('CF-Connecting-IP') || ''})});
    const v = (await r.json()) as {success: boolean};
    if (!v.success) return new Response('Verification failed, please try again.', {status: 400});
  }
  const lead = {name, email, message, source: new URL(request.url).hostname, created: new Date().toISOString(),
    referrer: request.headers.get('Referer') || ''};
  if (env.LEADS_DB) {
    await env.LEADS_DB.prepare('INSERT INTO leads (created, name, email, message, source) VALUES (?, ?, ?, ?, ?)')
      .bind(lead.created, name, email, message, lead.source).run();
  }
  if (env.LEAD_WEBHOOK_URL) {
    await fetch(env.LEAD_WEBHOOK_URL, {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify(lead)});
  }
  return Response.redirect(new URL('/thanks/', request.url), 303);
};
