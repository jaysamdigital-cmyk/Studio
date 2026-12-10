#!/usr/bin/env python3
"""gigpack.py - freelance profile + gig copy pack (Upwork, Fiverr, Contra) from one YAML, linted against field limits.

  python3 gigpack.py build gigs.yaml --out gigpack/      # one markdown file per platform + gigs.csv, lint report
  python3 gigpack.py lint gigs.yaml                       # limits + rules only (exit 1 on errors)

Field limits come from LIMITS below (checked 2026-12 against third-party guides; platforms change them, so confirm in the
live editor's character counter). Claude drafts; a human pastes and publishes. Never automate posting or applications.
"""
import argparse
import csv
import re
import sys
from pathlib import Path

import yaml

LIMITS = {
    "upwork.title": 70, "upwork.overview": 5000, "upwork.overview_fold": 200, "upwork.portfolio_title": 40,
    "upwork.project_title": 75, "upwork.skills": 15,
    "fiverr.title": 80, "fiverr.description": 1200, "fiverr.tags": 5, "fiverr.tag_len": 20,
    "fiverr.package_name": 35, "fiverr.package_desc": 100, "fiverr.faq_q": 80, "fiverr.faq_a": 300,
    "contra.headline": 60, "contra.service_title": 60, "contra.service_desc": 1000,
}
FIVERR_BANNED_TITLE = set('&/"+')
BANNED_PHRASES = [r"\bemail me\b", r"\bwhatsapp\b", r"\bskype\b", r"\btelegram\b", r"\bpaypal\b", r"\bbank transfer\b",
                  r"@[a-z0-9-]+\.[a-z]", r"https?://", r"\bguarantee(d)? (first page|ranking|#1)", r"\b100% (ranking|results)\b"]


class Lint:
    def __init__(self):
        self.rows = []

    def add(self, level, where, msg):
        self.rows.append((level, where, msg))

    def length(self, where, text, key, level="ERROR"):
        n, lim = len(text or ""), LIMITS[key]
        if n > lim:
            self.add(level, where, f"{n}/{lim} chars")
        return n

    def words(self, where, text):
        for p in BANNED_PHRASES:
            if re.search(p, text or "", re.I):
                self.add("ERROR", where, f"off-platform contact, link or promise ({p}) — platforms ban these")


def lint(d):
    L = Lint()
    up = d.get("upwork", {})
    L.length("upwork.title", up.get("title"), "upwork.title")
    ov = up.get("overview", "")
    L.length("upwork.overview", ov, "upwork.overview")
    first = ov.strip().split("\n")[0]
    if len(first) > LIMITS["upwork.overview_fold"]:
        L.add("WARN", "upwork.overview", f"first line {len(first)} chars: only ~{LIMITS['upwork.overview_fold']} show before 'more'")
    L.words("upwork.overview", ov)
    if len(up.get("skills", [])) > LIMITS["upwork.skills"]:
        L.add("ERROR", "upwork.skills", f"{len(up['skills'])}/{LIMITS['upwork.skills']}")
    for i, pf in enumerate(up.get("portfolio", [])):
        L.length(f"upwork.portfolio[{i}].title", pf.get("title"), "upwork.portfolio_title")
        if not pf.get("asset"):
            L.add("WARN", f"upwork.portfolio[{i}]", "no asset yet: render one with the listed skill before publishing")
    for g in d.get("gigs", []):
        w = f"gig:{g['id']}"
        t = g.get("fiverr_title", "")
        if not t.lower().startswith("i will "):
            L.add("ERROR", w + ".fiverr_title", "must start with 'I will '")
        L.length(w + ".fiverr_title", t, "fiverr.title")
        if FIVERR_BANNED_TITLE & set(t):
            L.add("ERROR", w + ".fiverr_title", f"contains {''.join(sorted(FIVERR_BANNED_TITLE & set(t)))} (not allowed)")
        L.length(w + ".upwork_title", g.get("upwork_title", ""), "upwork.project_title")
        L.length(w + ".description", g.get("description", ""), "fiverr.description")
        L.words(w + ".description", g.get("description", ""))
        tags = g.get("tags", [])
        if len(tags) != LIMITS["fiverr.tags"]:
            L.add("WARN", w + ".tags", f"{len(tags)} tags: use exactly {LIMITS['fiverr.tags']}")
        for tg in tags:
            if len(tg) > LIMITS["fiverr.tag_len"]:
                L.add("ERROR", w + ".tags", f"'{tg}' {len(tg)}/{LIMITS['fiverr.tag_len']}")
        pk = g.get("packages", [])
        if len(pk) != 3:
            L.add("WARN", w + ".packages", "use 3 packages (Basic / Standard / Premium)")
        prices = [p.get("price", 0) for p in pk]
        if prices != sorted(prices):
            L.add("ERROR", w + ".packages", "prices must rise Basic → Premium")
        for p in pk:
            L.length(f"{w}.{p.get('name')}.name", p.get("name", ""), "fiverr.package_name")
            L.length(f"{w}.{p.get('name')}.desc", p.get("desc", ""), "fiverr.package_desc")
            for k in ("days", "revisions"):
                if k not in p:
                    L.add("ERROR", f"{w}.{p.get('name')}", f"missing {k}")
        for q in g.get("faq", []):
            L.length(w + ".faq.q", q["q"], "fiverr.faq_q"); L.length(w + ".faq.a", q["a"], "fiverr.faq_a")
        if not g.get("requirements"):
            L.add("WARN", w, "no buyer requirements (questions asked at order time)")
        if not g.get("skills"):
            L.add("WARN", w, "not mapped to any studio skill")
        else:
            root = Path(__file__).resolve().parents[2]
            for s in g["skills"]:
                if not (root / s / "SKILL.md").exists():
                    L.add("ERROR", w + ".skills", f"unknown skill {s}")
        L.length(w + ".contra_title", g.get("contra_title", g.get("upwork_title", "")), "contra.service_title", "WARN")
    return L


