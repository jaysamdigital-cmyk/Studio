#!/usr/bin/env node
// Builds workflows/*.json (n8n import format) from the definitions below and the Code-node files in code/.
// Run after editing code/*.js:  node scripts/build.mjs
// Values to change per client are written as REPLACE_ME_* (lint --ready fails while any remain).
// No credentials are stored: after import, pick credentials on each red node in the n8n editor.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { createHash } from 'node:crypto';

const root = new URL('../', import.meta.url);
const code = f => readFileSync(new URL(`code/${f}`, root), 'utf8');
const uuid = s => { const h = createHash('sha256').update(s).digest('hex');
  return `${h.slice(0, 8)}-${h.slice(8, 12)}-4${h.slice(13, 16)}-a${h.slice(17, 20)}-${h.slice(20, 32)}`; };
const ifTrue = (wf, expr) => ({
  conditions: {
    options: { caseSensitive: true, leftValue: '', typeValidation: 'strict', version: 3 },
    conditions: [{ id: uuid(wf + expr), leftValue: expr, rightValue: '', operator: { type: 'boolean', operation: 'true', singleValue: true } }],
    combinator: 'and',
  },
  options: {},
});
const channel = name => ({ __rl: true, mode: 'name', value: name });

function workflow(name, nodes, edges, notes = []) {
  const byName = Object.fromEntries(nodes.map(n => [n.name, n]));
  const connections = {};
  for (const [from, to, out = 0] of edges) {
    if (!byName[from] || !byName[to]) throw new Error(`${name}: bad edge ${from} -> ${to}`);
    const c = (connections[from] ??= { main: [] });
    while (c.main.length <= out) c.main.push([]);
    c.main[out].push({ node: to, type: 'main', index: 0 });
  }
  const sticky = notes.map(([title, content, x, y, w = 360, h = 260], i) => ({
    parameters: { content: `## ${title}\n${content}`, height: h, width: w, color: 7 },
    id: uuid(`${name}/note${i}`), name: `Note: ${title}`, type: 'n8n-nodes-base.stickyNote', typeVersion: 1, position: [x, y],
  }));
  return {
    name,
    nodes: [...nodes.map(n => ({ id: uuid(`${name}/${n.name}`), ...n })), ...sticky],
    connections,
    pinData: {},
    settings: { executionOrder: 'v1', saveDataErrorExecution: 'all', saveDataSuccessExecution: 'none', saveManualExecutions: true, callerPolicy: 'workflowsFromSameOwner' },
    tags: [],
    meta: { templateCredsSetupCompleted: false, source: 'studio/skills/n8n-workflows' },
  };
}

