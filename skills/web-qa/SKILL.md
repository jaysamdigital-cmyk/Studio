---
name: web-qa
description: Automated website quality assurance with a real browser - crawls a live URL or local build, screenshots every page at mobile/tablet/desktop widths, and reports accessibility violations (axe-core, WCAG 2.2 AA), console/JS errors, failed requests, broken links, missing titles/alt text, horizontal overflow, and LCP/CLS/page weight. Use before launching or handing off any site, after changes, and for audits of prospects' websites.
---

# Web QA

```bash
cd skills/web-qa/scripts && npm ci        # once (installs axe-core; Playwright + Chromium must be available)
node skills/web-qa/scripts/qa.mjs https://client.com --pages 30 --out work/qa-client
node skills/web-qa/scripts/qa.mjs ./dist --out work/qa-local       # serves a local build itself
```
Output: `report.md` (summary table + issues by page, sorted by severity), `report.json`, full-page screenshots `<page>_<width>.png`. Exit code 1 if any critical/serious issue: usable as a CI gate.

Look at the screenshots (at least home at 375 and 1440 px) before calling a site done; automated checks miss visual problems.

## Severity
- **critical**: page fails to load / HTTP ≥400.
- **serious**: JS errors, failed requests, broken internal links, axe critical/serious (contrast, missing labels, missing alt), horizontal scroll on mobile, missing title.
- **moderate**: other axe violations, missing description, multiple H1, LCP > 2.5 s, CLS > 0.1, page > 2.5 MB.
- **minor**: oversized images.

## Notes
- Metrics are local and unthrottled. For client reports also run PageSpeed Insights (`https://pagespeed.web.dev`) or Lighthouse: `npx lighthouse <url> --chrome-flags="--headless" --output html --output-path report.html` (with `CHROME_PATH` pointing at Chromium if needed).
- axe-core finds ~30-50% of accessibility problems; keyboard-test the main flows and check focus order manually.
- For prospect audits (lead generation), crawl politely (`--pages 10`) and only public pages.
