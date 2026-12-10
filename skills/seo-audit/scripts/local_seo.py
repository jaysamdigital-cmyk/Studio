#!/usr/bin/env python3
"""local_seo.py - local SEO pack: NAP consistency, LocalBusiness schema, location-page checks, six-pillar scorecard.

  nap     business.yaml citations.csv [--fetch]     compare listings to the canonical NAP (csv: site,url,name,address,phone)
  schema  business.yaml [--out schema/]             LocalBusiness JSON-LD per location (+ list of missing fields)
  pages   business.yaml SITE_DIR_OR_URLS.txt        location pages: city in title/H1/body, schema + NAP match, duplicate content
  report  business.yaml [--nap nap.json] [--pages pages.json] [--out local-seo.md]   scorecard, top-5 fixes, GBP checklist,
          review request, citation priority list

business.yaml holds the canonical name/phone/website, categories, hours and one entry per location, plus a `gbp:` block
per location that a human fills from the Google Business Profile dashboard (we never log in to a client's GBP ourselves).
Rules: no fake or incentivised reviews (Google policy; UK DMCC Act 2024; US FTC rule 2024), no review gating, no keyword
stuffing in the business name, no virtual-office addresses, service-area businesses hide their address.
"""
import argparse
import csv
import json
import re
import sys
import time
from difflib import SequenceMatcher
from pathlib import Path

import yaml

ABBR = {"street": "st", "road": "rd", "avenue": "ave", "lane": "ln", "drive": "dr", "court": "ct", "place": "pl", "square": "sq",
        "suite": "ste", "unit": "unit", "north": "n", "south": "s", "east": "e", "west": "w", "floor": "fl", "building": "bldg"}
DAYS = {"mo": "Monday", "tu": "Tuesday", "we": "Wednesday", "th": "Thursday", "fr": "Friday", "sa": "Saturday", "su": "Sunday"}
UA = "StudioLocalSEO/1.0 (+contact via site owner; polite single-page check)"


def norm_phone(p, cc="44"):
    d = re.sub(r"\D", "", str(p or ""))
    if d.startswith("00"):
        d = d[2:]
    elif d.startswith("0"):
        d = cc + d[1:]
    return d


def norm_addr(a):
    a = re.sub(r"[^\w\s]", " ", str(a or "").lower())
    return " ".join(ABBR.get(w, w) for w in a.split())


def norm_name(n):
    n = re.sub(r"[^\w\s&]", " ", str(n or "").lower()).replace("&", "and")
    return " ".join(w for w in n.split() if w not in {"ltd", "limited", "llc", "inc", "the", "plc", "gmbh"})


def postcode(a):
    m = re.search(r"\b([A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2})\b", str(a or "").upper()) or re.search(r"\b(\d{5})(?:-\d{4})?\b", str(a or ""))
    return m.group(1).replace(" ", "") if m else ""


def load(p):
    d = yaml.safe_load(open(p))
    d.setdefault("country_code", "44")
    for loc in d["locations"]:
        loc.setdefault("name", d["name"]); loc.setdefault("phone", d.get("phone"))
    return d