// 1. Lead intake: website form -> validate -> respond -> HubSpot -> Slack (+ optional auto-reply, disabled)
const lead = workflow('Studio: lead intake (form -> HubSpot -> Slack)', [
  { name: 'Lead form', type: 'n8n-nodes-base.webhook', typeVersion: 2.2, position: [0, 300], webhookId: uuid('lead-webhook'),
    parameters: { httpMethod: 'POST', path: 'lead', responseMode: 'responseNode',
      options: { allowedOrigins: 'https://REPLACE_ME_CLIENT_DOMAIN', ignoreBots: true } } },
  { name: 'Validate lead', type: 'n8n-nodes-base.code', typeVersion: 2, position: [220, 300],
    parameters: { mode: 'runOnceForAllItems', language: 'javaScript', jsCode: code('lead_validate.js') } },
  { name: 'Valid?', type: 'n8n-nodes-base.if', typeVersion: 2.2, position: [440, 300], parameters: ifTrue('lead', '={{ $json.valid }}') },
  { name: 'Thank you', type: 'n8n-nodes-base.respondToWebhook', typeVersion: 1.5, position: [660, 200],
    parameters: { respondWith: 'json', responseBody: '={{ { ok: true } }}', options: { responseCode: 200 } } },
  { name: 'Rejected', type: 'n8n-nodes-base.respondToWebhook', typeVersion: 1.5, position: [660, 420],
    parameters: { respondWith: 'json', responseBody: '={{ { ok: false, errors: $json.errors.filter(e => e !== "honeypot" && e !== "spam") } }}',
      options: { responseCode: 400 } } },
  { name: 'Upsert HubSpot contact', type: 'n8n-nodes-base.hubspot', typeVersion: 2.2, position: [880, 200],
    retryOnFail: true, maxTries: 3, waitBetweenTries: 2000, onError: 'continueRegularOutput',
    parameters: { authentication: 'appToken', resource: 'contact', operation: 'upsert',
      email: "={{ $('Validate lead').item.json.crm.email }}",
      additionalFields: {
        firstName: "={{ $('Validate lead').item.json.crm.firstname }}",
        lastName: "={{ $('Validate lead').item.json.crm.lastname }}",
        phoneNumber: "={{ $('Validate lead').item.json.crm.phone }}",
        companyName: "={{ $('Validate lead').item.json.crm.company }}",
        message: "={{ $('Validate lead').item.json.crm.message }}",
      }, options: {} } },
  { name: 'Alert #leads', type: 'n8n-nodes-base.slack', typeVersion: 2.3, position: [1100, 200],
    retryOnFail: true, maxTries: 3, onError: 'continueRegularOutput',
    parameters: { authentication: 'accessToken', resource: 'message', operation: 'post', select: 'channel', channelId: channel('#REPLACE_ME_leads'),
      messageType: 'text', text: "={{ $('Validate lead').item.json.slackText }}", otherOptions: { includeLinkToWorkflow: false } } },
  { name: 'Auto-reply to lead', type: 'n8n-nodes-base.emailSend', typeVersion: 2.1, position: [1100, 40], disabled: true,
    onError: 'continueRegularOutput',
    parameters: { resource: 'email', operation: 'send', fromEmail: 'REPLACE_ME_hello@client-domain', toEmail: "={{ $('Validate lead').item.json.lead.email }}",
      subject: 'Thanks, we have your enquiry', emailFormat: 'text',
      text: "=Hi {{ $('Validate lead').item.json.crm.firstname }},\n\nThanks for getting in touch. A member of the team will reply within one working day.\n\nREPLACE_ME_SIGNATURE",
      options: { appendAttribution: false } } },
], [
  ['Lead form', 'Validate lead'], ['Validate lead', 'Valid?'], ['Valid?', 'Thank you', 0], ['Valid?', 'Rejected', 1],
  ['Thank you', 'Upsert HubSpot contact'], ['Thank you', 'Auto-reply to lead'], ['Upsert HubSpot contact', 'Alert #leads'],
], [
  ['Set up', '1. Credentials: HubSpot (private app token, scopes crm.objects.contacts.write), Slack (bot token, chat:write), SMTP.\n2. Replace every REPLACE_ME_ value.\n3. Form posts JSON or form-encoded to the Production URL: name, email, phone, company, message, service, budget, consent, hidden honeypot `website_url`.\n4. Auto-reply is disabled: enable only after the client approves the wording.', -40, -60, 420, 300],
  ['Privacy', 'Only collect what the privacy notice names. Consent is required by the validator. Execution data is not saved on success (settings), so personal data is not kept in n8n longer than needed.', 260, 520, 420, 200],
]);

