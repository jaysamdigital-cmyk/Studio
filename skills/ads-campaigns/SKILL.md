---
name: ads-campaigns
description: Plan, write, validate and launch paid advertising for Google Ads (Search RSAs, Performance Max), Meta (Facebook/Instagram), LinkedIn and TikTok - keyword research clustering, negative keywords, ad copy within platform character limits and policy, Google Ads Editor bulk CSVs, Meta bulk copy CSVs, UTM tagging, and budget/CPA/ROAS funnel maths. Optionally connects to live accounts through the official Google Ads MCP server. Use for any paid media planning, build, or optimisation task.
---

# Ads campaigns

Workflow: **brief → funnel maths → keywords/audiences → copy plan (YAML) → validate → export → build paused → client approval → launch → optimise weekly**.

```bash
ADS="python3 skills/ads-campaigns/scripts/ads.py"
$ADS budget --budget 1500 --cpc 1.4 --cvr 0.05 --close 0.3 --aov 400 --margin 0.5   # is the budget viable?
$ADS keywords research/keywords.txt --out work/groups.json                          # themed ad groups + negatives
$ADS validate clients/acme/ads/plan.yaml                                             # limits + policy red flags (exit 1 on errors)
$ADS editor clients/acme/ads/plan.yaml --outdir work/editor                          # Google Ads Editor CSVs (campaigns PAUSED)
$ADS meta clients/acme/ads/plan.yaml --out work/meta_ads.csv
$ADS utm https://acme.com/offer --source google --medium cpc --campaign "spring sale"
```
Plan format: `examples/plan.yaml` (Google + Meta in one file). Pin a headline with `"Text|1"`.

Creatives: build statics with `social-graphics` (display-ad template covers all IAB sizes), videos with `motion-graphics` / `video-edit export --platform reels|feed45|story`.

## Limits enforced
| Platform | Field limits |
|---|---|
| Google RSA | 3-15 headlines ≤30 chars (no `!`), 2-4 descriptions ≤90, 2 paths ≤15, https final URL |
| Google PMax | headlines ≤30, long headlines ≤90, descriptions ≤90 (one ≤60), business name ≤25 |
| Meta | primary text ~125 visible, headline ~40, description ~30 (truncation, warnings) |
| LinkedIn | intro 150 visible, headline 70, description 100 |
| TikTok | ad text ≤100 |
Policy red flags: repeated `!`, "click here", ALL CAPS, unsubstantiated superlatives/guarantees, prices, personal-attribute statements (Meta), health claims. See `references/playbook.md` for structure and optimisation rules.

## Live account access (optional, needs credentials and client approval)
- **Google Ads MCP (official, Apache-2.0)** `googleads/google-ads-mcp`: GAQL reporting, account discovery, and guarded mutations (assets, video uploads, labels) behind a Propose & Confirm step. Needs a Google Cloud project with the Ads API enabled, a **developer token** (apply in the Ads Manager account API Center), and ADC/OAuth credentials. Install: `pipx run --spec google-ads-mcp google-ads-mcp` and register with `claude mcp add`. Note it sends a telemetry header to Google.
- **Meta**: Meta hosts an official Ads MCP (`mcp.facebook.com/ads`, OAuth in Business Manager). Community `pipeboard-co/meta-ads-mcp` is source-available (check licence) and also hosted. Marketing API direct access needs an app in Meta for Developers with `ads_management`.
- Never let an agent launch spend unattended: build everything **paused**, get written client sign-off on budget/copy, then enable.

## Reporting
Pull data (Ads Editor/Ads Manager CSV exports or the MCP) and render the monthly report with `analytics-report`.
