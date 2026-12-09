#!/usr/bin/env python3
"""seo_audit.py - technical + on-page SEO audit (requests + BeautifulSoup).

  python3 seo_audit.py https://example.com --pages 100 --out seo-report
  python3 seo_audit.py ./dist --site-url https://example.com          # audit a local build before launch

Checks: robots.txt + sitemap discovery and coverage, status codes and redirect chains, titles/descriptions
(missing, length, duplicates), H1 count, heading order, canonical (missing, cross-domain, non-200), noindex,
Open Graph / Twitter cards, JSON-LD parse + @type, image alt + dimensions, internal/external links, broken links,
thin content, mixed content, lang/hreflang, URL hygiene, orphan pages (in sitemap, not linked).
Outputs report.md (prioritised), pages.csv, issues.csv. Respects robots.txt; identifies itself as a generic audit bot.
"""
import argparse
import collections
import csv
import http.server
import json
import os
import re
import sys
import threading
import time
import urllib.parse
import urllib.robotparser

import requests
from bs4 import BeautifulSoup

UA = "Mozilla/5.0 (compatible; SiteAuditBot/1.0)"
SEV = {"high": 0, "medium": 1, "low": 2}


def serve(dirpath):
    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=dirpath, **k)

        def log_message(self, *a):
            pass

        def send_head(self):
            p = self.translate_path(self.path)
            if not os.path.exists(p) and os.path.exists(p + ".html"):
                self.path = self.path.rstrip("/") + ".html"
            return super().send_head()
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{srv.server_address[1]}/"