def c_nap(a):
    b = load(a.business)
    rows = list(csv.DictReader(open(a.citations)))
    out = []
    for r in rows:
        loc = next((l for l in b["locations"] if l["id"] == r.get("location", b["locations"][0]["id"])), b["locations"][0])
        found = dict(r)
        if a.fetch and r.get("url") and not (r.get("address") or r.get("phone")):
            found.update(fetch_signals(r["url"], loc, b["country_code"])); time.sleep(1.0)
        issues = []
        if found.get("status") == "unreachable":
            issues.append("listing page unreachable")
        else:
            if found.get("name") and SequenceMatcher(None, norm_name(found["name"]), norm_name(loc["name"])).ratio() < 0.85:
                issues.append(f"name differs: '{found['name']}'")
            if found.get("phone") and norm_phone(found["phone"], b["country_code"]) != norm_phone(loc["phone"], b["country_code"]):
                issues.append(f"phone differs: '{found['phone']}'")
            if found.get("address"):
                if postcode(found["address"]) and postcode(found["address"]) != postcode(loc["address"]):
                    issues.append(f"postcode differs: '{found['address']}'")
                elif SequenceMatcher(None, norm_addr(found["address"]), norm_addr(loc["address"])).ratio() < 0.8:
                    issues.append(f"address wording differs: '{found['address']}'")
            if not any(found.get(k) for k in ("name", "address", "phone")) and found.get("status") != "found":
                issues.append("no NAP data recorded (fill the row or use --fetch)")
        out.append({"site": r["site"], "location": loc["id"], "url": r.get("url", ""), "ok": not issues, "issues": issues})
    ok = sum(o["ok"] for o in out)
    print(f"NAP consistency: {ok}/{len(out)} listings match")
    for o in out:
        print(f"  {'OK  ' if o['ok'] else 'FIX '} {o['site']:22} {o['location']:10} {'; '.join(o['issues'])}")
    Path(a.out).write_text(json.dumps({"listings": out, "consistent": ok, "total": len(out)}, indent=2))
    print(f"-> {a.out}")


def fetch_signals(url, loc, cc):
    """Public listing page only: does it show our phone / postcode? (No logins, one request, honest UA.)"""
    import requests
    try:
        t = requests.get(url, headers={"User-Agent": UA}, timeout=15).text
    except Exception:
        return {"status": "unreachable"}
    digits = re.sub(r"\D", "", t)
    got = {"status": "found"}
    p = norm_phone(loc["phone"], cc)
    if p[len(cc):] and p[len(cc):] not in digits:
        got["phone"] = "(not shown on page)"
    pc = postcode(loc["address"])
    if pc and pc not in re.sub(r"\s", "", t.upper()):
        got["address"] = "(postcode not shown on page)"
    return got


def hours_spec(h):
    out = []
    for k, v in (h or {}).items():
        if not v or str(v).lower() == "closed":
            continue
        for span in str(v).split(","):
            o, c = [x.strip() for x in span.split("-")]
            out.append({"@type": "OpeningHoursSpecification", "dayOfWeek": DAYS[k[:2].lower()], "opens": o, "closes": c})
    return out


def schema_for(b, loc):
    s = {"@context": "https://schema.org", "@type": loc.get("type", b.get("type", "LocalBusiness")), "name": loc["name"],
         "url": loc.get("url", b.get("website")), "telephone": loc["phone"], "image": loc.get("image", b.get("image")),
         "priceRange": b.get("price_range"),
         "address": {"@type": "PostalAddress", **{k: v for k, v in (loc.get("postal") or {}).items()}},
         "openingHoursSpecification": hours_spec(loc.get("hours", b.get("hours"))),
         "sameAs": loc.get("same_as", b.get("same_as", []))}
    if loc.get("geo"):
        s["geo"] = {"@type": "GeoCoordinates", "latitude": loc["geo"][0], "longitude": loc["geo"][1]}
    if loc.get("area_served"):
        s["areaServed"] = [{"@type": "City", "name": c} for c in loc["area_served"]]
    if loc.get("service_area_only"):
        s["address"] = {"@type": "PostalAddress", "addressLocality": loc["postal"].get("addressLocality"), "addressCountry": loc["postal"].get("addressCountry")}
    return {k: v for k, v in s.items() if v not in (None, [], {})}


def c_schema(a):
    b = load(a.business); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    need = ["name", "url", "telephone", "address", "openingHoursSpecification", "geo", "image"]
    for loc in b["locations"]:
        s = schema_for(b, loc)
        miss = [k for k in need if k not in s] + [f"address.{k}" for k in ("streetAddress", "addressLocality", "postalCode", "addressCountry") if k not in s.get("address", {}) and not loc.get("service_area_only")]
        (out / f"{loc['id']}.jsonld").write_text(json.dumps(s, indent=2, ensure_ascii=False))
        print(f"{loc['id']:12} -> {out / (loc['id'] + '.jsonld')}  missing: {', '.join(miss) or 'none'}")
    print("Paste each into the matching location page as <script type=\"application/ld+json\">; check in Google's Rich Results Test.")