// 2. Weekly report: Monday 08:00 -> GA4 for each client -> draft email to the account manager (never to the client)
const report = workflow('Studio: weekly GA4 report (draft to account manager)', [
  { name: 'Every Monday 08:00', type: 'n8n-nodes-base.scheduleTrigger', typeVersion: 1.2, position: [0, 300],
    parameters: { rule: { interval: [{ field: 'weeks', weeksInterval: 1, triggerAtDay: [1], triggerAtHour: 8, triggerAtMinute: 0 }] } } },
  { name: 'Clients', type: 'n8n-nodes-base.code', typeVersion: 2, position: [220, 300],
    parameters: { mode: 'runOnceForAllItems', language: 'javaScript', jsCode:
      "// One entry per client. reviewer = the account manager who checks and forwards the draft.\nreturn [\n  { json: { name: 'REPLACE_ME Client Ltd', ga4_property: 'REPLACE_ME_123456789', reviewer: 'REPLACE_ME_am@agency-domain', contact: 'REPLACE_ME client contact name' } },\n];" } },
  { name: 'GA4 runReport', type: 'n8n-nodes-base.httpRequest', typeVersion: 4.2, position: [440, 300],
    retryOnFail: true, maxTries: 3, waitBetweenTries: 5000,
    parameters: { method: 'POST', url: '=https://analyticsdata.googleapis.com/v1beta/properties/{{ $json.ga4_property }}:runReport',
      authentication: 'predefinedCredentialType', nodeCredentialType: 'googleAnalyticsOAuth2',
      sendBody: true, contentType: 'json', specifyBody: 'json',
      jsonBody: JSON.stringify({ dateRanges: [{ startDate: '7daysAgo', endDate: 'yesterday' }, { startDate: '14daysAgo', endDate: '8daysAgo' }],
        metrics: [{ name: 'sessions' }, { name: 'totalUsers' }, { name: 'keyEvents' }, { name: 'engagementRate' }] }, null, 2),
      options: {} } },
  { name: 'Build weekly report', type: 'n8n-nodes-base.code', typeVersion: 2, position: [660, 300],
    parameters: { mode: 'runOnceForAllItems', language: 'javaScript', jsCode: code('weekly_report.js') } },
  { name: 'Email draft to account manager', type: 'n8n-nodes-base.emailSend', typeVersion: 2.1, position: [880, 300],
    parameters: { resource: 'email', operation: 'send', fromEmail: 'REPLACE_ME_reports@agency-domain', toEmail: '={{ $json.to }}',
      subject: '={{ $json.subject }}', emailFormat: 'both', text: '={{ $json.text }}', html: '={{ $json.html }}',
      options: { appendAttribution: false } } },
], [
  ['Every Monday 08:00', 'Clients'], ['Clients', 'GA4 runReport'], ['GA4 runReport', 'Build weekly report'], ['Build weekly report', 'Email draft to account manager'],
], [
  ['Set up', '1. Workflow settings: set the timezone (e.g. Europe/London).\n2. Credentials: Google Analytics OAuth2 (scope analytics.readonly; the Google account needs Viewer on each property), SMTP.\n3. Fill the Clients list.\n4. Drafts go to the account manager, who adds commentary and forwards. Nothing is sent to clients automatically.', -40, -40, 440, 280],
]);

