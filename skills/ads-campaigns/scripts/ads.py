#!/usr/bin/env python3
"""ads.py - paid media toolkit (Google Ads, Meta, LinkedIn, TikTok) with no API access needed.

  validate   Check an ad copy plan (YAML/JSON) against platform limits and policy red flags
  editor     Export Google Ads Editor CSVs (campaigns, ad groups, keywords, RSAs, negatives) for bulk import
  meta       Export a Meta Ads bulk-import style CSV of ad copy variants
  keywords   Cluster a keyword list into themed ad groups and suggest negatives
  utm        Build UTM-tagged URLs (consistent naming)
  budget     Funnel maths: budget -> clicks -> leads -> sales, CPA/ROAS targets, break-even CPC
"""
import argparse
import collections
import csv
import json
import math
import os
import re
import sys
import urllib.parse

import yaml

LIMITS = {
    "google_rsa": {"headline": 30, "description": 90, "path": 15, "headlines_min": 3, "headlines_max": 15,
                   "descriptions_min": 2, "descriptions_max": 4},
    "google_pmax": {"headline": 30, "long_headline": 90, "description": 90, "short_description": 60, "business_name": 25},
    "meta": {"primary_text": 125, "headline": 40, "description": 30},   # recommended (truncation) limits
    "linkedin": {"intro": 150, "headline": 70, "description": 100},
    "tiktok": {"text": 100},
}
RED_FLAGS = [
    (r"!{2,}", "Google disallows repeated exclamation marks; max 1 '!' per ad and none in headlines"),
    (r"\b(click here)\b", "Google disallows generic 'click here' calls to action"),
    (r"\b[A-Z]{4,}\b", "excessive capitalisation is disapproved (unless a trademark/acronym)"),
    (r"(\$|£|€)\s?\d", "price claims must match the landing page exactly"),
    (r"\b(best|#1|number one|guaranteed|cheapest)\b", "superlatives/guarantees need third-party substantiation on the landing page"),
    (r"\b(you('re)? (fat|overweight|in debt|depressed|single)|are you (fat|broke))\b", "Meta personal-attributes policy: don't assert or imply personal characteristics"),
    (r"\b(lose \d+ ?(lbs|kg|pounds))\b", "health/weight-loss claims are restricted"),
    (r"(.)\1{4,}", "gimmicky repeated characters"),
]


def load(p):
    with open(p) as f:
        return yaml.safe_load(f) if p.endswith((".yml", ".yaml")) else json.load(f)


def check_text(text, limit, label, problems, where):
    n = len(text)
    if n > limit:
        problems.append(("ERROR", where, f"{label} is {n}/{limit} chars: '{text}'"))
    for pat, msg in RED_FLAGS:
        if re.search(pat, text, re.I if "best" in pat or "click" in pat or "you" in pat or "lose" in pat else 0):
            problems.append(("WARN", where, f"{label} '{text}': {msg}"))
    if label == "headline" and "!" in text:
        problems.append(("ERROR", where, f"headline contains '!' (not allowed in Google headlines): '{text}'"))


def c_validate(a):
    plan = load(a.plan)
    problems = []
    for camp in plan.get("campaigns", []):
        plat = camp.get("platform", "google")
        for ag in camp.get("ad_groups", []):
            where = f"{camp['name']} > {ag['name']}"
            for ad in ag.get("ads", []):
                if plat == "google":
                    L = LIMITS["google_rsa"]
                    hs, ds = ad.get("headlines", []), ad.get("descriptions", [])
                    if not (L["headlines_min"] <= len(hs) <= L["headlines_max"]):
                        problems.append(("ERROR", where, f"RSA needs 3-15 headlines (has {len(hs)}); aim for 10-15"))
                    elif len(hs) < 10:
                        problems.append(("WARN", where, f"only {len(hs)} headlines; 10-15 improves Ad Strength"))
                    if not (L["descriptions_min"] <= len(ds) <= L["descriptions_max"]):
                        problems.append(("ERROR", where, f"RSA needs 2-4 descriptions (has {len(ds)})"))
                    low = [h.lower() for h in hs]
                    for d in {h for h in low if low.count(h) > 1}:
                        problems.append(("ERROR", where, f"duplicate headline '{d}'"))
                    for h in hs:
                        check_text(str(h).split("|")[0], L["headline"], "headline", problems, where)
                    for d in ds:
                        check_text(str(d), L["description"], "description", problems, where)
                    for p in ad.get("paths", []):
                        if len(p) > L["path"]:
                            problems.append(("ERROR", where, f"path '{p}' is {len(p)}/15"))
                    kws = " ".join(k.strip("[]\"+") for k in ag.get("keywords", [])).lower().split()
                    if kws and not any(any(w in h.lower() for w in set(kws)) for h in hs):
                        problems.append(("WARN", where, "no headline contains a keyword term (relevance/Quality Score)"))
                    if not ad.get("final_url", "").startswith("https://"):
                        problems.append(("ERROR", where, "final_url must be https"))
                elif plat in ("meta", "linkedin", "tiktok"):
                    L = LIMITS[plat]
                    for field, lim in L.items():
                        for v in ad.get(field + "s", [ad.get(field)] if ad.get(field) else []):
                            if len(v) > lim:
                                problems.append(("WARN" if plat == "meta" else "ERROR", where,
                                                 f"{field} {len(v)}/{lim} chars (will truncate): '{v[:60]}...'"))
                            check_text(v, 10 ** 6, field, problems, where)
    errs = sum(1 for p in problems if p[0] == "ERROR")
    for lvl, where, msg in problems:
        print(f"{lvl:5} {where}: {msg}")
    print(f"\n{errs} errors, {len(problems) - errs} warnings")
    sys.exit(1 if errs else 0)