def page_text(src):
    from bs4 import BeautifulSoup
    if re.match(r"https?://", src):
        import requests
        h = requests.get(src, headers={"User-Agent": UA}, timeout=15).text; time.sleep(1.0)
    else:
        h = Path(src).read_text(errors="replace")
    s = BeautifulSoup(h, "html.parser")
    ld = []
    for t in s.find_all("script", type="application/ld+json"):
        try:
            j = json.loads(t.string or "{}"); ld += j if isinstance(j, list) else j.get("@graph", [j])
        except ValueError:
            pass
    title = s.title.get_text(" ", strip=True) if s.title else ""
    h1 = " ".join(x.get_text(" ", strip=True) for x in s.find_all("h1"))
    for t in s(["script", "style", "nav", "header", "footer"]):
        t.decompose()
    body = " ".join(s.get_text(" ").split())
    maps = bool(re.search(r"google\.[a-z.]+/maps|maps\.apple\.com|openstreetmap|/dir/", h))
    return title, h1, body, ld, maps


def shingles(t, k=5):
    w = re.findall(r"\w+", t.lower())
    return {" ".join(w[i:i + k]) for i in range(max(0, len(w) - k + 1))}


def c_pages(a):
    b = load(a.business)
    src = Path(a.site)
    res, bodies = [], {}
    for loc in b["locations"]:
        page = loc.get("page")
        if not page:
            res.append({"location": loc["id"], "issues": ["no location page set (locations[].page)"]}); continue
        path = page if re.match(r"https?://", page) or not src.is_dir() else str(src / page.strip("/") / "index.html") if not page.endswith(".html") else str(src / page.strip("/"))
        try:
            title, h1, body, ld, maps = page_text(path)
        except Exception as e:
            res.append({"location": loc["id"], "issues": [f"page not readable: {e}"]}); continue
        city = loc["city"]; iss = []
        if city.lower() not in title.lower(): iss.append("city missing from <title>")
        if city.lower() not in h1.lower(): iss.append("city missing from H1")
        if body.lower().count(city.lower()) < 2: iss.append("city barely mentioned in the copy")
        lb = [x for x in ld if isinstance(x, dict) and "address" in x]
        if not lb:
            iss.append("no LocalBusiness JSON-LD")
        else:
            x = lb[0]
            if norm_phone(x.get("telephone"), b["country_code"]) != norm_phone(loc["phone"], b["country_code"]): iss.append("schema phone differs from NAP")
            if postcode(json.dumps(x.get("address"))) != postcode(loc["address"]) and not loc.get("service_area_only"): iss.append("schema postcode differs from NAP")
        if norm_phone(loc["phone"], b["country_code"])[len(b["country_code"]):] not in re.sub(r"\D", "", body): iss.append("phone number not visible on the page")
        if not maps: iss.append("no map / directions link")
        words = len(body.split())
        if words < 300: iss.append(f"thin page ({words} words)")
        masked = body
        for l in b["locations"]:   # doorway pages differ only by place names: mask them before comparing
            for nm in [l["city"]] + list(l.get("area_served", [])):
                masked = re.sub(re.escape(nm), "PLACE", masked, flags=re.I)
        bodies[loc["id"]] = shingles(masked)
        res.append({"location": loc["id"], "words": words, "issues": iss})
    ids = list(bodies)
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            A, B = bodies[ids[i]], bodies[ids[j]]
            sim = len(A & B) / max(1, min(len(A), len(B)))   # containment: a copied page sits inside the other
            if sim > 0.6:
                for r in res:
                    if r["location"] in (ids[i], ids[j]):
                        r["issues"].append(f"{sim:.0%} the same text as {ids[j] if r['location'] == ids[i] else ids[i]} (doorway-page risk: write local detail)")
    for r in res:
        print(f"{'OK  ' if not r['issues'] else 'FIX '} {r['location']:12} {'; '.join(r['issues'])}")
    Path(a.out).write_text(json.dumps(res, indent=2)); print(f"-> {a.out}")


