// n8n Code node: "Validate lead" (Run Once for All Items). Input: Webhook v2 items {headers, query, body}.
// Output: one item per lead with {valid, errors[], lead{...}, crm{...}, slackText}.
const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
const clean = (v, max = 500) => (v == null ? '' : String(v)).replace(/[\u0000-\u001f\u007f]/g, ' ').trim().slice(0, max);
const out = [];
for (const item of $input.all()) {
  const b = item.json.body || {};
  const q = item.json.query || {};
  const h = item.json.headers || {};
  const errors = [];
  const lead = {
    name: clean(b.name, 120),
    email: clean(b.email, 254).toLowerCase(),
    phone: clean(b.phone, 40).replace(/[^\d+]/g, ''),
    company: clean(b.company, 120),
    message: clean(b.message, 2000),
    service: clean(b.service, 80),
    budget: clean(b.budget, 40),
    consent: b.consent === true || b.consent === 'true' || b.consent === 'on',
    source: clean(b.source || q.utm_source || 'website', 80),
    medium: clean(b.utm_medium || q.utm_medium, 80),
    campaign: clean(b.utm_campaign || q.utm_campaign, 120),
    page: clean(b.page || h.referer, 300),
    received_at: new Date().toISOString(),
  };
  if (clean(b.website_url || b._gotcha)) errors.push('honeypot');            // hidden field filled = bot
  if (!lead.name) errors.push('name required');
  if (!EMAIL.test(lead.email)) errors.push('valid email required');
  if (!lead.consent) errors.push('consent required');
  const spamWords = /(viagra|casino|crypto ?invest|seo backlinks? package|guest post)/i;
  if (spamWords.test(lead.message)) errors.push('spam');
  const [first, ...rest] = lead.name.split(/\s+/);
  const score = (lead.budget && !/^(<|under|0)/i.test(lead.budget) ? 2 : 0) + (lead.company ? 1 : 0) + (lead.phone ? 1 : 0) + (lead.message.length > 80 ? 1 : 0);
  const tier = score >= 4 ? 'hot' : score >= 2 ? 'warm' : 'cold';
  out.push({ json: {
    valid: errors.length === 0, errors, lead, tier,
    crm: { email: lead.email, firstname: first || '', lastname: rest.join(' '), phone: lead.phone, company: lead.company,
           lead_source: lead.source, message: lead.message },
    slackText: `${tier === 'hot' ? ':fire: ' : ''}New ${tier} lead: *${lead.name}*${lead.company ? ` (${lead.company})` : ''}\n` +
      `${lead.service || 'No service picked'} · budget ${lead.budget || 'n/a'} · source ${lead.source}${lead.campaign ? '/' + lead.campaign : ''}\n` +
      `> ${lead.message.slice(0, 300) || '(no message)'}\nReply within 1 working hour. Email: ${lead.email}`,
  }});
}
return out;
