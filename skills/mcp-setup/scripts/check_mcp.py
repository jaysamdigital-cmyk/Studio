#!/usr/bin/env python3
"""check_mcp.py [path/.mcp.json] - lint an MCP config before use.

Fails on: inline secrets (values that look like keys instead of ${VAR} references), unpinned packages
(npx/uvx without a version), http (non-TLS) remote URLs. Warns on servers not in the vetted list
and on env vars referenced but not set in this shell.
"""
import json
import os
import re
import sys

VETTED = {"playwright", "blender", "cloudflare", "cloudflare-docs", "n8n", "figma", "google-ads", "meta-ads", "notion", "github", "remotion"}
SECRETISH = re.compile(r"(key|token|secret|password|pat)$", re.I)
path = sys.argv[1] if len(sys.argv) > 1 else ".mcp.json"
cfg = json.load(open(path))["mcpServers"]
err = 0
for name, s in cfg.items():
    def bad(msg):
        global err; err += 1; print(f"ERROR {name}: {msg}")
    if name not in VETTED:
        print(f"WARN  {name}: not in the vetted list (docs/ecosystem.md); review licence, code and telemetry first")
    url = s.get("url")
    if url and not url.startswith("https://"):
        bad(f"remote URL is not HTTPS: {url}")
    if s.get("command") in ("npx", "uvx", "pipx", "bunx"):
        pkg = next((a for a in s.get("args", []) if not a.startswith("-")), "")
        if not re.search(r"(@\d|==\d)", pkg):
            bad(f"package '{pkg}' is not pinned to a version")
    for k, v in (s.get("env") or {}).items():
        if SECRETISH.search(k) and v and not re.fullmatch(r"\$\{\w+\}", v):
            bad(f"{k} holds an inline value; use ${{{k}}} and export it in your shell / secret manager")
        m = re.fullmatch(r"\$\{(\w+)\}", v or "")
        if m and m.group(1) not in os.environ:
            print(f"WARN  {name}: ${m.group(1)} not set in this shell")
    for h, v in (s.get("headers") or {}).items():
        if not re.search(r"\$\{\w+\}", v):
            bad(f"header {h} holds an inline value")
print(f"{len(cfg)} servers, {err} errors"); sys.exit(1 if err else 0)
