// n8n Code node: "Build weekly report" (Run Once for All Items).
// Input: GA4 Data API runReport responses (HTTP Request node), one item per client in the same order as the "Clients" node,
// or items shaped {client, report}. Two date ranges (0 = last 7 days, 1 = the 7 before) and metrics in this order:
// sessions, totalUsers, keyEvents, engagementRate.
// Output: one item per client with {to, subject, html, text}.
const METRICS = ['sessions', 'totalUsers', 'keyEvents', 'engagementRate'];
const LABEL = { sessions: 'Sessions', totalUsers: 'Users', keyEvents: 'Key events', engagementRate: 'Engagement rate' };
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const fmt = (m, v) => m === 'engagementRate' ? (v * 100).toFixed(1) + '%' : Math.round(v).toLocaleString('en-GB');
const out = [];
const clients = typeof $ === 'function' ? $('Clients').all().map(c => c.json) : [];
for (const [i, item] of $input.all().entries()) {
  const client = item.json.client || clients[i] || {};
  const report = item.json.report || item.json;
  const tot = [{}, {}];
  for (const row of report.rows || []) {
    const r = (row.dimensionValues || []).find(d => /^date_range_/.test(d.value));
    const idx = r ? Number(r.value.split('_').pop()) : 0;
    METRICS.forEach((m, i) => { tot[idx][m] = Number(row.metricValues?.[i]?.value || 0); });
  }
  const lines = METRICS.map(m => {
    const now = tot[0][m] || 0, prev = tot[1][m] || 0;
    const pct = prev ? ((now - prev) / prev) * 100 : null;
    const arrow = pct == null ? '' : pct > 0 ? '▲' : pct < 0 ? '▼' : '■';
    const colour = pct == null || Math.abs(pct) < 1 ? '#4A4F57' : pct > 0 ? '#1B6E3A' : '#A8261B';
    return { m, now, prev, pct, arrow, colour };
  });
  const rows = lines.map(l => `<tr><td style="padding:8px 12px;border-bottom:1px solid #E3E5E8">${LABEL[l.m]}</td>` +
    `<td style="padding:8px 12px;border-bottom:1px solid #E3E5E8;text-align:right;font-weight:600">${fmt(l.m, l.now)}</td>` +
    `<td style="padding:8px 12px;border-bottom:1px solid #E3E5E8;text-align:right;color:${l.colour}">` +
    `${l.pct == null ? 'n/a' : `${l.arrow} ${Math.abs(l.pct).toFixed(1)}%`}</td></tr>`).join('');
  const name = esc(client.name || 'Client');
  const html = `<!doctype html><html><body style="margin:0;background:#F4F5F7;font-family:Arial,Helvetica,sans-serif;color:#1F2328">` +
    `<table role="presentation" width="100%" style="max-width:600px;margin:0 auto;background:#FFFFFF"><tr><td style="padding:24px">` +
    `<p style="margin:0 0 4px;font-size:13px;color:#4A4F57">DRAFT for internal review · not sent to the client</p>` +
    `<h1 style="margin:0 0 16px;font-size:22px">${name}: weekly website report</h1>` +
    `<table role="presentation" width="100%" style="border-collapse:collapse;font-size:15px">` +
    `<tr><th style="text-align:left;padding:8px 12px;color:#4A4F57">Metric</th><th style="text-align:right;padding:8px 12px;color:#4A4F57">Last 7 days</th>` +
    `<th style="text-align:right;padding:8px 12px;color:#4A4F57">vs previous 7</th></tr>${rows}</table>` +
    `<p style="font-size:14px;line-height:1.5">Add two lines of commentary (what changed and what we'll do next), then forward to ${esc(client.contact || 'the client')}.</p>` +
    `<p style="font-size:12px;color:#4A4F57">Source: Google Analytics 4 property ${esc(client.ga4_property || '?')}. Key events = GA4 key events (formerly conversions).</p>` +
    `</td></tr></table></body></html>`;
  const text = `${client.name || 'Client'}: weekly website report (draft)\n` +
    lines.map(l => `${LABEL[l.m]}: ${fmt(l.m, l.now)} (${l.pct == null ? 'n/a' : (l.pct >= 0 ? '+' : '') + l.pct.toFixed(1) + '%'})`).join('\n');
  out.push({ json: { to: client.reviewer, subject: `[Draft] ${client.name || 'Client'} weekly report`, html, text, totals: tot } });
}
return out;