// 3. Social approval: draft post -> checks -> Slack approve/reject (waits) -> queue or send back
const social = workflow('Studio: social post approval (Slack)', [
  { name: 'Post draft', type: 'n8n-nodes-base.webhook', typeVersion: 2.2, position: [0, 300], webhookId: uuid('social-webhook'),
    parameters: { httpMethod: 'POST', path: 'social-post', responseMode: 'responseNode', authentication: 'headerAuth', options: {} } },
  { name: 'Check post', type: 'n8n-nodes-base.code', typeVersion: 2, position: [220, 300],
    parameters: { mode: 'runOnceForAllItems', language: 'javaScript', jsCode: code('social_prepare.js') } },
  { name: 'Passes checks?', type: 'n8n-nodes-base.if', typeVersion: 2.2, position: [440, 300], parameters: ifTrue('social', '={{ $json.ok }}') },
  { name: 'Needs fixing', type: 'n8n-nodes-base.respondToWebhook', typeVersion: 1.5, position: [660, 420],
    parameters: { respondWith: 'json', responseBody: '={{ { ok: false, problems: $json.problems } }}', options: { responseCode: 422 } } },
  { name: 'Sent for approval', type: 'n8n-nodes-base.respondToWebhook', typeVersion: 1.5, position: [660, 200],
    parameters: { respondWith: 'json', responseBody: '={{ { ok: true, status: "awaiting approval" } }}', options: { responseCode: 202 } } },
  { name: 'Ask approver in Slack', type: 'n8n-nodes-base.slack', typeVersion: 2.3, position: [880, 200], webhookId: uuid('social-approval'),
    parameters: { authentication: 'accessToken', resource: 'message', operation: 'sendAndWait', select: 'channel', channelId: channel('#REPLACE_ME_approvals'),
      message: "={{ $('Check post').item.json.approvalMessage }}", responseType: 'approval',
      approvalOptions: { values: { approvalType: 'double', approveLabel: 'Approve', disapproveLabel: 'Request changes' } },
      options: { limitWaitTime: { values: { limitType: 'afterTimeInterval', resumeAmount: 2, resumeUnit: 'days' } }, appendAttribution: false } } },
  { name: 'Approved?', type: 'n8n-nodes-base.if', typeVersion: 2.2, position: [1100, 200], parameters: ifTrue('social2', '={{ $json.data.approved }}') },
  { name: 'Queue for publishing', type: 'n8n-nodes-base.slack', typeVersion: 2.3, position: [1320, 100],
    parameters: { authentication: 'accessToken', resource: 'message', operation: 'post', select: 'channel', channelId: channel('#REPLACE_ME_social-queue'), messageType: 'text',
      text: "=:white_check_mark: Approved {{ $('Check post').item.json.post.platform }} post for {{ $('Check post').item.json.post.client }}, publish {{ $('Check post').item.json.post.publish_at || 'next free slot' }}:\n\n{{ $('Check post').item.json.post.text }}\n{{ $('Check post').item.json.post.media_url }}",
      otherOptions: { includeLinkToWorkflow: false } } },
  { name: 'Send back to author', type: 'n8n-nodes-base.slack', typeVersion: 2.3, position: [1320, 300],
    parameters: { authentication: 'accessToken', resource: 'message', operation: 'post', select: 'channel', channelId: channel('#REPLACE_ME_social-drafts'), messageType: 'text',
      text: "=:pencil2: Changes requested (or no answer in 2 days) on the {{ $('Check post').item.json.post.platform }} post for {{ $('Check post').item.json.post.client }} by {{ $('Check post').item.json.post.author || 'unknown' }}. Discuss in thread.",
      otherOptions: { includeLinkToWorkflow: false } } },
], [
  ['Post draft', 'Check post'], ['Check post', 'Passes checks?'], ['Passes checks?', 'Sent for approval', 0], ['Passes checks?', 'Needs fixing', 1],
  ['Sent for approval', 'Ask approver in Slack'], ['Ask approver in Slack', 'Approved?'], ['Approved?', 'Queue for publishing', 0], ['Approved?', 'Send back to author', 1],
], [
  ['Set up', '1. Credentials: Header Auth for the webhook (a long random value in a header such as X-Studio-Key), Slack bot token (chat:write).\n2. The Slack approval buttons call back into n8n, so the instance needs a public URL (WEBHOOK_URL).\n3. Replace every REPLACE_ME_ channel.\n4. Approved posts are queued for a person to schedule (social-publishing skill). Nothing is auto-published.', -40, -60, 440, 300],
]);

mkdirSync(new URL('workflows/', root), { recursive: true });
for (const [file, wf] of [['lead-intake.json', lead], ['weekly-report.json', report], ['social-approval.json', social]]) {
  writeFileSync(new URL(`workflows/${file}`, root), JSON.stringify(wf, null, 2) + '\n');
  console.log(`workflows/${file}: ${wf.nodes.length} nodes`);
}
