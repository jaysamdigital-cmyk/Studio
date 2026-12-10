#!/usr/bin/env python3
"""Log, label and check AI-generated images for client work.

  add      record one generated/edited image in the client's AI log (CSV) with its sha256
  label    decide whether the EU AI Act Art. 50(4) visible label is likely needed, and suggest disclosure text
  check    every image in a delivery folder is logged; flags provenance (C2PA) metadata present/missing
  estimate cost range for N images from a dated price table (examples/prices.yaml)

Decision support, not legal advice: the label rules are summarised in references/legal.md with sources.
"""
import argparse, csv, datetime as dt, hashlib, json, os, sys

FIELDS = ["date", "file", "sha256", "client", "provider", "model", "plan", "prompt", "human_edits", "realistic",
          "depicts_real_person", "depicts_real_place_or_event", "eu_audience", "label", "disclosure", "notes"]
IMG = (".png", ".jpg", ".jpeg", ".webp", ".avif", ".tif", ".tiff", ".gif", ".heic")

def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

def yes(v):
    return str(v).strip().lower() in ("1", "y", "yes", "true")

def decide(realistic, person, place, eu, edits="", partial=False):
    """Returns (label: required|recommended|not-needed, reason, disclosure text)."""
    kind = "partially AI-modified" if partial else "AI-generated"
    if not eu:
        if person and realistic:
            return ("recommended", "Realistic image of a real person: label anyway (platform rules, FTC/ASA misleading-ad risk, likeness rights).",
                    f"Image {kind}.")
        return ("not-needed", "No EU audience; follow platform rules (Meta/Google AI labels) and do not mislead.", "")
    if realistic and (person or place):
        return ("required", "Realistic content resembling real people/places/events can be a 'deep fake' under EU AI Act Art. 50(4) "
                "(applies from 2 Aug 2026 to deployers publishing to EU audiences).", f"{kind[0].upper()}{kind[1:]} image.")
    if realistic:
        return ("recommended", "Photorealistic but no real person/place: generally outside Art. 50(4), but disclose if viewers could take it "
                "for a genuine photo of a real product or result (misleading-advertising rules).", f"Image {kind}.")
    if partial and not realistic:
        return ("not-needed", "Minor or stylised edit; light/colour fixes and small extensions are generally out of scope.", "")
    return ("not-needed", "Clearly illustrative/stylised: not a deep fake. Keep the log entry for provenance.", "")

