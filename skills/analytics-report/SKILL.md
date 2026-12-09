---
name: analytics-report
description: Produce branded monthly/weekly marketing performance reports (PDF + HTML) for clients from GA4, Google Ads, Meta Ads, Search Console or any CSV export - KPI cards with period-over-period change, trend charts in brand colours, channel/campaign breakdown tables, written insights and next steps. Includes a GA4 Data API puller. Use for client reporting, campaign wrap-ups, and data-backed sales audits.
---

# Analytics report

```bash
python3 skills/analytics-report/scripts/ga4_pull.py --property 123456789 --start 2026-10-01 --end 2026-11-30 --out work/acme/daily.csv
# + export Ads/Meta spend by day (platform CSV) and merge on date into the same CSV (pandas), or add columns by hand
python3 skills/analytics-report/scripts/report.py clients/acme/reports/2026-11.yaml --out renders/acme/acme_report_2026-11
```
Config example: `examples/report.yaml` (+ `daily.csv`, `channels.csv` synthetic data). Output: PDF (A4, Chromium print), HTML, chart PNGs, and `_numbers.json` with every figure used.

## Writing the insights (the part clients pay for)
1. Read `_numbers.json` and the charts. Find the 3 biggest changes and explain each with evidence (campaign launched, seasonality, tracking change, site issue).
2. Tie every insight to the client's goal (revenue, leads, cost per lead), not vanity metrics.
3. Next steps: specific actions, owner, date. Max 5.
4. Never invent causes. If unsure, say what you'd check. State attribution caveats when mixing GA4 and ad-platform conversions.
5. Put the 1-sentence verdict in `summary`.

## KPI config
`agg: sum` (default), `mean`, or `ratio` with `num`/`den` (ROAS = revenue/spend, CVR = conversions/sessions, CPA = spend/conversions). `format: money|int|pct|float`; `good: down` for costs. Rates show change in percentage points.

## Data sources and access
| Source | How | Access needed |
|---|---|---|
| GA4 | `ga4_pull.py` (Data API) | service account added as Viewer on the property |
| Google Ads | Ads UI report download, or Google Ads MCP / API (GAQL) | developer token + OAuth |
| Meta Ads | Ads Manager export, or Marketing API Insights | system user token with `ads_read` |
| Search Console | Search Console API (`searchanalytics.query`) | service account added as user |
| Looker Studio | free live dashboards for clients who want self-serve; use this report for the monthly narrative |

## Rules
- Check numbers against the platform UI for at least one KPI before sending.
- Keep client data in the client folder or secure storage, never in this repo.
- Use the `dataviz` principles: start bar axes at zero, label units, no 3D/pie for comparisons.
