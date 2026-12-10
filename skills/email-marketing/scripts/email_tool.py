#!/usr/bin/env python3
"""email_tool.py - branded marketing emails (MJML) + pre-send checks + sending-domain authentication check.

  build  content.yaml --brand brand.json --out dist/      -> <name>.html (MJML-compiled, inlined CSS), <name>.txt, <name>.mjml
  lint   dist/<name>.html [--site example.com]            -> size/Gmail clipping, alt text, links, unsubscribe, address,
                                                             preheader, UTM, https, no scripts/forms; exit 1 on FAIL
  auth   example.com [--selectors google,k1,...]          -> SPF / DKIM / DMARC / MX report for the sending domain
         [--records fixture.json]                            (offline: records from a JSON file instead of live DNS)

Templates (templates/*.mjml.j2): promo, newsletter, welcome. Colours/fonts from brand.json; the accent used for
buttons and links is darkened from the brand scale until it meets WCAG AA (4.5:1) on its background.
MJML is pinned (npx mjml@4.18.0, MIT). Nothing here sends email: sending is outward-facing and needs approval.
"""
import argparse
import json
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
TPL = HERE.parent / "templates"
MJML = "mjml@4.18.0"
GOOGLE_FONTS = {"Inter", "Montserrat", "Outfit", "Poppins", "Roboto", "Open Sans", "Lato", "DM Sans", "Manrope", "Work Sans",
                "Source Sans 3", "Nunito Sans", "Plus Jakarta Sans", "Space Grotesk", "Raleway", "Playfair Display", "Lora"}
COMMON_SELECTORS = ["google", "selector1", "selector2", "k1", "k2", "s1", "s2", "default", "mail", "dkim", "smtp",
                    "mandrill", "mxvault", "sendgrid", "zoho", "protonmail", "brevo", "mailjet", "pm", "em", "sig1"]


# ---------- colour helpers ----------
def _lin(c):
    c = c / 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def lum(h):
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def mix(a, b, t):
    a, b = a.lstrip("#"), b.lstrip("#")
    return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02X}" for i in (0, 2, 4))


def first_passing(candidates, against, ratio=4.5):
    for c in candidates:
        if contrast(c, against) >= ratio:
            return c
    return candidates[-1]


def palette(brand):
    col = brand.get("colors", {})
    scale = brand.get("scales", {}).get("accent", {})
    accent = col.get("accent", "#2D6CDF")
    on = col.get("on_accent", "#FFFFFF")
    ink = col.get("ink", col.get("text", "#141414"))
    steps = [accent] + [scale[k] for k in ("600", "700", "800", "900") if k in scale] + [mix(accent, "#000000", t) for t in (0.2, 0.35, 0.5)]
    return {"page": col.get("bg", "#F4F4F4"), "ink": ink, "accent": accent, "on_accent": on,
            "accent_bg": first_passing(steps, on), "link": first_passing(steps, "#FFFFFF"),
            "accent_text": first_passing(steps, "#FFFFFF"), "muted": first_passing([mix(ink, "#FFFFFF", 0.4), mix(ink, "#FFFFFF", 0.25), ink], col.get("bg", "#F4F4F4")),
            "rule": mix(ink, "#FFFFFF", 0.85)}


# ---------- build ----------
def utm_filter(site_domain, utm):
    def f(url):
        if not url or not utm or url.startswith(("mailto:", "tel:", "{{", "*|", "%")):
            return url
        u = urllib.parse.urlsplit(url)
        if site_domain and not u.netloc.endswith(site_domain):
            return url
        q = dict(urllib.parse.parse_qsl(u.query))
        for k, v in utm.items():
            q.setdefault(f"utm_{k}", str(v))
        return urllib.parse.urlunsplit((u.scheme, u.netloc, u.path, urllib.parse.urlencode(q), u.fragment))
    return f


def plain_text(d):
    utm = utm_filter(d.get("site_domain"), d.get("utm"))
    out = [d["headline"], ""]
    out += [p + "\n" for p in d["body_paragraphs"]]
    if d.get("cta") and d.get("template") != "newsletter":
        out += [f"{d['cta']['label']}: {utm(d['cta']['url'])}", ""]
    for it in d.get("items") or []:
        out += [f"- {it['title']}: {it['text']}" + (f" {utm(it['url'])}" if it.get("url") else "")]
    if d.get("cta") and d.get("template") == "newsletter":
        out += ["", f"{d['cta']['label']}: {utm(d['cta']['url'])}"]
    f = d["footer"]
    out += ["", "--", f["reason"], f"{d['from_name']} · {f['address']}", f"Unsubscribe: {f['unsubscribe_url']}"]
    return "\n".join(out).strip() + "\n"


