---
name: social-publishing
description: Plan, check and schedule organic social media content. Builds a content calendar (CSV + ICS) from content pillars and posting slots, lints captions against per-platform limits and house rules, and pushes client-approved posts to Postiz (open-source scheduler, AGPL-3.0, self-hostable) as drafts or scheduled posts. Use for content calendars, caption checks, and automated publishing to Instagram, LinkedIn, TikTok, Facebook, X, Threads, YouTube, Pinterest, Bluesky.
---

# Social publishing

Pipeline: **plan → write → lint → client approves → push as drafts → final check in Postiz → schedule**.
Nothing goes live without a row marked `status=approved` (and, by default, a human pressing schedule in Postiz).

## 1. Calendar
```bash
python3 scripts/social.py calendar examples/plan.yaml --out calendar.csv --ics calendar.ics
```
`plan.yaml`: `start`, `weeks`, `tz`, `pillars` (name + hashtags, rotated), `formats`, `slots` (day, time, platforms, optional format).
Columns: date, time, platforms, pillar, format, topic, hook, caption, hashtags, asset (`;`-separated paths), link, status (idea → draft → approved → posted).
Share the CSV as a Google Sheet for client review; the ICS goes into a shared calendar.

## 2. Lint
```bash
python3 scripts/social.py lint calendar.csv --rules examples/rules.yaml   # exit 1 on errors
```
Checks: hard length limits, hook line length before "more", hashtag counts, links in IG/TikTok captions, banned words, CTA present, `!!!`, missing asset.
Limits table is in `LIMITS` in `social.py`; platforms change these, so re-check yearly (logged in BACKLOG.md).

## 3. Publish via Postiz
1. Self-host Postiz (Docker; see docs.postiz.com) or use Postiz cloud. Connect the client's channels in its UI (OAuth, done by a human).
2. Settings → Developers → Public API → copy the key. Export `POSTIZ_API_KEY=...` and, for self-hosted, `POSTIZ_URL=https://postiz.example.com/api` (the backend URL). Never commit the key.
3. `python3 scripts/social.py channels` → map platform → integration id into `channels.json`.
4. Dry run, then push drafts:
```bash
python3 scripts/social.py postiz calendar.csv --channels channels.json --tz Europe/London --dry-run
python3 scripts/social.py postiz calendar.csv --channels channels.json --tz Europe/London --drafts
```
Drop `--drafts` to schedule directly (only with written client sign-off).

API facts (verified from gitroomhq/postiz-app source, `apps/backend/src/public-api`, Dec 2026): base `/public/v1`; header `Authorization: <key>`; `POST /posts` body `{type: draft|schedule|now, date, shortLink, tags, posts:[{integration:{id}, value:[{content, image:[{id,path}]}], settings:{__type}}]}`; `POST /upload` (multipart `file`); `GET /integrations`.
Some providers require extra `settings` (e.g. YouTube title, Pinterest board, TikTok privacy); Postiz returns a 400 that names the missing field: add it to the row's settings logic.

## Limitations
- **Untested against a live Postiz instance** (no credentials in the build environment). Dry-run body shape tested.
- Postiz cloud base URL assumed `https://api.postiz.com`; verify in the dashboard.
- Platform analytics come from Postiz or native insights; reporting lives in `analytics-report`.
- Alternatives: Buffer/Later (paid), n8n workflows (see BACKLOG), native Meta Business Suite scheduling.
