#!/usr/bin/env python3
"""bizdocs.py - agency paperwork from YAML: quotes, invoices, proposals (HTML -> PDF), plus client onboarding.

  quote     quote.yaml   -> Q-<n>.html/.pdf
  invoice   invoice.yaml -> INV-<n>.html/.pdf  (numbers come from the ledger, never reused)
  proposal  proposal.yaml -> proposal.html/.pdf
  client    <slug> --name "Client Ltd"  -> clients/<slug>/ scaffold
  ledger    show invoices: issued / paid / overdue totals

agency.yaml holds the agency's own details (name, address, company/VAT number, bank details, terms).
Money uses Decimal, rounded half-up per line.
"""
import argparse
import csv
import datetime as dt
import subprocess
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader

HERE = Path(__file__).resolve().parent
TPL = Environment(loader=FileSystemLoader(HERE.parent / "templates"), autoescape=True)
CUR = {"GBP": "£", "USD": "$", "EUR": "€", "AUD": "A$", "CAD": "C$"}
Q = Decimal("0.01")


def num(d):
    return format(Decimal(d).normalize(), "f")


def money(x, cur):
    return f"{CUR.get(cur, cur + ' ')}{Decimal(x).quantize(Q, ROUND_HALF_UP):,.2f}"


def load(path):
    d = yaml.safe_load(open(path)); base = Path(path).parent
    agency_file = base / d.get("agency", "agency.yaml")
    d["agency"] = yaml.safe_load(open(agency_file)) if agency_file.exists() else {}
    return d


def totals(d):
    cur = d.get("currency", "GBP"); vat_rate = Decimal(str(d.get("vat_rate", 0)))
    lines, sub = [], Decimal(0)
    for it in d["items"]:
        qty = Decimal(str(it.get("qty", 1))); rate = Decimal(str(it["rate"]))
        amt = (qty * rate).quantize(Q, ROUND_HALF_UP); sub += amt
        lines.append({**it, "qty": num(qty), "rate_f": money(rate, cur), "amount_f": money(amt, cur)})
    disc = Decimal(str(d.get("discount", 0))).quantize(Q)
    net = sub - disc; vat = (net * vat_rate / 100).quantize(Q, ROUND_HALF_UP); total = net + vat
    return lines, {"subtotal": money(sub, cur), "discount": money(disc, cur) if disc else "", "vat": money(vat, cur),
                   "vat_rate": num(vat_rate), "total": money(total, cur), "total_raw": str(total), "currency": cur}


def pdf(html_path):
    out = html_path.with_suffix(".pdf")
    subprocess.run(["node", str(HERE / "html2pdf.mjs"), str(html_path), str(out)], check=True)
    return out


def render(kind, d, outdir, stem):
    outdir.mkdir(parents=True, exist_ok=True)
    html = TPL.get_template(f"{kind}.html").render(d=d, a=d["agency"], kind=kind)
    p = outdir / f"{stem}.html"; p.write_text(html)
    return pdf(p)


def c_quote(a):
    d = load(a.yaml); d["lines"], d["t"] = totals(d)
    d.setdefault("date", dt.date.today().isoformat())
    d.setdefault("valid_until", (dt.date.fromisoformat(str(d["date"])) + dt.timedelta(days=30)).isoformat())
    d["title"] = "Quote"; d["number"] = d.get("number") or f"Q-{dt.date.today():%Y%m%d}"
    print("->", render("doc", d, Path(a.out), d["number"]))


def ledger_path(a): return Path(a.ledger)


def next_number(ledger, prefix):
    n = 0
    if ledger.exists():
        for r in csv.DictReader(open(ledger)):
            if r["number"].startswith(prefix):
                n = max(n, int(r["number"].rsplit("-", 1)[1]))
    return f"{prefix}{n + 1:04d}"


def c_invoice(a):
    d = load(a.yaml); d["lines"], d["t"] = totals(d)
    led = ledger_path(a); prefix = d["agency"].get("invoice_prefix", "INV-") + f"{dt.date.today():%Y}-"
    d["number"] = next_number(led, prefix)
    d["date"] = str(d.get("date") or dt.date.today())
    terms = int(d.get("payment_days", d["agency"].get("payment_days", 14)))
    d["due"] = (dt.date.fromisoformat(d["date"]) + dt.timedelta(days=terms)).isoformat()
    d["title"] = "Invoice"
    out = render("doc", d, Path(a.out), d["number"])
    new = not led.exists()
    with open(led, "a", newline="") as f:
        w = csv.writer(f)
        if new: w.writerow(["number", "date", "due", "client", "currency", "total", "status", "paid_on"])
        w.writerow([d["number"], d["date"], d["due"], d["client"]["name"], d["t"]["currency"], d["t"]["total_raw"], "issued", ""])
    print("->", out, f"(logged in {led}; send it, then mark paid with: ledger --paid {d['number']})")


