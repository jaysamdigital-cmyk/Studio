---
name: cloudflare-deploy
description: Deploy and run client websites and media on Cloudflare - Pages (static sites + Functions), Workers, R2 object storage for video/image libraries and delivery, D1 for form leads, Turnstile spam protection, custom domains, DNS, redirects, caching and security headers. Use when publishing a site, hosting or sharing large media files, storing form submissions, or setting up a client's domain on Cloudflare.
---

# Cloudflare deploy & media

## Access (needs the partner/client account; never commit credentials)
- `CLOUDFLARE_API_TOKEN`: create in dashboard → My Profile → API Tokens. Scope to the needed products only (Pages:Edit, Workers Scripts:Edit, R2:Edit, D1:Edit, DNS:Edit for one zone). One token per client account.
- `CLOUDFLARE_ACCOUNT_ID`: from the dashboard.
- Put both in your shell or a git-ignored `.env`, or in Claude Code cloud sessions as environment secrets.
- Optional MCP: Cloudflare's official plugin (`/plugin marketplace add cloudflare/skills`) adds skills plus remote MCP servers (docs, bindings, builds, observability, and the "code mode" API server at `https://mcp.cloudflare.com/mcp`). Authenticate via `/mcp` (OAuth). See `docs/ecosystem.md`.

## Deploy a site (Pages)
```bash
skills/cloudflare-deploy/scripts/deploy_pages.sh clients/acme/site acme-site                 # production
skills/cloudflare-deploy/scripts/deploy_pages.sh clients/acme/site acme-site --branch preview # preview URL for client review
```
The `web-build` starter already includes `functions/api/contact.ts` (Pages Function), `public/_headers` (security + cache headers) and a sitemap. Secrets for functions: `npx wrangler pages secret put LEAD_WEBHOOK_URL --project-name acme-site`.
Custom domain: dashboard → Workers & Pages → project → Custom domains (zone on Cloudflare = automatic DNS + TLS). Redirects: `public/_redirects` (`/old /new 301`).

## Media library on R2 (S3-compatible, no egress fees)
```bash
R2_BUCKET=agency-media skills/cloudflare-deploy/scripts/r2_media.sh create
skills/cloudflare-deploy/scripts/r2_media.sh put renders/acme_launch_v3.mp4 clients/acme/2026-12/acme_launch_v3.mp4
```
Delivery + uploads via the `workers/media-gateway` Worker (tested locally: auth, range requests for video scrubbing, immutable caching, listing):
```bash
cd skills/cloudflare-deploy/workers/media-gateway && npm ci
npx wrangler secret put UPLOAD_TOKEN && npx wrangler deploy
curl -X PUT -H "Authorization: Bearer $UPLOAD_TOKEN" -H "content-type: video/mp4" --data-binary @final.mp4 https://media-gateway.<subdomain>.workers.dev/m/clients/acme/final.mp4
```
Bulk/large transfers: `rclone` with an R2 S3 API token (`rclone copy renders r2:agency-media/clients/acme`), endpoint `https://<ACCOUNT_ID>.r2.cloudflarestorage.com`. For time-limited client download links use S3 presigned URLs (boto3 `generate_presigned_url`) rather than public objects.
Key layout: `clients/<client>/<yyyy-mm>/<file>_v<n>.<ext>`. Never overwrite a delivered version.

## Leads in D1
`npx wrangler d1 create agency-leads`, run `scripts/d1_leads.sql`, bind it as `LEADS_DB` in the Pages project (Settings → Bindings). The contact function writes every lead there and also forwards JSON to `LEAD_WEBHOOK_URL` (n8n/Make/Zapier/Slack/CRM).

## Spam protection
Turnstile (free): create a widget, put the site key in `site.json → turnstileSiteKey` and the secret as `TURNSTILE_SECRET`. The form also has a honeypot field.

## Testing without an account
- `npx wrangler deploy --dry-run` compiles a Worker and lists bindings.
- `npx wrangler dev` / `npx wrangler pages dev dist` run locally with simulated R2/D1/KV (state in `.wrangler/`, git-ignored). Put dev secrets in `.dev.vars` (git-ignored).

## Pricing notes (check current pages before quoting clients)
Pages: free tier covers most brochure sites. Workers: free tier 100k requests/day. R2: storage billed per GB-month, zero egress, free tier included. D1 and Turnstile have free tiers. Confirm on cloudflare.com/plans before committing a client.

## Approval rules
Deploying to production, changing DNS, or deleting buckets/objects affects live client systems: get explicit approval first and deploy previews for review.
