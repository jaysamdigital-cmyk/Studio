#!/usr/bin/env python3
"""Pull daily GA4 metrics into the CSV format report.py reads.

  pip install google-analytics-data
  export GOOGLE_APPLICATION_CREDENTIALS=/secure/path/service-account.json   # never commit this file
  python3 ga4_pull.py --property 123456789 --start 2026-10-01 --end 2026-11-30 --out daily.csv
  python3 ga4_pull.py --property 123456789 --start 2026-11-01 --end 2026-11-30 --dimension sessionDefaultChannelGroup --out channels.csv

Access: in GA4 Admin > Property access management, add the service account's email as Viewer.
Metric names: https://developers.google.com/analytics/devguides/reporting/data/v1/api-schema
"""
import argparse
import csv


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--property", required=True); ap.add_argument("--start", required=True); ap.add_argument("--end", required=True)
    ap.add_argument("--metrics", default="sessions,totalUsers,conversions,purchaseRevenue,engagementRate")
    ap.add_argument("--dimension", default="date"); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    from google.analytics.data_v1beta import BetaAnalyticsDataClient
    from google.analytics.data_v1beta.types import DateRange, Dimension, Metric, RunReportRequest
    client = BetaAnalyticsDataClient()
    metrics = a.metrics.split(",")
    req = RunReportRequest(property=f"properties/{a.property}", dimensions=[Dimension(name=a.dimension)],
                           metrics=[Metric(name=m) for m in metrics], date_ranges=[DateRange(start_date=a.start, end_date=a.end)],
                           limit=100000)
    resp = client.run_report(req)
    rename = {"totalUsers": "users", "purchaseRevenue": "revenue", "sessionDefaultChannelGroup": "channel", "keyEvents": "conversions"}
    with open(a.out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow([rename.get(a.dimension, a.dimension)] + [rename.get(m, m) for m in metrics])
        rows = []
        for r in resp.rows:
            d = r.dimension_values[0].value
            if a.dimension == "date":
                d = f"{d[:4]}-{d[4:6]}-{d[6:]}"
            rows.append([d] + [mv.value for mv in r.metric_values])
        w.writerows(sorted(rows))
    print(f"{len(resp.rows)} rows -> {a.out}")


if __name__ == "__main__":
    main()
