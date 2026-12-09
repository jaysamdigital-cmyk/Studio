#!/usr/bin/env python3
"""fetch_ambientcg.py - search and download CC0 PBR materials from ambientCG (no account, no attribution required).

  python3 fetch_ambientcg.py search "brick" [--limit 10]
  python3 fetch_ambientcg.py get Bricks076C --res 2K --fmt JPG --out textures/

Then: blender_studio.py pbr --maps textures/Bricks076C_2K-JPG --out preview_v1.png
UNTESTED from the build sandbox (ambientcg.com blocked there); API per ambientCG v2 docs. Record the asset id in CREDITS.md (licence CC0).
"""
import argparse
import io
import sys
import zipfile
from pathlib import Path

import requests

API = "https://ambientcg.com/api/v2/full_json"
UA = {"User-Agent": "studio-skills/1.0"}


def search(a):
    r = requests.get(API, params={"q": a.query, "type": "Material", "limit": a.limit, "sort": "Popular"}, headers=UA, timeout=30)
    r.raise_for_status()
    for x in r.json().get("foundAssets", []):
        print(f"{x['assetId']:24} {x.get('displayName', '')}  https://ambientcg.com/view?id={x['assetId']}")


def get(a):
    name = f"{a.asset}_{a.res}-{a.fmt}"
    r = requests.get("https://ambientcg.com/get", params={"file": name + ".zip"}, headers=UA, timeout=300)
    r.raise_for_status()
    if "zip" not in r.headers.get("Content-Type", "") and not r.content[:2] == b"PK":
        sys.exit(f"not a zip (check asset id/resolution): {r.text[:200]}")
    out = Path(a.out) / name; out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        for m in z.namelist():
            if m.endswith("/") or ".." in m or m.startswith("/"):
                continue   # no path traversal
            (out / Path(m).name).write_bytes(z.read(m))
    print(f"-> {out}  (CC0, https://ambientcg.com/view?id={a.asset})")


p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
s = p.add_subparsers(dest="cmd", required=True)
x = s.add_parser("search"); x.add_argument("query"); x.add_argument("--limit", type=int, default=10); x.set_defaults(fn=search)
x = s.add_parser("get"); x.add_argument("asset"); x.add_argument("--res", default="2K", choices=["1K", "2K", "4K", "8K"])
x.add_argument("--fmt", default="JPG", choices=["JPG", "PNG"]); x.add_argument("--out", default="textures"); x.set_defaults(fn=get)
a = p.parse_args(); a.fn(a)
