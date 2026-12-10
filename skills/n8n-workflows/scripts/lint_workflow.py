#!/usr/bin/env python3
"""Lint n8n workflow JSON before import or commit. No n8n install needed.

Checks: valid JSON with nodes/connections; unique node names and ids; every connection points at a real node;
every non-trigger node has an input; no stored credential ids; no secrets in parameters (tokens, keys, passwords,
bearer headers); https only; webhooks use responseNode/headerAuth sensibly; Code nodes parse (node --check).
--ready also fails while REPLACE_ME placeholders remain (use before going live).
Usage: lint_workflow.py [--ready] workflows/*.json
"""
import json, re, subprocess, sys, tempfile, os, shutil

SECRET = [
    (r"\bsk_(live|test)_[0-9a-zA-Z]{8,}", "Stripe-style secret key"),
    (r"\bxox[baprs]-[0-9A-Za-z-]{10,}", "Slack token"),
    (r"\bpat-[a-z]{2,3}\d?-[0-9a-f-]{20,}", "HubSpot private app token"),
    (r"\bAIza[0-9A-Za-z_-]{30,}", "Google API key"),
    (r"\bya29\.[0-9A-Za-z_-]{20,}", "Google OAuth token"),
    (r"\bgh[pousr]_[0-9A-Za-z]{30,}", "GitHub token"),
    (r"\bEAA[0-9A-Za-z]{30,}", "Meta access token"),
    (r"(?i)bearer\s+[0-9a-z._-]{16,}", "hard-coded bearer token"),
    (r"(?i)\b(password|passwd|api[_-]?key|secret|access[_-]?token)\b\s*[:=]\s*['\"][^'\"{$]{6,}['\"]", "hard-coded secret"),
]
TRIGGER = re.compile(r"(Trigger|webhook|formTrigger|manualTrigger|cron|interval)$", re.I)

def walk(v, path=""):
    if isinstance(v, dict):
        for k, x in v.items():
            yield from walk(x, f"{path}.{k}")
    elif isinstance(v, list):
        for i, x in enumerate(v):
            yield from walk(x, f"{path}[{i}]")
    else:
        yield path, v

def lint(path, ready):
    errs, warns = [], []
    try:
        wf = json.load(open(path, encoding="utf-8"))
    except Exception as e:
        return [f"not valid JSON: {e}"], []
    nodes = wf.get("nodes")
    if not isinstance(nodes, list) or not nodes or not isinstance(wf.get("connections"), dict):
        return ["missing nodes/connections"], []
    names = [n.get("name") for n in nodes]
    ids = [n.get("id") for n in nodes]
    for dup in {x for x in names if names.count(x) > 1}:
        errs.append(f"duplicate node name {dup!r}")
    for dup in {x for x in ids if x and ids.count(x) > 1}:
        errs.append(f"duplicate node id {dup!r}")
    by = {n["name"]: n for n in nodes}
    has_input = set()
    for src, outs in wf["connections"].items():
        if src not in by:
            errs.append(f"connection from unknown node {src!r}")
        for kind, branches in outs.items():
            for br in branches or []:
                for c in br or []:
                    if c.get("node") not in by:
                        errs.append(f"{src!r} connects to unknown node {c.get('node')!r}")
                    else:
                        has_input.add(c["node"])
    for n in nodes:
        t, nm, p = n.get("type", ""), n.get("name"), n.get("parameters", {})
        if t.endswith("stickyNote"):
            continue
        if not TRIGGER.search(t) and nm not in has_input:
            errs.append(f"{nm!r} has no input (disconnected)")
        if not isinstance(n.get("typeVersion"), (int, float)):
            errs.append(f"{nm!r} missing typeVersion")
        for cred, ref in (n.get("credentials") or {}).items():
            if isinstance(ref, dict) and ref.get("id"):
                errs.append(f"{nm!r} stores a credential id for {cred} (strip before sharing; pick credentials after import)")
        for ppath, val in walk(p):
            if not isinstance(val, str):
                continue
            for rx, what in SECRET:
                if re.search(rx, val):
                    errs.append(f"{nm!r}{ppath}: {what}")
            for url in re.findall(r"\bhttp://[^\s'\"}]+", val):
                if not re.match(r"http://(localhost|127\.0\.0\.1)", url):
                    errs.append(f"{nm!r}{ppath}: non-https URL {url}")
            if ready and "REPLACE_ME" in val:
                errs.append(f"{nm!r}{ppath}: placeholder REPLACE_ME still set")
        if t == "n8n-nodes-base.webhook":
            if p.get("responseMode") == "responseNode" and not any(
                    by[c["node"]]["type"].endswith("respondToWebhook") for c in reachable(wf, nm, by)):
                errs.append(f"{nm!r} uses responseNode but no Respond to Webhook node follows")
            if p.get("authentication", "none") == "none" and not p.get("options", {}).get("allowedOrigins"):
                warns.append(f"{nm!r}: public webhook with no auth and no allowedOrigins")
        if t == "n8n-nodes-base.code" and shutil.which("node"):
            body = p.get("jsCode", "")
            with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
                f.write(f"async function n8nCode($input, $, $json){{\n{body}\n}}\n")
            r = subprocess.run(["node", "--check", f.name], capture_output=True, text=True)
            os.unlink(f.name)
            if r.returncode:
                errs.append(f"{nm!r}: JavaScript syntax error: {r.stderr.strip().splitlines()[-1] if r.stderr.strip() else '?'}")
    s = wf.get("settings", {})
    if s.get("executionOrder") != "v1":
        warns.append("settings.executionOrder is not v1")
    return errs, warns

def reachable(wf, start, by):
    seen, stack, out = set(), [start], []
    while stack:
        cur = stack.pop()
        for branches in wf["connections"].get(cur, {}).values():
            for br in branches or []:
                for c in br or []:
                    if c.get("node") in by and c["node"] not in seen:
                        seen.add(c["node"]); out.append(c); stack.append(c["node"])
    return out

def main(argv):
    ready = "--ready" in argv
    files = [a for a in argv if not a.startswith("--")]
    if not files:
        print(__doc__); return 2
    bad = 0
    for f in files:
        errs, warns = lint(f, ready)
        print(f"{'FAIL' if errs else 'OK  '} {f}" + (f" ({len(warns)} warnings)" if warns else ""))
        for e in errs: print(f"  E {e}")
        for w in warns: print(f"  W {w}")
        bad += bool(errs)
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
