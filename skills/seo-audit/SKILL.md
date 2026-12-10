---
name: seo-audit
description: Technical and on-page SEO audits of a live site or a local build - robots.txt, XML sitemaps, status codes, redirects, titles, meta descriptions, headings, canonicals, noindex conflicts, Open Graph, JSON-LD structured data, image alt/dimensions, broken links, thin content, orphan pages and duplicates - with a prioritised report and health score. Use for client SEO audits, pre-launch checks, prospect audits for sales, and monthly SEO reporting.
---

# SEO audit

```bash
python3 skills/seo-audit/scripts/seo_audit.py https://client.com --pages 200 --out work/seo-client
python3 skills/seo-audit/scripts/seo_audit.py ./dist --site-url https://client.com --out work/seo-prelaunch
python3 skills/seo-audit/scripts/seo_audit.py https://client.com --check-external     # also verify outbound links
```
Outputs `report.md` (issues grouped and ranked, health score), `pages.csv` (one row per URL: status, title/description length, H1, words, canonical, schema types), `issues.csv` (every issue with URL; good for a fix tracker). Verified against a fixture with planted problems (`fixtures/bad-site`): all 19 detected.

## Local SEO pack (`scripts/local_seo.py`)
For businesses that serve an area (trades, clinics, restaurants, shops). Fill `business.yaml` (canonical NAP, hours, one
entry per location, and a `gbp:` block copied by a human from the Business Profile dashboard) and `citations.csv`
(one row per directory listing). Example: `examples/local/`. Read `references/local-seo.md` first.
```bash
S=skills/seo-audit/scripts/local_seo.py; E=skills/seo-audit/examples/local
python3 $S nap $E/business.yaml $E/citations.csv [--fetch]   # NAP mismatches (name stuffing, old address/phone); --fetch reads public listing pages politely
python3 $S schema $E/business.yaml --out schema/             # LocalBusiness JSON-LD per location + missing fields
python3 $S pages $E/business.yaml dist/                      # location pages: city in title/H1/copy, schema+NAP, map link, thin/doorway pages
python3 $S report $E/business.yaml --nap nap.json --pages pages.json --out local-seo.md   # six-pillar scorecard, top-5 fixes, GBP checklist, review plan, citations (uk/us/de)
```
Tested on the fictional two-location example: found the keyword-stuffed Facebook name, an old address and phone on one
directory, an empty listing, a 96% city-swapped doorway page and a bare location page; scorecard and fixes reviewed.

## Turning an audit into deliverables
1. Run the crawl + `web-qa` (performance/accessibility) on the same site.
2. Group fixes by owner (dev, content, client) and effort; the high-severity rows first.
3. Write the report: executive summary (3 bullets), score, top 10 fixes with business impact, then the full CSV as an appendix. The `analytics-report` skill can render it as a branded PDF.

## Beyond the crawler (needs access or paid data)
| Need | Tool |
|---|---|
| Real rankings, clicks, indexing status | Google Search Console (API via a service account added as a user; `searchconsole` scope). Free. |
| Field Core Web Vitals | CrUX API / PageSpeed Insights API (free key). |
| Keyword volumes / competitor gaps | Google Keyword Planner (Ads account), or paid: Ahrefs, Semrush, DataForSEO (pay-as-you-go API, cheapest for automation). |
| Local SEO | Google Business Profile (API requires approval), consistent NAP citations, `LocalBusiness` schema (included in `web-build`). |
| AI search visibility (ChatGPT, Perplexity, AI Overviews) | Clear entity facts on About pages, FAQ schema, cited original data, `llms.txt` (emerging, low cost to add). |

See `references/onpage-checklist.md` for content optimisation rules.