def money(cur, v):
    return f"{cur}{v:,.0f}"


def build(d, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    cur = d.get("currency", "£")
    up = d.get("upwork", {})
    o = [f"# Upwork — {d.get('agency', '')}\n", "Paste into the profile editor. Character counts in brackets.\n",
         f"## Title ({len(up.get('title', ''))}/{LIMITS['upwork.title']})\n{up.get('title', '')}\n",
         f"## Hourly rate\n{money(cur, up.get('hourly', 0))}/hr (internal floor — quote fixed-price projects where possible)\n",
         f"## Overview ({len(up.get('overview', ''))}/{LIMITS['upwork.overview']})\n{up.get('overview', '').strip()}\n",
         "## Skills\n" + ", ".join(up.get("skills", [])) + "\n", "## Portfolio pieces to make first\n"]
    for pf in up.get("portfolio", []):
        o.append(f"- **{pf['title']}** — {pf.get('desc', '')} _(made with: {', '.join(pf.get('skills', []))}; asset: {pf.get('asset') or 'TODO'})_")
    o.append("\n## Project Catalog offers\n")
    for g in d["gigs"]:
        o.append(f"### {g['upwork_title']}\n{g['description'].strip()}\n")
        o.append("| Tier | Price | Delivery | Revisions | Includes |\n|---|---|---|---|---|")
        for p in g["packages"]:
            o.append(f"| {p['name']} | {money(cur, p['price'])} | {p['days']} days | {p['revisions']} | {p['desc']} |")
        o.append("")
    (out / "upwork.md").write_text("\n".join(o))

    f = [f"# Fiverr gigs — {d.get('agency', '')}\n", "One section per gig. Fiverr adds its fee on top for buyers and takes a cut from sellers: price accordingly.\n"]
    for g in d["gigs"]:
        f += [f"## {g['fiverr_title']}  ({len(g['fiverr_title'])}/{LIMITS['fiverr.title']})\n",
              f"**Category:** {g.get('category', 'choose in editor')}  ", f"**Tags:** {', '.join(g.get('tags', []))}\n",
              f"### Description ({len(g['description'].strip())}/{LIMITS['fiverr.description']})\n{g['description'].strip()}\n",
              "### Packages\n| | " + " | ".join(p["name"] for p in g["packages"]) + " |\n|---|" + "---|" * len(g["packages"]),
              "| Description | " + " | ".join(p["desc"] for p in g["packages"]) + " |",
              "| Price | " + " | ".join(money(cur, p["price"]) for p in g["packages"]) + " |",
              "| Delivery | " + " | ".join(f"{p['days']} days" for p in g["packages"]) + " |",
              "| Revisions | " + " | ".join(str(p["revisions"]) for p in g["packages"]) + " |"]
        feats = sorted({k for p in g["packages"] for k in p.get("includes", {})})
        for k in feats:
            cell = lambda v: "✓" if v is True else "—" if v in (False, None) else str(v)
            f.append(f"| {k} | " + " | ".join(cell(p.get("includes", {}).get(k)) for p in g["packages"]) + " |")
        if g.get("extras"):
            f.append("\n**Gig extras:** " + "; ".join(f"{e['name']} +{money(cur, e['price'])}" for e in g["extras"]))
        f.append("\n### FAQ")
        f += [f"**{q['q']}**  \n{q['a']}\n" for q in g.get("faq", [])]
        f.append("### Buyer requirements")
        f += [f"{i}. {r}" for i, r in enumerate(g.get("requirements", []), 1)]
        f.append(f"\n### Gallery to prepare\n" + "\n".join(f"- {x}" for x in g.get("gallery", [])))
        f.append(f"\n_Internal: delivered with skills {', '.join(g.get('skills', []))}._\n\n---\n")
    (out / "fiverr.md").write_text("\n".join(f))

    c = [f"# Contra — {d.get('agency', '')}\n", f"**Headline:** {d.get('contra', {}).get('headline', up.get('title', ''))}\n"]
    for g in d["gigs"]:
        lo = g["packages"][0]["price"]
        c.append(f"## {g.get('contra_title', g['upwork_title'])}\nFrom {money(cur, lo)} · {g['packages'][0]['days']}+ days\n\n{g['description'].strip()[:LIMITS['contra.service_desc']]}\n")
    (out / "contra.md").write_text("\n".join(c))

    with open(out / "gigs.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "fiverr_title", "upwork_title", "tier", "price", "days", "revisions", "skills"])
        for g in d["gigs"]:
            for p in g["packages"]:
                w.writerow([g["id"], g["fiverr_title"], g["upwork_title"], p["name"], p["price"], p["days"], p["revisions"], " ".join(g.get("skills", []))])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["build", "lint"]); ap.add_argument("yaml"); ap.add_argument("--out", default="gigpack")
    a = ap.parse_args()
    d = yaml.safe_load(open(a.yaml))
    L = lint(d)
    for lvl, w, m in L.rows:
        print(f"{lvl:5} {w}: {m}")
    errs = sum(1 for r in L.rows if r[0] == "ERROR")
    print(f"lint: {errs} errors, {len(L.rows) - errs} warnings, {len(d.get('gigs', []))} gigs")
    if a.cmd == "build":
        build(d, Path(a.out)); print(f"wrote {a.out}/upwork.md fiverr.md contra.md gigs.csv")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
