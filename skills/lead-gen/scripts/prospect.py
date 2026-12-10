#!/usr/bin/env python3
"""prospect.py - audit prospects' public websites and score them as agency leads.

  audit   urls.txt|csv -> leads.csv + per-lead findings (what to pitch)
  pitch   leads.csv -> personalised first-touch drafts (markdown), one per lead, for a human to review and send

Only the public homepage is fetched (emails come from its mailto: links), one request per second per site, honest User-Agent.
Never scrape personal data you have no lawful basis for; see references/compliance.md.
"""
import argparse
import csv
import datetime as dt
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from jinja2 import Template

UA = "Mozilla/5.0 (compatible; agency-site-audit/1.0)"
TRACKERS = {"ga4": r"gtag\(|googletagmanager\.com/gtag|G-[A-Z0-9]{6,}", "gtm": r"GTM-[A-Z0-9]{4,}",
            "meta_pixel": r"fbq\(|connect\.facebook\.net", "tiktok_pixel": r"analytics\.tiktok\.com", "linkedin_insight": r"snap\.licdn\.com"}
CMS = {"wordpress": r"wp-content|wp-includes", "wix": r"wixstatic|_wix", "squarespace": r"squarespace", "shopify": r"cdn\.shopify",
       "webflow": r"webflow", "godaddy": r"img1\.wsimg|godaddy"}
SOCIAL = r"(facebook|instagram|linkedin|tiktok|youtube|x|twitter)\.com/[\w.\-]+"


def fetch(s, url):
    t = time.time()
    try:
        r = s.get(url, timeout=20, allow_redirects=True)
        return r, time.time() - t
    except requests.RequestException as e:
        return e, time.time() - t


def audit_one(s, url):
    if not url.startswith("http"):
        url = "https://" + url
    f = {"url": url, "domain": urlparse(url).netloc}
    r, secs = fetch(s, url)
    if isinstance(r, Exception):
        f.update(status="unreachable", score=0, tier="dead", findings="site did not load: " + type(r).__name__)
        return f
    html = r.text; soup = BeautifulSoup(html, "lxml"); text = soup.get_text(" ", strip=True)
    finds, opp = [], 0
    def flag(cond, pts, msg):
        nonlocal opp
        if cond:
            opp += pts; finds.append(msg)
    f["status"] = r.status_code; f["final_url"] = r.url; f["load_s"] = round(secs, 2); f["kb"] = len(r.content) // 1024
    flag(not r.url.startswith("https"), 15, "no HTTPS (browsers show 'Not secure')")
    flag(not soup.find("meta", attrs={"name": "viewport"}), 15, "not mobile-friendly (no viewport tag)")
    title = (soup.title.string or "").strip() if soup.title else ""
    flag(len(title) < 15 or title.lower() in ("home", "index", "welcome"), 8, f"weak page title: '{title[:40]}'")
    flag(not soup.find("meta", attrs={"name": "description"}), 6, "no meta description")
    flag(not soup.find("h1"), 5, "no H1 heading")
    flag(secs > 3, 10, f"slow first response ({secs:.1f}s)")
    flag(len(r.content) > 3_000_000, 6, f"heavy page ({len(r.content)//1024} KB HTML)")
    trackers = [k for k, rx in TRACKERS.items() if re.search(rx, html)]
    f["trackers"] = ",".join(trackers)
    flag(not trackers, 12, "no analytics or ad pixels: can't measure marketing")
    flag(bool(trackers) and "meta_pixel" not in trackers, 4, "no Meta pixel (can't retarget)")
    f["cms"] = next((k for k, rx in CMS.items() if re.search(rx, html, re.I)), "")
    flag(not soup.find("script", type="application/ld+json"), 5, "no structured data (rich results, local SEO)")
    years = [int(y) for y in re.findall(r"(?:©|&copy;|copyright)\s*(?:\d{4}\s*[-–]\s*)?(20\d\d)", html, re.I)]
    flag(bool(years) and max(years) < dt.date.today().year - 1, 6, f"footer copyright {max(years) if years else ''} (site looks unmaintained)")
    forms = soup.find_all("form"); tel = soup.select('a[href^="tel:"]'); mail = soup.select('a[href^="mailto:"]')
    flag(not forms and not tel, 10, "no contact form or click-to-call on homepage")
    flag(not re.search(r"(book|call|quote|contact|get started|enquir|schedule)", text, re.I), 6, "no clear call to action")
    socials = sorted(set(m.group(0).lower() for m in re.finditer(SOCIAL, html)))
    f["socials"] = " ".join(socials[:6])
    flag(not socials, 5, "no social profiles linked")
    imgs = soup.find_all("img"); noalt = [i for i in imgs if not i.get("alt")]
    flag(len(imgs) > 3 and len(noalt) / len(imgs) > 0.5, 3, f"{len(noalt)}/{len(imgs)} images missing alt text")
    f["contact_email"] = mail[0]["href"][7:].split("?")[0] if mail else ""   # business address published on their own site
    f["phone"] = tel[0]["href"][4:] if tel else ""
    f["score"] = min(100, opp); f["findings"] = " | ".join(finds)
    f["tier"] = "hot" if opp >= 45 else "warm" if opp >= 25 else "cold"
    return f


def c_audit(a):
    src = Path(a.input)
    if src.suffix == ".csv":
        rows = list(csv.DictReader(open(src))); urls = [r.get("url") or r.get("website") for r in rows]
    else:
        urls = [l.strip() for l in open(src) if l.strip() and not l.startswith("#")]
    s = requests.Session(); s.headers["User-Agent"] = UA
    out = []
    for u in urls:
        res = audit_one(s, u); out.append(res)
        print(f"{res.get('score',0):3} {res.get('tier','-'):4} {u}  {res.get('findings','')[:90]}")
        time.sleep(a.delay)
    out.sort(key=lambda r: -r.get("score", 0))
    keys = ["domain", "tier", "score", "status", "cms", "trackers", "load_s", "kb", "contact_email", "phone", "socials", "findings", "url", "final_url"]
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore"); w.writeheader(); w.writerows(out)
    print(f"-> {a.out}")


def c_pitch(a):
    tpl = Template(open(a.template).read())
    cfg = json.load(open(a.sender))
    Path(a.out).mkdir(parents=True, exist_ok=True)
    n = 0
    for r in csv.DictReader(open(a.leads)):
        if r["tier"] not in a.tiers.split(","):
            continue
        finds = [x for x in r["findings"].split(" | ") if x][:3]
        md = tpl.render(lead=r, findings=finds, sender=cfg)
        (Path(a.out) / f"{r['domain']}.md").write_text(md); n += 1
    print(f"{n} drafts -> {a.out} (review, personalise the first line, then send from your own mailbox)")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    x = s.add_parser("audit"); x.add_argument("input"); x.add_argument("--out", default="leads.csv"); x.add_argument("--delay", type=float, default=1.0); x.set_defaults(fn=c_audit)
    x = s.add_parser("pitch"); x.add_argument("leads"); x.add_argument("--template", default=str(Path(__file__).parent.parent / "templates/first-touch.md.j2"))
    x.add_argument("--sender", required=True); x.add_argument("--tiers", default="hot,warm"); x.add_argument("--out", default="outreach"); x.set_defaults(fn=c_pitch)
    a = p.parse_args(); a.fn(a)


if __name__ == "__main__":
    main()