GBP_FIELDS = [("primary_category", "Primary category exact (the most specific that fits)"), ("secondary_categories", "Secondary categories"),
              ("description", "Description (750 chars, no links/URLs or promos)"), ("hours", "Regular + holiday hours"),
              ("services", "Services listed one by one, with descriptions"), ("products", "Products (if retail)"),
              ("attributes", "Attributes (accessibility, payments, amenities)"), ("photos", "Photos (25+: exterior, interior, team, work)"),
              ("posts_30d", "Posts in the last 30 days (4+, about weekly)"), ("qa", "Q&A seeded with real FAQs"), ("booking_link", "Booking / appointment link"),
              ("verified", "Profile verified")]


def grade(score):
    return "Strong" if score >= 0.8 else "Average" if score >= 0.5 else "Weak" if score > 0 else "Missing"


def c_report(a):
    b = load(a.business)
    nap = json.load(open(a.nap)) if a.nap else None
    pages = json.load(open(a.pages)) if a.pages else None
    L = [f"# Local SEO audit: {b['name']}", "", f"Locations: {', '.join(l['city'] for l in b['locations'])}. Figures marked (est.) are estimates.", ""]
    fixes = []
    for loc in b["locations"]:
        g = loc.get("gbp") or {}
        def done(k):
            v = g.get(k)
            return (v or 0) >= 25 if k == "photos" else (v or 0) >= 4 if k == "posts_30d" else v not in (None, "", 0, False, [])
        filled = sum(1 for k, _ in GBP_FIELDS if done(k))
        p_gbp = filled / len(GBP_FIELDS) if g else 0
        n_tot = [x for x in (nap or {}).get("listings", []) if x["location"] == loc["id"]]
        p_nap = (sum(x["ok"] for x in n_tot) / len(n_tot)) if n_tot else 0
        rv = g.get("reviews") or {}
        p_rev = 0 if not rv else min(1, (min(rv.get("count", 0), 100) / 100) * 0.4 + (rv.get("per_month", 0) >= 4) * 0.3 + (rv.get("response_rate", 0) >= 0.8) * 0.3 + 0.0001)
        pg = next((x for x in (pages or []) if x["location"] == loc["id"]), None)
        p_page = 0 if pg is None else max(0.0, 1 - 0.15 * len(pg["issues"]))
        p_content = min(1, len(loc.get("local_content", [])) / 4)
        p_links = min(1, len(loc.get("local_links", [])) / 5)
        pillars = [("Google Business Profile", p_gbp), ("NAP citations", p_nap), ("Reviews", p_rev), ("Local on-page", p_page),
                   ("Local content", p_content), ("Local links", p_links)]
        L += [f"## {loc['city']} ({loc['id']})", "", "| Pillar | Rating |", "|---|---|"] + [f"| {n} | {grade(v)} |" for n, v in pillars] + [""]
        cand = {
            "Google Business Profile": (3, 1, f"Complete the {len(GBP_FIELDS) - filled} missing GBP items (checklist above); post weekly", "GBP"),
            "NAP citations": (3, 2, "Correct the mismatched listings in nap.json, then add the missing priority citations", "off-site"),
            "Reviews": (3, 2, "Start the 30-day review plan below; reply to every review within 48 h", "GBP"),
            "Local on-page": (2, 1, "Fix the location-page issues: " + "; ".join((pg or {}).get("issues", ["build a location page"])[:3]), "website"),
            "Local content": (2, 2, "Publish locally specific pages/articles (projects in the area, local FAQs, guides)", "website"),
            "Local links": (2, 3, "Earn local links: chamber/BID membership, sponsorships, local press, supplier pages", "off-site"),
        }
        for n, v in pillars:
            imp, eff, what, where = cand[n]
            if v < 0.8:
                fixes.append(((1 - v) * imp / eff, f"**{loc['city']}: {n}** ({where}): {what}"))
        L += ["**GBP checklist**", ""] + [f"- [{'x' if done(k) else ' '}] {lbl}" + (f" (now: {g.get(k)})" if k in ("photos", "posts_30d") and g.get(k) is not None else "") for k, lbl in GBP_FIELDS] + [""]
    L += ["## Top 5 fixes (impact ÷ effort)", ""] + [f"{i}. {t}" for i, (_, t) in enumerate(sorted(fixes, reverse=True)[:5], 1)] + [""]
    L += ["## 30-day review plan", "",
          "- Ask every happy customer at the moment of delivery: in person, then a follow-up message with the direct review link (GBP → Ask for reviews).",
          "- Same request to everyone (no gating: don't only ask people you expect to be positive). No discounts, gifts or prize draws for reviews.",
          "- Reply to every review within 48 h; for negative ones, thank, take it offline, fix, and never argue in public.",
          "", "Request message (edit to the client's voice):", "",
          f"> Thanks for choosing {b['name']}. If you have a minute, an honest review on Google helps other people in {b['locations'][0]['city']} find us: <review link>. Thank you!", ""]
    L += ["## Citation priority list", ""] + [f"{i}. {c}" for i, c in enumerate(CITATIONS.get(b.get("market", "uk"), CITATIONS["uk"]), 1)] + [""]
    L += ["## Local content plan (next 90 days)", "", "1. A page per service × area you genuinely serve, each with local projects, photos and FAQs",
          "2. Case study of a recent local job (before/after photos, customer quote with consent)", "3. Seasonal/local guide relevant to the trade",
          "4. FAQ page from real customer questions (also seed GBP Q&A)", "5. Community page: sponsorships, events, partners (supports local links)", ""]
    Path(a.out).write_text("\n".join(L)); print(f"-> {a.out}")