def c_build(a):
    import jinja2
    import yaml
    d = yaml.safe_load(Path(a.content).read_text())
    brand = json.loads(Path(a.brand).read_text()) if a.brand else {}
    missing = [k for k in ("template", "subject", "preheader", "from_name", "headline", "body", "footer") if not d.get(k)]
    missing += [f"footer.{k}" for k in ("reason", "address", "unsubscribe_url") if not (d.get("footer") or {}).get(k)]
    if missing:
        sys.exit("content.yaml is missing: " + ", ".join(missing))
    font = d.get("font") or brand.get("fonts", {}).get("body", "Helvetica")
    d.update(c=palette(brand), font=font, radius=min(int(brand.get("radius", 8)), 12),
             font_stack=f"'{font}', -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif",
             font_url=d.get("font_url") or (f"https://fonts.googleapis.com/css2?family={font.replace(' ', '+')}:wght@400;700;800&display=swap" if font in GOOGLE_FONTS else None),
             body_paragraphs=[p.strip() for p in re.split(r"\n\s*\n", d["body"]) if p.strip()])
    env = jinja2.Environment(loader=jinja2.FileSystemLoader(TPL), autoescape=True,
                             trim_blocks=True, lstrip_blocks=True)
    env.filters["utm"] = utm_filter(d.get("site_domain"), d.get("utm"))
    mjml_src = env.get_template(f"{d['template']}.mjml.j2").render(**d)
    out = Path(a.out).resolve(); out.mkdir(parents=True, exist_ok=True)
    name = a.name or Path(a.content).stem
    (out / f"{name}.mjml").write_text(mjml_src)
    r = subprocess.run(["npx", "-y", MJML, str(out / f"{name}.mjml"), "-o", str(out / f"{name}.html"), "--config.validationLevel", "strict",
                        "--config.minify", "false"], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"MJML failed:\n{r.stderr or r.stdout}")
    (out / f"{name}.txt").write_text(plain_text(d))
    (out / f"{name}.meta.json").write_text(json.dumps({"subject": d["subject"], "preheader": d["preheader"], "from_name": d["from_name"]}, indent=2))
    c = d["c"]
    print(f"built {out / name}.html (+ .txt, .mjml)  button {c['accent_bg']} on text {c['on_accent']} = {contrast(c['accent_bg'], c['on_accent']):.1f}:1")


