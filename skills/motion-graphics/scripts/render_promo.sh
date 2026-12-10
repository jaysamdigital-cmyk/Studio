#!/usr/bin/env bash
# Render the data-driven promo template.
# Usage: render_promo.sh <promo.json> <out.mp4> [extra remotion args]
#   Never overwrites: if out exists, appends _v2, _v3...
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
JSON="$(realpath "$1")"; OUT="$(realpath -m "$2")"; shift 2   # absolute before cd (relative and absolute paths both work)
mkdir -p "$(dirname "$OUT")"
cd "$HERE/template"
[ -d node_modules ] || npm ci --no-audit --no-fund 2>/dev/null || npm install --no-audit --no-fund
base="${OUT%.*}"; ext="${OUT##*.}"; n=2
while [ -e "$OUT" ]; do OUT="${base}_v${n}.${ext}"; n=$((n+1)); done
BROWSER_ARGS=()
if [ -n "${REMOTION_BROWSER:-}" ]; then BROWSER_ARGS=(--browser-executable="$REMOTION_BROWSER")
elif ls -d /opt/pw-browsers/chromium_headless_shell-*/*/chrome-headless-shell >/dev/null 2>&1; then
  BROWSER_ARGS=(--browser-executable="$(ls -d /opt/pw-browsers/chromium_headless_shell-*/*/chrome-headless-shell | head -1)")
fi
npx remotion render src/index.ts Promo "$OUT" --props="$JSON" "${BROWSER_ARGS[@]}" "$@"
