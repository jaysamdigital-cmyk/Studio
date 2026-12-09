#!/usr/bin/env python3
"""social.py - plan, check and schedule organic social content.

  calendar   Build a posting calendar from content pillars + cadence -> CSV (+ .ics for shared calendars)
  lint       Check captions in a calendar/CSV against platform limits and house rules
  postiz     Push calendar rows to a Postiz instance (self-hosted or cloud) as drafts or scheduled posts
  channels   List channels connected in Postiz (to get integration ids)

Postiz API (verified from gitroomhq/postiz-app source, apps/backend/src/public-api): base <backend>/public/v1,
header `Authorization: <API key>` (Settings > Developers > Public API), POST /posts, GET /integrations, POST /upload.
"""
import argparse
import csv
import datetime as dt
import itertools
import json
import os
import re
import sys
import uuid
from zoneinfo import ZoneInfo

import requests
import yaml

LIMITS = {  # caption hard limits / visible-before-"more" / max hashtags
    "instagram": (2200, 125, 30), "facebook": (63206, 125, 10), "linkedin": (3000, 210, 5), "x": (280, 280, 3),
    "tiktok": (4000, 100, 8), "threads": (500, 500, 5), "youtube": (5000, 100, 15), "pinterest": (500, 100, 8),
    "bluesky": (300, 300, 3), "gbp": (1500, 250, 0),
}
DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def c_calendar(a):
    cfg = yaml.safe_load(open(a.config))
    start = cfg["start"] if isinstance(cfg["start"], dt.date) else dt.date.fromisoformat(str(cfg["start"])); weeks = cfg.get("weeks", 4)
    pillars = itertools.cycle(cfg["pillars"])
    formats = itertools.cycle(cfg.get("formats", ["post"]))
    rows = []
    for w in range(weeks):
        for slot in cfg["slots"]:   # {day: tue, time: "12:30", platforms: [instagram, linkedin]}
            day = start + dt.timedelta(days=w * 7 + (DAYS.index(slot["day"]) - start.weekday()) % 7)
            p = next(pillars)
            rows.append({"date": day.isoformat(), "time": slot["time"], "platforms": ",".join(slot["platforms"]),
                         "pillar": p["name"], "format": slot.get("format") or next(formats), "topic": "", "hook": "",
                         "caption": "", "hashtags": " ".join(p.get("hashtags", [])), "asset": "", "link": "", "status": "idea"})
    rows.sort(key=lambda r: (r["date"], r["time"]))
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(f"{len(rows)} slots -> {a.out}")
    if a.ics:
        tz = cfg.get("tz", "Europe/London")
        lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//agency//social//EN"]
        for r in rows:
            d = r["date"].replace("-", ""); t = r["time"].replace(":", "") + "00"
            lines += ["BEGIN:VEVENT", f"UID:{uuid.uuid4()}", f"DTSTAMP:{dt.datetime.now(dt.timezone.utc):%Y%m%dT%H%M%SZ}",
                      f"DTSTART;TZID={tz}:{d}T{t}", "DURATION:PT15M",
                      f"SUMMARY:[{r['platforms']}] {r['pillar']} ({r['format']})", "END:VEVENT"]
        lines.append("END:VCALENDAR")
        open(a.ics, "w").write("\r\n".join(lines) + "\r\n")
        print(f"calendar -> {a.ics}")


def lint_row(r, rules):
    probs = []
    text = (r.get("caption") or "").strip()
    tags = re.findall(r"#\w+", text + " " + (r.get("hashtags") or ""))
    if not text:
        return [("ERROR", "empty caption")]
    for plat in (r.get("platforms") or "").split(","):
        plat = plat.strip().lower()
        if plat not in LIMITS:
            continue
        hard, visible, maxtags = LIMITS[plat]
        full = text + (" " + r.get("hashtags", "") if r.get("hashtags") else "")
        if len(full) > hard:
            probs.append(("ERROR", f"{plat}: {len(full)}/{hard} chars"))
        first = re.split(r"\n", text)[0]
        if len(first) > visible:
            probs.append(("WARN", f"{plat}: hook line is {len(first)} chars; only ~{visible} show before 'more'"))
        if len(tags) > maxtags:
            probs.append(("WARN", f"{plat}: {len(tags)} hashtags (use <= {maxtags})"))
        if plat in ("instagram", "tiktok") and re.search(r"https?://", text):
            probs.append(("WARN", f"{plat}: links in captions aren't clickable; say 'link in bio'"))
    for bad in rules.get("banned_words", []):
        if re.search(rf"\b{re.escape(bad)}\b", text, re.I):
            probs.append(("WARN", f"contains banned word '{bad}'"))
    if rules.get("require_cta") and not re.search(r"(comment|save|share|follow|link|book|shop|dm|sign up|learn|visit|try)", text, re.I):
        probs.append(("WARN", "no call to action"))
    if text.count("!") > 2:
        probs.append(("WARN", "more than 2 exclamation marks"))
    if not r.get("asset") and r.get("format") not in ("text", "thread"):
        probs.append(("WARN", "no asset attached"))
    return probs


