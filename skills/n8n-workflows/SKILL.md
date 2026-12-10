---
name: n8n-workflows
description: Importable n8n automation workflows for agency and client operations. Includes lead intake (website form → validation, spam and consent checks → HubSpot → Slack alert, with an optional auto-reply), a weekly GA4 report emailed as a draft to the account manager, and social post approval through Slack buttons before anything is queued. Also provides a linter for connections, stored secrets, credential ids and placeholders, a validator using n8n's own node schemas, and a live test that runs the workflows in a throwaway n8n. Use when automating leads, reports or approvals, or when building, checking or sharing n8n workflows.
---

# n8n workflows

n8n is Sustainable Use Licence (fair-code). Self-hosting for the agency's or a client's own business use is fine. Reselling n8n as a hosted service is not. These workflow files are ours (MIT, like the repo).

| File | Trigger | What it does |
|---|---|---|
| `workflows/lead-intake.json` | Webhook `POST /webhook/lead` | Validates the lead (required fields, consent, honeypot `website_url`, spam words, control characters stripped) and replies straight away: 200, or 400 with field errors (no hints for bots). Then upserts the HubSpot contact, posts a hot/warm/cold alert to Slack, and can auto-reply (disabled until the client approves the wording). Crawlers are refused (`ignoreBots`). |
| `workflows/weekly-report.json` | Monday 08:00 | For each client in the `Clients` node it calls the GA4 Data API `runReport` (last 7 days against the 7 before: sessions, users, key events, engagement rate) and emails a **draft** HTML report to the account manager. Nothing goes to clients automatically. |
| `workflows/social-approval.json` | Webhook `POST /webhook/social-post` (header auth) | Checks the draft (platform character limits, Instagram media, https media, hashtag count, unsubstantiated claims such as "guaranteed"), then asks for approval in Slack with Approve / Request changes buttons, waiting up to 2 days. Approved posts go to a queue channel for a person to schedule with `social-publishing`; anything else goes back to the author. Nothing is auto-published. |

## Using them
1. Self-host n8n (Docker, pinned, e.g. `docker.n8n.io/n8nio/n8n:2.50.9`) or use the client's instance. Install and hosting need approval.
2. In the editor, use Workflows → Import from file. Each node that needs a credential shows red: create the credentials in n8n (HubSpot private-app token, Slack bot token with `chat:write`, SMTP, Google Analytics OAuth2 with read-only access, Header Auth). Credentials stay in n8n's encrypted store. They never go in these files.
3. Replace every `REPLACE_ME_` value, then run `python3 scripts/lint_workflow.py --ready <file>`.
   - Set `allowedOrigins` to the site's origin (`https://client.com`). That's CORS for browsers, not authentication: scripts ignore it, which is why the validator, honeypot and `ignoreBots` exist. Add Cloudflare Turnstile on busy forms.
4. Test with the Test URL first, then Publish. For lead intake, point the site form (web-build `Contact`) at the Production URL.
5. Set the timezone in Workflow settings (the weekly report runs at 08:00 local time). The Slack approval buttons need n8n reachable at a public `WEBHOOK_URL`.

## Editing
The Code-node logic lives in `code/*.js` and is unit-tested. Change it there, then run `node scripts/build.mjs` to rebuild `workflows/`. Don't hand-edit the JSON, or the next build will overwrite your change. Build output is deterministic (stable node ids), so git diffs stay small.

## Checks
```bash
node test/code.test.mjs                                   # Code-node logic, no n8n needed
python3 scripts/lint_workflow.py workflows/*.json         # connections, secrets, credential ids, https, JS syntax
N8N_HOME=<dir with node_modules/n8n> node scripts/validate_n8n.cjs workflows/*.json   # n8n's own node-parameter schemas
N8N_HOME=<dir> node test/n8n_live.mjs                     # real n8n: import, publish, execute, call webhooks
```
- **Linting other workflows:** use `lint_workflow.py` on any workflow from a client or the community before importing it, and on any export before sharing it, because exports can carry credential ids.
- **What the live test covers:** it swaps HubSpot, Slack, SMTP and GA4 for HTTP calls to a local mock. Every expression, branch and Code node then runs inside n8n, and the mock records what each service would have received.
- **What it doesn't cover:** the real APIs and the Slack button callback. Test those in the client's workspace with the Test URL.
- **Telemetry:** the live test turns it off (`N8N_DIAGNOSTICS_ENABLED=false`, and templates, banners and AI off). Do the same on agency instances. n8n 2.50.9 still fetched `api.n8n.io/api/mcp-servers` with all of those off (refused here and harmless). Block it at the firewall if a client needs zero outbound calls.
- **Memory:** a running n8n used about 6 GB in the test sandbox. The live test now waits for n8n to exit and force-kills it if needed.

## Notes
- **Personal data:** successful executions aren't saved (`saveDataSuccessExecution: none`), so lead details don't build up in n8n. Failed executions are kept so they can be retried; prune them under the client's retention policy. Name n8n and HubSpot in the privacy notice (web-build `legal`).
- **Error handling:** HubSpot and Slack retry three times and then continue, so one outage doesn't lose the Slack alert or the reply to the visitor. Add an Error Trigger workflow that alerts `#ops`.
- **Claude can build or edit workflows** through the n8n MCP server (`n8n-mcp`, see `mcp-setup`). Run the linter on what it produces.

## Tested
- Code-node logic is unit-tested, the linter passes, and n8n's `validateWorkflow` (from @n8n/workflow-sdk) reports nothing.
- End to end in n8n 2.50.9, sandbox only: import, publish and execute.
  - Weekly report for 2 clients.
  - Lead intake: valid lead, crawler (403), honeypot bot, missing fields, and invalid leads kept out of the CRM.
  - Social approval: approved, changes requested, and failing checks (422).
- Not yet run against live HubSpot, Slack, Google or SMTP accounts.
