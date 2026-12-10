# Freelance platforms: how the agency wins work

| Platform | Fees to freelancer (check current) | Notes |
|---|---|---|
| Upwork | Variable service fee per contract; Connects bought to apply | Agency accounts allowed. Off-platform payment for clients met there is banned for 2 years. No scraping or automation of applications (breaks ToS). |
| Fiverr / Fiverr Pro | 20% | Gig-based: package offers (Basic / Standard / Premium). Good fit for logo animations, 3D product renders, short ads. |
| Contra | 0% for freelancers (client pays) | Portfolio-first. |
| PeoplePerHour (UK) | Tiered | UK SMB clients. |
| Toptal / Malt / Freelancer.com | Varies | Malt strong in FR/DE/NL. |
| Dribbble / Behance | Free listing, paid pro | Portfolio discovery and job boards. |

## Proposal formula (keep under 150 words)
1. First line proves you read the brief: repeat their goal in your words, mention one detail.
2. One relevant portfolio link (not ten). Use a portfolio piece built with these skills.
3. How you'd do it: 3 short steps with timeline.
4. One clarifying question (raises reply rate).
5. Price and what's included, or a "starting from" with the variable named.

## Gig/package ideas mapped to skills
- Logo sting / 3D logo animation: `blender-3d logo` + `audio-post` (from 1-day turnaround)
- Product turntable renders: `blender-3d turntable`
- Social ad pack (9:16, 1:1, 16:9 + captions): `motion-graphics`, `video-edit`, `captions`
- Landing page on Cloudflare: `web-build` + `web-qa` + `seo-audit`
- SEO audit report: `seo-audit` + `analytics-report`
- Brand kit: `brand-kit` + `social-graphics`

Claude drafts; a human reviews and submits every proposal. Never automate submissions.

## Gig pack generator
`scripts/gigpack.py build examples/gigs.yaml --out gigpack/` writes `upwork.md` (title, overview, skills, portfolio
to-do, Project Catalog tiers), `fiverr.md` (title, tags, description, 3-package table, extras, FAQ, buyer
requirements, gallery list), `contra.md` and `gigs.csv`. `lint` checks the copy against each platform's field limits
(Fiverr title 80 chars starting "I will" with no & / " +, 5 tags of up to 20 chars, description 1,200, package
description 100; Upwork title 70, overview 5,000 with the first ~200 chars above the fold) and flags off-platform contact
details, links and ranking guarantees, which the platforms ban. Limits come from third-party guides (2026-12): confirm them
against the editor's own character counter.

Before publishing: replace every claim with the truth (no invented reviews, client counts or awards), make each portfolio
piece with the listed skill, and set prices from `business-ops/references/pricing.md` after the platform fee.