def c_lint(a):
    rules = yaml.safe_load(open(a.rules)) if a.rules else {}
    errs = 0
    for i, r in enumerate(csv.DictReader(open(a.csv)), 2):
        if r.get("status") in ("idea",) and not a.all:
            continue
        for lvl, msg in lint_row(r, rules):
            errs += lvl == "ERROR"
            print(f"{lvl:5} row {i} {r['date']} {r['platforms']}: {msg}")
    print(f"{errs} errors"); sys.exit(1 if errs else 0)


class Postiz:
    def __init__(self):
        self.base = os.environ.get("POSTIZ_URL", "https://api.postiz.com").rstrip("/") + "/public/v1"
        key = os.environ.get("POSTIZ_API_KEY")
        if not key:
            sys.exit("Set POSTIZ_API_KEY (Postiz > Settings > Developers > Public API) and POSTIZ_URL for self-hosted backends")
        self.s = requests.Session(); self.s.headers["Authorization"] = key

    def get(self, path):
        r = self.s.get(self.base + path, timeout=30); r.raise_for_status(); return r.json()

    def upload(self, path):
        with open(path, "rb") as f:
            r = self.s.post(self.base + "/upload", files={"file": (os.path.basename(path), f)}, timeout=300)
        r.raise_for_status(); j = r.json(); return {"id": j["id"], "path": j["path"]}

    def create(self, body):
        r = self.s.post(self.base + "/posts", json=body, timeout=60)
        if r.status_code >= 400:
            raise SystemExit(f"Postiz {r.status_code}: {r.text[:500]}")
        return r.json()


def c_channels(a):
    for ch in Postiz().get("/integrations"):
        print(f"{ch.get('id')}  {ch.get('identifier') or ch.get('providerIdentifier')}  {ch.get('name')}  disabled={ch.get('disabled')}")


def c_postiz(a):
    chmap = json.load(open(a.channels))   # {"instagram": "<integration id>", "linkedin": "<id>"}
    rules = yaml.safe_load(open(a.rules)) if a.rules else {}
    rows = [r for r in csv.DictReader(open(a.csv)) if r.get("status") == "approved"]
    if not rows:
        sys.exit("No rows with status=approved. Only client-approved posts are pushed.")
    api = None if a.dry_run else Postiz()
    for r in rows:
        if any(l == "ERROR" for l, _ in lint_row(r, rules)):
            print(f"SKIP {r['date']} (lint errors)"); continue
        images = []
        for asset in filter(None, (r.get("asset") or "").split(";")):
            images.append({"id": "dry", "path": asset} if a.dry_run else api.upload(asset))
        caption = r["caption"] + (("\n\n" + r["hashtags"]) if r.get("hashtags") else "")
        when = dt.datetime.fromisoformat(f"{r['date']}T{r['time']}:00").replace(tzinfo=ZoneInfo(a.tz))
        body = {"type": "draft" if a.drafts else "schedule", "date": when.astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z"),
                "shortLink": False, "tags": [],
                "posts": [{"integration": {"id": chmap[p.strip()]}, "value": [{"content": caption, "image": images}],
                           "settings": {"__type": p.strip()}} for p in r["platforms"].split(",") if p.strip() in chmap]}
        if a.dry_run:
            print(json.dumps(body)[:400])
        else:
            print(f"{'drafted' if a.drafts else 'scheduled'} {r['date']} {r['time']} -> {api.create(body)}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    x = s.add_parser("calendar"); x.add_argument("config"); x.add_argument("--out", default="calendar.csv"); x.add_argument("--ics"); x.set_defaults(fn=c_calendar)
    x = s.add_parser("lint"); x.add_argument("csv"); x.add_argument("--rules"); x.add_argument("--all", action="store_true"); x.set_defaults(fn=c_lint)
    x = s.add_parser("channels"); x.set_defaults(fn=c_channels)
    x = s.add_parser("postiz"); x.add_argument("csv"); x.add_argument("--channels", required=True, help="JSON platform->integration id")
    x.add_argument("--rules"); x.add_argument("--drafts", action="store_true", help="create drafts for review in Postiz (recommended)")
    x.add_argument("--tz", default="Europe/London", help="time zone the calendar times are written in")
    x.add_argument("--dry-run", action="store_true"); x.set_defaults(fn=c_postiz)
    a = p.parse_args(); a.fn(a)


if __name__ == "__main__":
    main()
