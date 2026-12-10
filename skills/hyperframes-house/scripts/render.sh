#!/usr/bin/env bash
# Check, render (never overwriting) and review a HyperFrames project. Telemetry off, CLI pinned.
# Usage: render.sh <project_dir> [--quality draft|looks|delivery] [--name client_promo] [extra hyperframes render args]
set -euo pipefail
export DO_NOT_TRACK=1 HYPERFRAMES_NO_TELEMETRY=1 HYPERFRAMES_SKIP_SKILLS=1
HF="npx -y hyperframes@0.10.29"
DIR=$(cd "$1" && pwd); shift; Q=delivery; NAME=$(basename "$DIR")
while [[ $# -gt 0 ]]; do case $1 in --quality) Q=$2; shift 2;; --name) NAME=$2; shift 2;; *) break;; esac; done
cd "$DIR"
$HF lint
$HF check --json > .check.json 2>/dev/null || true
python3 - <<'PY'
import json, sys
d = json.load(open(".check.json")); errs = []
for k in ("lint", "runtime", "layout", "contrast", "craft", "motion", "audio"):
    for f in (d.get(k) or {}).get("findings", []):
        if f.get("severity") in ("error", "warning"):
            errs.append(f"{f['severity']:7} {k}: {f.get('code')} {f.get('message', '')[:140]}")
print("\n".join(errs) or "check: clean")
sys.exit(1 if any(e.startswith("error") for e in errs) else 0)
PY
mkdir -p renders; v=1; while [[ -e "renders/${NAME}_v$v.mp4" ]]; do v=$((v+1)); done
OUT="renders/${NAME}_v$v.mp4"
$HF render -o "$OUT" -q "$Q" "$@"
python3 "$(dirname "$0")/../../video-edit/scripts/vid.py" thumbs "$OUT" "renders/${NAME}_v${v}_review" --count 9 >/dev/null 2>&1 || true
echo "Rendered $DIR/$OUT  (review sheet: renders/${NAME}_v${v}_review/contact_sheet.jpg)"