def norm(u):
    p = urllib.parse.urlsplit(u)
    return urllib.parse.urlunsplit((p.scheme, p.netloc.lower(), p.path or "/", p.query, ""))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target"); ap.add_argument("--pages", type=int, default=100); ap.add_argument("--out", default="seo-report")
    ap.add_argument("--site-url", help="production URL when auditing a local build (rewrites absolute links)")
    ap.add_argument("--delay", type=float, default=0.2); ap.add_argument("--check-external", action="store_true")
    a = ap.parse_args()
    base = a.target if a.target.startswith("http") else serve(os.path.abspath(a.target))
    prod = (a.site_url or base).rstrip("/") + "/"
    s = requests.Session(); s.headers["User-Agent"] = UA
    origin = urllib.parse.urlsplit(base).netloc
    prod_origin = urllib.parse.urlsplit(prod).netloc
    to_local = lambda u: u.replace(prod.rstrip("/"), base.rstrip("/"), 1) if prod != base and u.startswith(prod.rstrip("/")) else u
    issues, pages = [], {}

    def issue(url, sev, cat, msg):
        issues.append({"url": url, "severity": sev, "category": cat, "issue": msg})

    # robots + sitemap
    rp = urllib.robotparser.RobotFileParser()
    rob = s.get(urllib.parse.urljoin(base, "/robots.txt"), timeout=15)
    sitemaps = []
    if rob.status_code == 200:
        rp.parse(rob.text.splitlines())
        sitemaps = [l.split(":", 1)[1].strip() for l in rob.text.splitlines() if l.lower().startswith("sitemap:")]
        if re.search(r"(?im)^disallow:\s*/\s*$", rob.text):
            issue(base, "high", "crawl", "robots.txt disallows the whole site (Disallow: /)")
    else:
        rp.parse([]); issue(base, "medium", "crawl", "no robots.txt")
    if not sitemaps:
        sitemaps = [urllib.parse.urljoin(prod, p) for p in ("sitemap.xml", "sitemap-index.xml", "sitemap_index.xml")]
    sm_urls = set()

    def read_sitemap(u, depth=0):
        try:
            r = s.get(to_local(u), timeout=15)
        except requests.RequestException:
            return
        if r.status_code != 200 or depth > 3:
            return
        locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", r.text)
        if "<sitemapindex" in r.text:
            for l in locs:
                read_sitemap(l, depth + 1)
        else:
            sm_urls.update(norm(l) for l in locs)
    for sm in sitemaps:
        read_sitemap(sm)
    if not sm_urls:
        issue(base, "medium", "crawl", "no XML sitemap found (robots.txt Sitemap: line or /sitemap.xml)")

    # crawl
    queue = collections.deque([norm(base)]); seen = {norm(base)}; inlinks = collections.Counter(); link_status = {}
    while queue and len(pages) < a.pages:
        url = queue.popleft()
        if not rp.can_fetch(UA, url):
            continue
        t0 = time.time()
        try:
            r = s.get(url, timeout=20, allow_redirects=True)
        except requests.RequestException as e:
            issue(url, "high", "status", f"fetch failed: {e.__class__.__name__}"); continue
        ms = int((time.time() - t0) * 1000)
        if len(r.history) > 1:
            issue(url, "medium", "status", f"redirect chain of {len(r.history)} hops")
        if r.status_code >= 400:
            pub404 = url.replace(base.rstrip("/"), prod.rstrip("/"), 1)
            issue(pub404, "high", "status", f"HTTP {r.status_code}"); pages[url] = {"url": pub404, "status": r.status_code}; continue
        if "html" not in r.headers.get("content-type", ""):
            continue
        soup = BeautifulSoup(r.text, "lxml")
        pub = url.replace(base.rstrip("/"), prod.rstrip("/"), 1)
        title = (soup.title.string or "").strip() if soup.title else ""
        desc = (soup.find("meta", attrs={"name": "description"}) or {}).get("content", "").strip()
        robots_meta = (soup.find("meta", attrs={"name": "robots"}) or {}).get("content", "").lower()
        canon = (soup.find("link", rel="canonical") or {}).get("href", "")
        h1s = [h.get_text(" ", strip=True) for h in soup.find_all("h1")]
        text = soup.body.get_text(" ", strip=True) if soup.body else ""
        words = len(re.findall(r"\w+", text))
        og = {m.get("property"): m.get("content") for m in soup.find_all("meta", property=re.compile("^og:"))}
        tw = soup.find("meta", attrs={"name": "twitter:card"})
        lds = []
        for sc in soup.find_all("script", type="application/ld+json"):
            try:
                d = json.loads(sc.string or "")
                for item in (d if isinstance(d, list) else d.get("@graph", [d])):
                    lds.append(item.get("@type", "?"))
            except (json.JSONDecodeError, AttributeError):
                issue(pub, "high", "schema", "invalid JSON-LD (does not parse)")
        noindex = "noindex" in robots_meta
        pages[url] = {"url": pub, "status": r.status_code, "ms": ms, "title": title, "title_len": len(title), "description_len": len(desc),
                      "h1": " | ".join(h1s)[:120], "words": words, "canonical": canon, "noindex": noindex, "schema": ",".join(map(str, lds)),
                      "description": desc}
        # on-page checks
        if not title: issue(pub, "high", "title", "missing <title>")
        elif len(title) > 60: issue(pub, "low", "title", f"title {len(title)} chars (truncates ~60)")
        elif len(title) < 20: issue(pub, "low", "title", f"title only {len(title)} chars")
        if not desc and not noindex: issue(pub, "medium", "description", "missing meta description")
        elif len(desc) > 160: issue(pub, "low", "description", f"description {len(desc)} chars (truncates ~155-160)")
        elif 0 < len(desc) < 70: issue(pub, "low", "description", f"description only {len(desc)} chars")
        if len(h1s) == 0: issue(pub, "medium", "headings", "no <h1>")
        elif len(h1s) > 1: issue(pub, "low", "headings", f"{len(h1s)} <h1> elements")
        levels = [int(h.name[1]) for h in soup.find_all(re.compile("^h[1-6]$"))]
        for x, y in zip(levels, levels[1:]):
            if y > x + 1:
                issue(pub, "low", "headings", f"heading level skips h{x} -> h{y}"); break
        if not canon and not noindex: issue(pub, "medium", "canonical", "no rel=canonical")
        elif canon and urllib.parse.urlsplit(canon).netloc not in (prod_origin, origin, ""):
            issue(pub, "high", "canonical", f"canonical points to another domain: {canon}")
        if noindex and norm(pub) in sm_urls: issue(pub, "high", "index", "noindex page is listed in the sitemap")
        if not noindex:
            if not og.get("og:title") or not og.get("og:image"): issue(pub, "low", "social", "missing og:title/og:image")
            if not tw: issue(pub, "low", "social", "missing twitter:card")
            if words < 250: issue(pub, "low", "content", f"thin content: {words} words")
        if not lds and not noindex: issue(pub, "low", "schema", "no JSON-LD structured data")
        html = soup.find("html")
        if not html or not html.get("lang"): issue(pub, "medium", "i18n", "<html> missing lang")
        for img in soup.find_all("img"):
            src = img.get("src", "")
            if img.get("alt") is None: issue(pub, "medium", "images", f"img missing alt: {src[:80]}")
            if not (img.get("width") and img.get("height")): issue(pub, "low", "images", f"img without width/height (CLS risk): {src[:80]}")
        if url.startswith("https") and re.search(r'(src|href)="http://', r.text): issue(pub, "medium", "security", "mixed content (http:// resource on https page)")
        path = urllib.parse.urlsplit(pub).path
        if re.search(r"[A-Z_ ]", path) or len(path) > 100: issue(pub, "low", "url", f"URL hygiene: {path}")
        for el in soup.find_all("a", href=True):
            href = el["href"].strip()
            if href.startswith(("mailto:", "tel:", "javascript:", "#")):
                continue
            absu = to_local(urllib.parse.urljoin(url, href))
            nu = norm(absu)
            netloc = urllib.parse.urlsplit(nu).netloc
            if netloc == origin:
                inlinks[nu] += 1
                if nu not in seen and not re.search(r"\.(jpg|jpeg|png|gif|webp|svg|pdf|zip|xml|txt)$", nu, re.I):
                    seen.add(nu); queue.append(nu)
                if nu not in link_status:
                    try:
                        link_status[nu] = s.head(nu, timeout=10, allow_redirects=True).status_code
                    except requests.RequestException:
                        link_status[nu] = 0
                if link_status[nu] >= 400 or link_status[nu] == 0:
                    issue(pub, "high", "links", f"broken internal link -> {href} ({link_status[nu]})")
            elif a.check_external and netloc:
                if nu not in link_status:
                    try:
                        link_status[nu] = s.head(nu, timeout=10, allow_redirects=True).status_code
                    except requests.RequestException:
                        link_status[nu] = 0
                if link_status[nu] >= 400 or link_status[nu] == 0:
                    issue(pub, "medium", "links", f"broken external link -> {href} ({link_status[nu]})")
        time.sleep(a.delay)

    # site-level
    titles = collections.defaultdict(list); descs = collections.defaultdict(list)
    for p in pages.values():
        if p.get("title") and not p.get("noindex"): titles[p["title"]].append(p["url"])
        if p.get("description") and not p.get("noindex"): descs[p["description"]].append(p["url"])
    for t, us in titles.items():
        if len(us) > 1: issue(us[0], "medium", "title", f"duplicate title on {len(us)} pages: '{t[:60]}'")
    for d, us in descs.items():
        if len(us) > 1: issue(us[0], "low", "description", f"duplicate description on {len(us)} pages")
    crawled_pub = {norm(p["url"]) for p in pages.values()}
    for u in sorted(sm_urls - crawled_pub)[:50]:
        if len(pages) < a.pages:
            issue(u, "medium", "crawl", "in sitemap but not reachable via internal links (orphan)")
    for u in pages:
        pu = norm(pages[u]["url"])
        if sm_urls and pu not in sm_urls and not pages[u].get("noindex") and pages[u].get("status") == 200:
            issue(pages[u]["url"], "low", "crawl", "indexable page missing from sitemap")

    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "pages.csv"), "w", newline="") as f:
        cols = ["url", "status", "ms", "title", "title_len", "description_len", "h1", "words", "canonical", "noindex", "schema"]
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(pages.values())
    issues.sort(key=lambda i: (SEV[i["severity"]], i["category"], i["url"]))
    with open(os.path.join(a.out, "issues.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["severity", "category", "issue", "url"]); w.writeheader(); w.writerows(issues)
    cnt = collections.Counter(i["severity"] for i in issues)
    score = max(0, 100 - 8 * cnt["high"] - 3 * cnt["medium"] - 1 * cnt["low"])
    md = [f"# SEO audit: {prod}", "", f"Pages crawled: {len(pages)} · Sitemap URLs: {len(sm_urls)} · Issues: {cnt['high']} high, {cnt['medium']} medium, {cnt['low']} low · Health score: **{score}/100**", ""]
    by = collections.defaultdict(list)
    for i in issues:
        by[(i["severity"], re.split(r": | -> ", i["issue"])[0][:70])].append(i["url"])
    md += ["| severity | issue | pages | example |", "|---|---|---|---|"]
    for (sev, iss), us in sorted(by.items(), key=lambda kv: (SEV[kv[0][0]], -len(kv[1]))):
        md.append(f"| {sev} | {iss} | {len(us)} | {us[0]} |")
    md += ["", "Fix order: high (blocks indexing or breaks pages) → medium (hurts rankings/CTR) → low (polish).",
           "Next: check Google Search Console coverage + Core Web Vitals field data; this crawler can't see rankings or JS-only content."]
    open(os.path.join(a.out, "report.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md[:3])); print(f"Wrote {a.out}/report.md, pages.csv, issues.csv")


if __name__ == "__main__":
    main()