CITATIONS = {
    "uk": ["Google Business Profile", "Apple Business Connect", "Bing Places", "Facebook page", "Yell", "Yelp UK", "Thomson Local",
           "FreeIndex", "Scoot", "Cylex UK", "Hotfrog UK", "Trustpilot (if used)", "Nextdoor business page",
           "Trade/industry body directory (e.g. Checkatrade, TrustATrader, Which? Trusted Traders, Law Society, GDC)", "Local chamber of commerce / BID directory"],
    "us": ["Google Business Profile", "Apple Business Connect", "Bing Places", "Yelp", "Facebook page", "Better Business Bureau", "Foursquare",
           "Nextdoor", "Angi / HomeAdvisor (trades)", "Yellow Pages (yp.com)", "Manta", "MapQuest", "Chamber of commerce", "Industry directory", "Local news business listings"],
    "de": ["Google Unternehmensprofil", "Apple Business Connect", "Bing Places", "Facebook", "Das Örtliche", "Gelbe Seiten", "11880", "Yelp DE",
           "GoLocal", "meinestadt.de", "Cylex DE", "Hotfrog DE", "Branchenverzeichnis der IHK", "Kammer/Verband", "Lokale Vereine/Sponsoring"],
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = ap.add_subparsers(dest="cmd", required=True)
    x = s.add_parser("nap"); x.add_argument("business"); x.add_argument("citations"); x.add_argument("--fetch", action="store_true"); x.add_argument("--out", default="nap.json"); x.set_defaults(fn=c_nap)
    x = s.add_parser("schema"); x.add_argument("business"); x.add_argument("--out", default="schema"); x.set_defaults(fn=c_schema)
    x = s.add_parser("pages"); x.add_argument("business"); x.add_argument("site", help="built site folder (dist) or ignored when pages are URLs"); x.add_argument("--out", default="pages.json"); x.set_defaults(fn=c_pages)
    x = s.add_parser("report"); x.add_argument("business"); x.add_argument("--nap"); x.add_argument("--pages"); x.add_argument("--out", default="local-seo.md"); x.set_defaults(fn=c_report)
    a = ap.parse_args(); a.fn(a)


if __name__ == "__main__":
    main()
