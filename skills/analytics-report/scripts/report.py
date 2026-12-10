#!/usr/bin/env python3
"""report.py - branded marketing performance report (HTML + PDF) from CSV data.

  python3 report.py config.yaml --out renders/acme_2026-11_report

config.yaml:
  client, period_label, brand (path to brand.json), data (CSV with a `date` column + metric columns),
  current: [start, end], previous: [start, end]          (ISO dates; previous = comparison period)
  kpis: [{metric, label, agg: sum|mean|ratio, num, den, format: int|money|pct|float, good: up|down}]
  charts: [{type: line|bar, metric, label}]
  breakdown: {csv, dimension, metrics}                    (optional table, e.g. by channel/campaign)
  insights: [...], next_steps: [...]                      (written by a person/Claude after reading the numbers)
Outputs <out>.html, <out>.pdf (Chromium print), charts as PNG, and <out>_numbers.json for checking.
"""
import argparse
import base64
import datetime as dt
import io
import json
import os
import subprocess

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402
from jinja2 import Template  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def fmt(v, kind, cur="£"):
    if v is None or pd.isna(v):
        return "–"
    if kind == "money":
        return f"{cur}{v:,.0f}" if abs(v) >= 100 else f"{cur}{v:,.2f}"
    if kind == "pct":
        return f"{v * 100:.1f}%"
    if kind == "int":
        return f"{v:,.0f}"
    return f"{v:,.2f}"


def agg(df, k):
    a = k.get("agg", "sum")
    if a == "sum":
        return df[k["metric"]].sum()
    if a == "mean":
        return df[k["metric"]].mean()
    if a == "ratio":
        den = df[k["den"]].sum()
        return df[k["num"]].sum() / den if den else None
    raise ValueError(a)


def chart(df_cur, df_prev, c, colors, font):
    plt.rcParams.update({"font.family": [font, "DejaVu Sans"], "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": "#999999", "axes.labelcolor": colors["ink"], "xtick.color": "#666666", "ytick.color": "#666666"})
    fig, ax = plt.subplots(figsize=(7.2, 2.6), dpi=200)
    m = c["metric"]
    if c.get("type", "line") == "line":
        x = range(len(df_cur))
        ax.plot(x, df_cur[m].values, color=colors["accent"], lw=2.2, label="This period")
        if df_prev is not None and len(df_prev):
            ax.plot(range(len(df_prev)), df_prev[m].values, color="#9A9A9A", lw=1.4, ls="--", label="Previous period")
        ticks = list(range(0, len(df_cur), max(1, len(df_cur) // 6)))
        ax.set_xticks(ticks, [df_cur["date"].iloc[i].strftime("%d %b") for i in ticks])
        ax.legend(frameon=False, loc="upper left", fontsize=8)
    else:
        ax.bar(df_cur.iloc[:, 0].astype(str), df_cur[m].values, color=colors["accent"])
    ax.set_title(c.get("label", m), loc="left", fontsize=11, fontweight="bold", color=colors["ink"])
    ax.grid(axis="y", color="#E5E5E5", lw=0.6)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    fig.tight_layout()
    buf = io.BytesIO(); fig.savefig(buf, format="png"); plt.close(fig)
    return buf.getvalue()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config"); ap.add_argument("--out", required=True); ap.add_argument("--no-pdf", action="store_true")
    a = ap.parse_args()
    cfg = yaml.safe_load(open(a.config))
    base = os.path.dirname(os.path.abspath(a.config))
    rel = lambda p: p if os.path.isabs(p) else os.path.join(base, p)
    brand = json.load(open(rel(cfg["brand"]))) if cfg.get("brand") else {"name": "", "colors": {}, "fonts": {}}
    colors = {"bg": "#FFFFFF", "ink": "#141414", "accent": "#E4572E", "alt": "#2E4057", **brand.get("colors", {})}
    font = brand.get("fonts", {}).get("body", "Inter")
    cur_sym = cfg.get("currency", "£")
    df = pd.read_csv(rel(cfg["data"]), parse_dates=["date"]).sort_values("date")
    c0, c1 = map(pd.Timestamp, cfg["current"]); p0, p1 = map(pd.Timestamp, cfg["previous"])
    cur = df[(df.date >= c0) & (df.date <= c1)].reset_index(drop=True)
    prev = df[(df.date >= p0) & (df.date <= p1)].reset_index(drop=True)
    kpis, numbers = [], {}
    for k in cfg["kpis"]:
        v, pv = agg(cur, k), agg(prev, k) if len(prev) else None
        ch = (v - pv) / pv if pv not in (None, 0) and v is not None else None
        good = None if ch is None else ((ch >= 0) == (k.get("good", "up") == "up"))
        if k.get("format") == "pct" and v is not None and pv is not None:
            pp = round((v - pv) * 100, 2)  # rates: show percentage-point change, not relative change
            change = "0.00 pp" if pp == 0 else f"{'+' if pp > 0 else ''}{pp:.2f} pp"
            good = None if pp == 0 else (pp > 0) == (k.get("good", "up") == "up")   # no change is neutral, not red "-0.00"
        elif ch is not None and round(ch * 100, 1) == 0:
            change, good = "0.0%", None
        else:
            change = "–" if ch is None else f"{'+' if ch >= 0 else ''}{ch * 100:.1f}%"
        kpis.append({"label": k["label"], "value": fmt(v, k.get("format"), cur_sym), "prev": fmt(pv, k.get("format"), cur_sym),
                     "change": change, "good": good})
        numbers[k["label"]] = {"current": v, "previous": pv, "change": ch}
    charts = []
    os.makedirs(os.path.dirname(os.path.abspath(a.out)) or ".", exist_ok=True)
    for i, c in enumerate(cfg.get("charts", [])):
        png = chart(cur, prev, c, colors, font)
        open(f"{a.out}_chart{i + 1}.png", "wb").write(png)
        charts.append("data:image/png;base64," + base64.b64encode(png).decode())
    table = None
    if cfg.get("breakdown"):
        b = cfg["breakdown"]
        bd = pd.read_csv(rel(b["csv"]))
        cols = [b["dimension"]] + b["metrics"]
        bd = bd[cols].sort_values(b["metrics"][0], ascending=False)
        table = {"cols": [c.replace("_", " ").title() for c in cols],
                 "rows": [[f"{x:,.0f}" if isinstance(x, (int, float)) and abs(x) >= 100 else (f"{x:,.2f}" if isinstance(x, float) else x) for x in r]
                          for r in bd.itertuples(index=False)]}
    tpl = Template(open(os.path.join(HERE, "..", "templates", "report.html")).read())
    html = tpl.render(cfg=cfg, brand=brand, colors=colors, font=font, kpis=kpis, charts=charts, table=table,
                      generated=dt.date.today().strftime("%d %B %Y"),
                      logo=("file://" + rel(cfg["logo"])) if cfg.get("logo") else None)
    open(a.out + ".html", "w").write(html)
    json.dump(numbers, open(a.out + "_numbers.json", "w"), indent=1, default=float)
    print(f"Wrote {a.out}.html")
    if not a.no_pdf:
        js = os.path.join(HERE, "html2pdf.mjs")
        r = subprocess.run(["node", js, a.out + ".html", a.out + ".pdf"], capture_output=True, text=True)
        print(r.stdout.strip() or r.stderr.strip()[-500:])


if __name__ == "__main__":
    main()