# ---------- lint ----------
class Scan(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.imgs, self.links, self.tags, self.text, self.title = [], [], set(), [], ""
        self._a, self._t = None, False

    def handle_starttag(self, tag, attrs):
        at = dict(attrs); self.tags.add(tag)
        if tag == "img":
            self.imgs.append(at)
        elif tag == "a":
            self._a = {"href": at.get("href", ""), "text": ""}
            self.links.append(self._a)
        elif tag == "title":
            self._t = True

    def handle_endtag(self, tag):
        if tag == "a":
            self._a = None
        elif tag == "title":
            self._t = False

    def handle_data(self, data):
        if self._t:
            self.title += data
        self.text.append(data)
        if self._a is not None:
            self._a["text"] += data


def c_lint(a):
    raw = Path(a.html).read_bytes(); html = raw.decode("utf-8", "replace")
    s = Scan(); s.feed(html)
    text = " ".join(" ".join(s.text).split()).lower()
    res = []

    def r(level, msg):
        res.append((level, msg))
    kb = len(raw) / 1024
    r("FAIL" if kb > 102 else "WARN" if kb > 85 else "PASS", f"HTML size {kb:.0f} KB (Gmail clips messages over 102 KB)")
    r("PASS" if s.title.strip() else "WARN", f"<title>: {s.title.strip()[:60] or 'missing'}")
    pre = re.search(r'<div style="display:none;[^>]*>(.*?)</div>', html, re.S)
    r("PASS" if pre and pre.group(1).strip() else "WARN", "preheader text present" if pre else "no preheader")
    no_alt = [i.get("src", "?") for i in s.imgs if i.get("alt") is None]
    r("FAIL" if no_alt else "PASS", f"images without alt: {len(no_alt)} of {len(s.imgs)}" + (f" ({no_alt[0]})" if no_alt else ""))
    http_imgs = [i.get("src") for i in s.imgs if str(i.get("src", "")).startswith("http://")]
    r("FAIL" if http_imgs else "PASS", f"images over http: {len(http_imgs)}")
    local_imgs = [i.get("src") for i in s.imgs if not re.match(r"^(https?:|cid:|\{\{|\*\|)", str(i.get("src", "")))]
    r("FAIL" if local_imgs else "PASS", f"images not on a public URL: {len(local_imgs)}" + (f" ({local_imgs[0]})" if local_imgs else ""))
    bad = [l["href"] for l in s.links if not l["href"] or l["href"] in ("#", "http://", "https://")]
    r("FAIL" if bad else "PASS", f"empty/placeholder links: {len(bad)}")
    insecure = [l["href"] for l in s.links if l["href"].startswith("http://")]
    r("WARN" if insecure else "PASS", f"http:// links: {len(insecure)}")
    unsub = [l for l in s.links if "unsubscribe" in (l["text"] + l["href"]).lower()]
    r("PASS" if unsub else "FAIL", "unsubscribe link present (CAN-SPAM, PECR/GDPR; Gmail/Yahoo bulk-sender rules)")
    r("PASS" if re.search(r"\d", text[-600:]) else "WARN", "postal address in footer (CAN-SPAM) - check it is the real one")
    if a.site:
        own = [l["href"] for l in s.links if a.site in l["href"]]
        no_utm = [h for h in own if "utm_" not in h and not re.search(r"unsubscribe|preferences|account|privacy", h.lower())]
        r("WARN" if no_utm else "PASS", f"links to {a.site} without UTM: {len(no_utm)} of {len(own)}")
    for tag in ("script", "form", "iframe", "video", "object", "embed"):
        if tag in s.tags:
            r("FAIL", f"<{tag}> is stripped or blocked by email clients")
    spam = re.findall(r"\b(free money|act now|100% free|risk[- ]free|winner|cash bonus|no cost|click here)\b", text)
    r("WARN" if spam else "PASS", f"spam-trigger phrases: {', '.join(sorted(set(spam))) or 'none'}")
    words = len(text.split()); r("PASS" if words >= 50 or not s.imgs else "WARN", f"{words} words of text (image-only emails hurt deliverability)")
    txt = Path(a.html).with_suffix(".txt")
    r("PASS" if txt.exists() else "WARN", f"plain-text part {'found' if txt.exists() else 'missing'} ({txt.name})")
    for lvl, msg in res:
        print(f"{lvl:4}  {msg}")
    fails = sum(1 for l, _ in res if l == "FAIL")
    print(f"\n{fails} fail, {sum(1 for l, _ in res if l == 'WARN')} warn")
    sys.exit(1 if fails else 0)


# ---------- auth ----------
def resolver(records_file):
    if records_file:
        data = json.loads(Path(records_file).read_text())
        return lambda name, rtype: data.get(f"{rtype}:{name.lower().rstrip('.')}", [])
    try:
        import dns.resolver  # dnspython, if installed

        def q(name, rtype):
            try:
                return ["".join(p.decode() for p in r.strings) if rtype == "TXT" else r.to_text() for r in dns.resolver.resolve(name, rtype)]
            except Exception:
                return []
        return q
    except ImportError:
        def doh(name, rtype):  # DNS over HTTPS (Cloudflare JSON API)
            url = f"https://cloudflare-dns.com/dns-query?name={urllib.parse.quote(name)}&type={rtype}"
            req = urllib.request.Request(url, headers={"accept": "application/dns-json"})
            try:
                ans = json.load(urllib.request.urlopen(req, timeout=10)).get("Answer", [])
            except Exception as e:
                sys.exit(f"DNS lookup failed ({e}); pip install dnspython, allow cloudflare-dns.com, or use --records")
            return [x["data"].replace('" "', "").strip('"') for x in ans if x.get("type") in (16, 15, 5)]
        return doh


def spf_lookups(record, q, depth=0, seen=None):
    seen = seen or set()
    n = 0
    for term in record.split()[1:]:
        t = term.lstrip("+-~?").lower()
        if t.startswith(("include:", "redirect=")):
            n += 1
            dom = t.split(":", 1)[1] if t.startswith("include:") else t.split("=", 1)[1]
            if dom not in seen and depth < 10:
                seen.add(dom)
                sub = [x for x in q(dom, "TXT") if x.lower().startswith("v=spf1")]
                if sub:
                    n += spf_lookups(sub[0], q, depth + 1, seen)
        elif t in ("a", "mx", "ptr") or t.startswith(("a:", "mx:", "ptr:", "exists:", "a/", "mx/")):
            n += 1
    return n


def c_auth(a):
    q = resolver(a.records)
    dom = a.domain.lower().strip(".")
    res = []

    def r(level, msg):
        res.append((level, msg))
    mx = q(dom, "MX")
    r("PASS" if mx else "WARN", f"MX: {', '.join(mx) if mx else 'none (fine for send-only domains, but replies will bounce)'}")
    spf = [x for x in q(dom, "TXT") if x.lower().startswith("v=spf1")]
    if not spf:
        r("FAIL", "SPF: no v=spf1 record")
    elif len(spf) > 1:
        r("FAIL", f"SPF: {len(spf)} records (must be exactly one; merge them)")
    else:
        rec = spf[0]; last = rec.split()[-1].lower()
        r("PASS", f"SPF: {rec}")
        r({"-all": "PASS", "~all": "PASS"}.get(last, "FAIL" if last in ("+all", "all") else "WARN"),
          f"SPF ends with {last} ({'ok' if last in ('-all', '~all') else '+all lets anyone send as you' if last in ('+all', 'all') else '?all/none gives no protection'})")
        n = spf_lookups(rec, q)
        r("FAIL" if n > 10 else "WARN" if n > 8 else "PASS", f"SPF DNS lookups: {n} (limit 10)")
    dm = [x for x in q(f"_dmarc.{dom}", "TXT") if x.lower().startswith("v=dmarc1")]
    if not dm:
        r("FAIL", "DMARC: no record at _dmarc (Gmail/Yahoo require one for bulk senders)")
    else:
        tags = dict(t.strip().split("=", 1) for t in dm[0].split(";") if "=" in t)
        p = tags.get("p", "").lower()
        r({"reject": "PASS", "quarantine": "PASS", "none": "WARN"}.get(p, "FAIL"),
          f"DMARC policy p={p or '?'}" + (" (monitoring only: move to quarantine once reports are clean)" if p == "none" else ""))
        r("PASS" if "rua" in tags else "WARN", f"DMARC aggregate reports (rua): {tags.get('rua', 'not set - you will not see who sends as you')}")
        if tags.get("pct", "100") != "100":
            r("WARN", f"DMARC pct={tags['pct']} (policy applies to only part of the mail)")
    sels = a.selectors.split(",") if a.selectors else COMMON_SELECTORS
    found = []
    for s in sels:
        rec = [x for x in q(f"{s}._domainkey.{dom}", "TXT") if "p=" in x]
        rec += [x for x in q(f"{s}._domainkey.{dom}", "CNAME")]
        if rec:
            found.append(s)
            if re.search(r"p=\s*(;|$)", rec[0]):
                r("WARN", f"DKIM {s}: key is empty (revoked)")
    r("PASS" if found else "WARN", f"DKIM selectors found: {', '.join(found) if found else 'none of ' + str(len(sels)) + ' checked - ask the ESP for its selector and pass --selectors'}")
    bimi = q(f"default._bimi.{dom}", "TXT")
    r("INFO", f"BIMI: {'present' if bimi else 'not set (optional; needs DMARC quarantine/reject + a VMC/CMC for Gmail)'}")
    print(f"Sending-domain check: {dom}")
    for lvl, msg in res:
        print(f"{lvl:4}  {msg}")
    print("\nAlso required for bulk senders (Gmail/Yahoo, 5k+/day): one-click unsubscribe headers (RFC 8058) from the ESP, "
          "spam complaints under 0.3% (Postmaster Tools), aligned From domain.")
    sys.exit(1 if any(l == "FAIL" for l, _ in res) else 0)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    x = s.add_parser("build"); x.add_argument("content"); x.add_argument("--brand"); x.add_argument("--out", default="dist")
    x.add_argument("--name"); x.set_defaults(fn=c_build)
    x = s.add_parser("lint"); x.add_argument("html"); x.add_argument("--site", help="your domain, to check UTM tagging"); x.set_defaults(fn=c_lint)
    x = s.add_parser("auth"); x.add_argument("domain"); x.add_argument("--selectors"); x.add_argument("--records"); x.set_defaults(fn=c_auth)
    a = p.parse_args(); a.fn(a)


if __name__ == "__main__":
    main()