def cmd_add(a):
    if not os.path.isfile(a.file):
        sys.exit(f"no such file: {a.file}")
    label, reason, text = decide(a.realistic, a.real_person, a.real_place, not a.no_eu, a.human_edits, a.partial)
    row = {"date": dt.date.today().isoformat(), "file": os.path.basename(a.file), "sha256": sha(a.file), "client": a.client,
           "provider": a.provider, "model": a.model, "plan": a.plan, "prompt": a.prompt.replace("\n", " "), "human_edits": a.human_edits,
           "realistic": a.realistic, "depicts_real_person": a.real_person, "depicts_real_place_or_event": a.real_place,
           "eu_audience": not a.no_eu, "label": label, "disclosure": text, "notes": a.notes}
    new = not os.path.exists(a.log)
    if not new:
        with open(a.log, newline="", encoding="utf-8") as f:
            if any(r["sha256"] == row["sha256"] for r in csv.DictReader(f)):
                print(f"already logged: {row['file']}"); return 0
    os.makedirs(os.path.dirname(os.path.abspath(a.log)), exist_ok=True)
    with open(a.log, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new: w.writeheader()
        w.writerow(row)
    print(f"logged {row['file']}: label {label}. {reason}" + (f" Suggested text: \"{text}\"" if text else ""))
    if a.real_person:
        print("  ! real person: get written consent/model release for the likeness; never imitate a celebrity or public figure.")
    return 0

def cmd_label(a):
    label, reason, text = decide(a.realistic, a.real_person, a.real_place, not a.no_eu, partial=a.partial)
    print(json.dumps({"label": label, "reason": reason, "disclosure": text}, indent=2))
    return 0

def provenance(path):
    """Cheap heuristic: does the file carry C2PA/JUMBF or IPTC 'trainedAlgorithmicMedia' markers?"""
    with open(path, "rb") as f:
        data = f.read()
    c2pa = b"c2pa" in data or b"jumb" in data
    iptc = b"trainedAlgorithmicMedia" in data or b"compositeWithTrainedAlgorithmicMedia" in data
    return c2pa, iptc

def cmd_check(a):
    logged = {}
    if os.path.exists(a.log):
        with open(a.log, newline="", encoding="utf-8") as f:
            logged = {r["sha256"]: r for r in csv.DictReader(f)}
    bad = 0
    for root, _, files in os.walk(a.folder):
        for n in sorted(files):
            if not n.lower().endswith(IMG): continue
            p = os.path.join(root, n); h = sha(p); r = logged.get(h)
            c2pa, iptc = provenance(p)
            prov = "C2PA" if c2pa else ("IPTC-AI" if iptc else "no provenance metadata")
            if r:
                warn = ""
                if r["label"] == "required" and not (c2pa or iptc):
                    warn = " | label REQUIRED: make sure the visible label is on the asset/post; metadata was stripped"
                print(f"OK    {n}: {r['model']} ({r['label']}) [{prov}]{warn}")
            elif c2pa or iptc:
                bad += 1; print(f"UNLOGGED {n}: carries AI/provenance metadata [{prov}] but is not in the AI log")
            elif a.strict:
                bad += 1; print(f"UNKNOWN {n}: not in the AI log (if it is AI-made, log it; if not, ignore with care)")
    print(f"{'FAIL' if bad else 'PASS'}: {bad} problem(s)")
    return 1 if bad else 0

def cmd_estimate(a):
    import yaml
    t = yaml.safe_load(open(a.prices, encoding="utf-8"))
    m = t["models"].get(a.model)
    if not m: sys.exit(f"unknown model {a.model}; known: {', '.join(t['models'])}")
    n = a.images * a.variants
    lo, hi = m["low"] * n, m["high"] * n
    print(f"{a.model}: {n} generations ({a.images} finals x {a.variants} tries) = ${lo:.2f}-${hi:.2f} "
          f"(prices as of {t['as_of']}, {'verified' if t.get('verified') else 'UNVERIFIED: check the pricing page'}). Licence: {m['licence']}")
    if hi > 0 and hi >= a.approval_over:
        print("  ! paid generation: get the client's/agency's approval for this spend before generating (CLAUDE.md)"
              + (f"; total is over the ${a.approval_over:.0f} threshold" if a.approval_over else ""))
    return 0

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    def flags(p):
        p.add_argument("--realistic", action="store_true", help="photorealistic (could pass as a photo)")
        p.add_argument("--real-person", action="store_true", help="resembles an existing person")
        p.add_argument("--real-place", action="store_true", help="resembles a real place, object or event")
        p.add_argument("--partial", action="store_true", help="AI edit of a real photo (inpaint, extend, replace)")
        p.add_argument("--no-eu", action="store_true", help="not published to an EU audience")
    p = sp.add_parser("add"); p.add_argument("file"); p.add_argument("--log", required=True); p.add_argument("--client", required=True)
    p.add_argument("--provider", required=True); p.add_argument("--model", required=True); p.add_argument("--plan", default="",
        help="account tier, e.g. 'API', 'Firefly enterprise' (matters for indemnity)")
    p.add_argument("--prompt", default=""); p.add_argument("--human-edits", default="", help="what a person changed afterwards")
    p.add_argument("--notes", default=""); flags(p); p.set_defaults(fn=cmd_add)
    p = sp.add_parser("label"); flags(p); p.set_defaults(fn=cmd_label)
    p = sp.add_parser("check"); p.add_argument("folder"); p.add_argument("--log", required=True)
    p.add_argument("--strict", action="store_true", help="every image must be logged"); p.set_defaults(fn=cmd_check)
    p = sp.add_parser("estimate"); p.add_argument("model"); p.add_argument("--images", type=int, default=1)
    p.add_argument("--variants", type=int, default=4, help="generations per final image (tries, upscales)")
    p.add_argument("--approval-over", type=float, default=0.0, help="flag totals at or above this (default: always flag paid)")
    p.add_argument("--prices", default=os.path.join(os.path.dirname(__file__), "..", "examples", "prices.yaml")); p.set_defaults(fn=cmd_estimate)
    a = ap.parse_args(argv)
    return a.fn(a)

if __name__ == "__main__":
    sys.exit(main())