def c_ledger(a):
    led = ledger_path(a)
    rows = list(csv.DictReader(open(led))) if led.exists() else []
    if a.paid:
        for r in rows:
            if r["number"] == a.paid: r["status"] = "paid"; r["paid_on"] = dt.date.today().isoformat()
        with open(led, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    today = dt.date.today().isoformat(); agg = {}
    for r in rows:
        st = "overdue" if r["status"] == "issued" and r["due"] < today else r["status"]
        k = (st, r["currency"]); agg[k] = agg.get(k, Decimal(0)) + Decimal(r["total"])
        if st == "overdue": print(f"OVERDUE {r['number']} {r['client']} {r['total']} {r['currency']} due {r['due']}")
    for (st, cur), v in sorted(agg.items()): print(f"{st:8} {money(v, cur)}")


def c_proposal(a):
    d = load(a.yaml)
    for opt in d.get("options", []):
        opt["lines"], opt["t"] = totals({**opt, "currency": d.get("currency", "GBP"), "vat_rate": d.get("vat_rate", 0)})
    d.setdefault("date", dt.date.today().isoformat())
    print("->", render("proposal", d, Path(a.out), a.stem))


CLIENT_FILES = {
    "brief.md": "# {name}: brief\n\n- Goal:\n- Audience:\n- Offer:\n- Channels:\n- Budget:\n- Deadline:\n- Approver (name, email):\n- Brand assets received:\n",
    "checks.md": "# {name}: corrections log\n\nEvery piece of feedback becomes a rule. Read before every job.\n\n## DO\n\n## DON'T\n",
    "CREDITS.md": "# {name}: third-party assets\n\n| Asset | Source URL | Licence | Used in |\n|---|---|---|---|\n",
    "access.md": "# {name}: access checklist (no passwords here)\n\nGrant access via each platform's user/partner system; never share passwords.\n\n- [ ] Domain registrar / DNS (Cloudflare member invite)\n- [ ] Website CMS / hosting\n- [ ] Google Analytics 4 (Editor)\n- [ ] Google Search Console (Full)\n- [ ] Google Ads (manager account link)\n- [ ] Meta Business Manager (partner access)\n- [ ] Social profiles (Postiz connection)\n- [ ] Google Business Profile (Manager)\n",
    "status.md": "# {name}: status\n\n| Date | Deliverable | Version | Status | Notes |\n|---|---|---|---|---|\n",
}


def c_client(a):
    root = Path(a.root) / a.slug
    if root.exists():
        sys.exit(f"{root} exists; not overwriting")
    for sub in ("assets/in", "assets/brand", "renders", "docs"):
        (root / sub).mkdir(parents=True)
    for fn, body in CLIENT_FILES.items():
        (root / fn).write_text(body.format(name=a.name))
    (root / "brand.json").write_text('{"name": "%s", "colors": {}, "fonts": {}}\n' % a.name)
    (root / ".gitignore").write_text("renders/\nassets/in/\n*.mp4\n*.mov\n*.wav\n*.psd\n")
    pipe = Path(a.root) / "_pipeline.csv"
    if not pipe.exists(): pipe.write_text("client,slug,stage,value,next_action,next_date,source\n")
    with open(pipe, "a") as f: f.write(f"{a.name},{a.slug},onboarding,,send welcome + access checklist,{dt.date.today()},\n")
    print(f"-> {root} (brand: run brand-kit init into {root}/brand.json)")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    for name, fn in (("quote", c_quote), ("invoice", c_invoice)):
        x = s.add_parser(name); x.add_argument("yaml"); x.add_argument("--out", default="docs"); x.add_argument("--ledger", default="invoices.csv"); x.set_defaults(fn=fn)
    x = s.add_parser("proposal"); x.add_argument("yaml"); x.add_argument("--out", default="docs"); x.add_argument("--stem", default="proposal"); x.set_defaults(fn=c_proposal)
    x = s.add_parser("ledger"); x.add_argument("--ledger", default="invoices.csv"); x.add_argument("--paid"); x.set_defaults(fn=c_ledger)
    x = s.add_parser("client"); x.add_argument("slug"); x.add_argument("--name", required=True); x.add_argument("--root", default="clients"); x.set_defaults(fn=c_client)
    a = p.parse_args(); a.fn(a)


if __name__ == "__main__":
    main()
