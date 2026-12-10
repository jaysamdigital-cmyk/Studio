---
name: lead-gen
description: Find and qualify agency leads, then draft compliant outreach. Audits prospects' public websites (HTTPS, mobile, speed, analytics/pixels, CMS, CTA, contact options, structured data, stale copyright) into a scored leads.csv with pitchable findings, generates personalised first-touch email drafts for human review, and covers freelance platform proposals (Upwork, Fiverr, Contra) and outreach law (UK PECR/GDPR, CAN-SPAM, CASL). Use for prospecting, lead lists, cold outreach and proposal writing.
---

# Lead generation

## Workflow
1. **Build a list** of business websites in a niche/area (e.g. Google Maps results for "dentist Leeds" copied by hand, directory listings, Companies House). One URL per line in `urls.txt`, or a CSV with a `url`/`website` column.
2. **Audit**: `python3 scripts/prospect.py audit urls.txt --out leads.csv` (1 s delay per site by default; homepage only).
   Each lead gets `score` 0–100 (bigger = more we can fix), `tier` hot ≥45 / warm ≥25 / cold, plus `findings`, `cms`, `trackers`, published contact email/phone, social links.
3. **Deepen the top 10** with `seo-audit` and `web-qa` to produce a free mini-audit PDF (`analytics-report` styling) as the lead magnet.
4. **Draft outreach**: `python3 scripts/prospect.py pitch leads.csv --sender sender.json --out outreach/` → one markdown draft per lead with the top 3 findings. A human writes the personal first line and sends from their own mailbox.
5. Log in the CRM / `clients/_pipeline.csv` (see business-ops), follow up day 4 and day 11, then stop.

**Freelance profiles and gigs**: `python3 scripts/gigpack.py build examples/gigs.yaml --out gigpack/` turns one YAML of offers (each mapped to studio skills) into paste-ready Upwork, Fiverr and Contra copy, linted against field limits and platform rules. A human pastes and publishes.

Read `references/compliance.md` before any campaign; `references/freelance-platforms.md` for Upwork/Fiverr proposals and package ideas.

## Rules
- Public business pages only, honest User-Agent, rate-limited. No LinkedIn scraping, no bought lists, no automated sending or platform-application bots.
- Every email includes identity, postal address and opt-out. Keep a suppression list.

## Tested
Audit against a planted bad site (score 77/hot, all major issues found), a clean Astro build (27/warm: no HTTPS on localhost, no analytics) and an unreachable host. Pitch drafts rendered. Not yet run against live third-party sites from this environment.

Gig pack: 7 example offers lint clean (0 errors; warnings only for portfolio assets not yet made); the linter caught a 21-character tag.

## Limitations / backlog
- No JS rendering (sites built entirely client-side may be under-read); Playwright mode is a backlog item.
- PageSpeed Insights API (free key) would add Core Web Vitals per lead: backlog.
- Finding decision-maker names is manual.