def c_editor(a):
    plan = load(a.plan)
    os.makedirs(a.outdir, exist_ok=True)
    rows_c, rows_ag, rows_kw, rows_ad, rows_neg = [], [], [], [], []
    for camp in plan["campaigns"]:
        if camp.get("platform", "google") != "google":
            continue
        cn = camp["name"]
        rows_c.append({"Campaign": cn, "Campaign Type": camp.get("type", "Search"), "Budget": camp.get("daily_budget", 20),
                       "Budget type": "Daily", "Bid Strategy Type": camp.get("bidding", "Maximize conversions"),
                       "Networks": "Google search", "Languages": camp.get("language", "en"),
                       "Location": ";".join(camp.get("locations", [])), "Campaign Status": "Paused"})
        for n in camp.get("negatives", []):
            mt, kw = match_type(n)
            rows_neg.append({"Campaign": cn, "Keyword": kw, "Criterion Type": f"Campaign Negative {mt}"})
        for ag in camp["ad_groups"]:
            rows_ag.append({"Campaign": cn, "Ad Group": ag["name"], "Max CPC": ag.get("max_cpc", ""), "Ad Group Status": "Enabled"})
            for k in ag.get("keywords", []):
                mt, kw = match_type(k)
                rows_kw.append({"Campaign": cn, "Ad Group": ag["name"], "Keyword": kw, "Criterion Type": mt, "Status": "Enabled"})
            for ad in ag.get("ads", []):
                r = {"Campaign": cn, "Ad Group": ag["name"], "Ad type": "Responsive search ad", "Final URL": ad["final_url"],
                     "Path 1": (ad.get("paths") or ["", ""])[0], "Path 2": (ad.get("paths") or ["", ""])[1] if len(ad.get("paths", [])) > 1 else "",
                     "Status": "Enabled"}
                for i, h in enumerate(ad["headlines"][:15], 1):
                    text, _, pin = str(h).partition("|")
                    r[f"Headline {i}"] = text.strip()
                    if pin.strip():
                        r[f"Headline {i} position"] = pin.strip()
                for i, d in enumerate(ad["descriptions"][:4], 1):
                    r[f"Description {i}"] = d
                rows_ad.append(r)
    for name, rows in (("campaigns", rows_c), ("ad_groups", rows_ag), ("keywords", rows_kw), ("ads", rows_ad), ("negatives", rows_neg)):
        if not rows:
            continue
        cols = list(dict.fromkeys(k for r in rows for k in r))
        with open(os.path.join(a.outdir, f"{name}.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)
        print(f"{name}.csv: {len(rows)} rows")
    print(f"Import in Google Ads Editor: Account > Import > From file (one CSV at a time, campaigns first). Campaigns are created PAUSED.")


def match_type(k):
    k = k.strip()
    if k.startswith("[") and k.endswith("]"):
        return "Exact", k[1:-1]
    if k.startswith('"') and k.endswith('"'):
        return "Phrase", k[1:-1]
    return "Broad", k


def c_meta(a):
    plan = load(a.plan)
    rows = []
    for camp in plan["campaigns"]:
        if camp.get("platform") != "meta":
            continue
        for ag in camp["ad_groups"]:
            for ad in ag["ads"]:
                for i, (pt, hl) in enumerate(zip(ad["primary_texts"], ad["headlines"] * 10)):
                    rows.append({"Campaign Name": camp["name"], "Ad Set Name": ag["name"], "Ad Name": f"{ag['name']} - v{i+1}",
                                 "Body": pt, "Title": hl, "Link Description": (ad.get("descriptions") or [""])[0],
                                 "Link": ad["final_url"], "Call to Action": ad.get("cta", "LEARN_MORE"),
                                 "Image File Name": ad.get("image", "")})
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(f"{len(rows)} Meta ad variants -> {a.out} (map columns in Ads Manager > Import ads; check current template headers)")


STOP = set("a an the for of to in on and or with near me my best top cheap how what is are your you can do".split())
NEG_HINTS = ["free", "jobs", "job", "salary", "career", "careers", "course", "courses", "training", "diy", "how to", "template",
             "pdf", "wikipedia", "definition", "meaning", "used", "second hand", "cheap", "reddit", "youtube", "login"]


def c_keywords(a):
    kws = [l.strip().lower() for l in open(a.file) if l.strip()]
    stem = lambda w: re.sub(r"(ies|es|s|ing)$", "", w)
    groups = collections.defaultdict(list)
    freq = collections.Counter(stem(w) for k in kws for w in k.split() if w not in STOP)
    for k in kws:
        terms = [stem(w) for w in k.split() if w not in STOP]
        if not terms:
            groups["misc"].append(k); continue
        # theme = least common meaningful term that is shared by >=2 keywords (specific but not unique)
        if any(re.search(rf"\b{re.escape(h)}\b", k) for h in NEG_HINTS if h not in ("cheap",)):
            groups["_negative_candidates"].append(k); continue  # research/job/free intent: don't build ads for these
        cands = [t for t in terms if freq[t] >= 2] or terms
        # most specific shared term; very common head terms (in >75% of keywords) only if nothing else
        theme = min(cands, key=lambda t: (freq[t] > len(kws) * 0.75, freq[t], t))
        groups[theme].append(k)
    negs = sorted({h for k in kws for h in NEG_HINTS if re.search(rf"\b{re.escape(h)}\b", k)})
    out = {"ad_groups": {f"{t.title()}": sorted(v) for t, v in sorted(groups.items(), key=lambda kv: -len(kv[1]))},
           "suggested_negatives": negs}
    print(json.dumps(out, indent=1))
    if a.out:
        json.dump(out, open(a.out, "w"), indent=1)


def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def c_utm(a):
    u = urllib.parse.urlsplit(a.url)
    q = dict(urllib.parse.parse_qsl(u.query))
    q.update({"utm_source": slug(a.source), "utm_medium": slug(a.medium), "utm_campaign": slug(a.campaign)})
    if a.content:
        q["utm_content"] = slug(a.content)
    if a.term:
        q["utm_term"] = slug(a.term)
    print(urllib.parse.urlunsplit((u.scheme, u.netloc, u.path, urllib.parse.urlencode(q), u.fragment)))


def c_budget(a):
    clicks = a.budget / a.cpc
    leads = clicks * a.cvr
    sales = leads * a.close
    rev = sales * a.aov
    cpl = a.budget / leads if leads else math.inf
    cpa = a.budget / sales if sales else math.inf
    roas = rev / a.budget if a.budget else 0
    breakeven_cpa = a.aov * a.margin
    breakeven_cpc = breakeven_cpa * a.cvr * a.close
    print(f"Budget {a.budget:,.0f} @ CPC {a.cpc:.2f} -> {clicks:,.0f} clicks")
    print(f"  x CVR {a.cvr:.1%} -> {leads:,.1f} leads (CPL {cpl:,.2f})")
    print(f"  x close {a.close:.0%} -> {sales:,.1f} sales (CPA {cpa:,.2f})")
    print(f"  x AOV {a.aov:,.0f} -> revenue {rev:,.0f}  ROAS {roas:.2f}x")
    print(f"Break-even CPA at {a.margin:.0%} margin: {breakeven_cpa:,.2f}; break-even CPC: {breakeven_cpc:.2f}")
    print(f"Learning-phase sanity: Meta wants ~50 conversions/ad set/week -> needs ~{50 * cpa / 7 if sales else float('nan'):,.0f}/day per ad set at this CPA (optimise for leads if unrealistic).")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    x = s.add_parser("validate"); x.add_argument("plan"); x.set_defaults(fn=c_validate)
    x = s.add_parser("editor"); x.add_argument("plan"); x.add_argument("--outdir", default="ads_editor"); x.set_defaults(fn=c_editor)
    x = s.add_parser("meta"); x.add_argument("plan"); x.add_argument("--out", default="meta_ads.csv"); x.set_defaults(fn=c_meta)
    x = s.add_parser("keywords"); x.add_argument("file"); x.add_argument("--out"); x.set_defaults(fn=c_keywords)
    x = s.add_parser("utm"); x.add_argument("url"); x.add_argument("--source", required=True); x.add_argument("--medium", required=True)
    x.add_argument("--campaign", required=True); x.add_argument("--content"); x.add_argument("--term"); x.set_defaults(fn=c_utm)
    x = s.add_parser("budget"); x.add_argument("--budget", type=float, required=True); x.add_argument("--cpc", type=float, required=True)
    x.add_argument("--cvr", type=float, default=0.04); x.add_argument("--close", type=float, default=0.25); x.add_argument("--aov", type=float, default=500)
    x.add_argument("--margin", type=float, default=0.5); x.set_defaults(fn=c_budget)
    a = p.parse_args(); a.fn(a)


if __name__ == "__main__":
    main()
