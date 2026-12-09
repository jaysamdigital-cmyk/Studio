#!/usr/bin/env bash
# Smoke-test every skill that can run without accounts or a GPU. Usage: bash tests/run_all.sh [--full]
# --full also runs the slow ones (Blender render, Remotion render, Astro build + QA).
set -u
ROOT=$(cd "$(dirname "$0")/.." && pwd); S=$ROOT/skills
T=$(mktemp -d); cd "$T"; PASS=0; FAIL=0; SKIP=0; FAILED=()
ok()   { echo "PASS  $1"; PASS=$((PASS+1)); }
bad()  { echo "FAIL  $1"; FAIL=$((FAIL+1)); FAILED+=("$1"); }
skip() { echo "SKIP  $1 ($2)"; SKIP=$((SKIP+1)); }
t()    { local name=$1; shift; if "$@" >"$T/$name.log" 2>&1; then ok "$name"; else bad "$name (log: $T/$name.log)"; fi; }
have() { command -v "$1" >/dev/null 2>&1; }
pyhas(){ python3 -c "import $1" 2>/dev/null; }

have ffmpeg && t video-edit bash "$ROOT/tests/test_video_edit.sh" || skip video-edit "no ffmpeg"
if have ffmpeg; then
  ffmpeg -loglevel error -f lavfi -i "sine=f=220:d=4" -f lavfi -i "anoisesrc=d=4:a=0.02" -filter_complex amix=inputs=2 vo.wav
  t audio-post python3 "$S/audio-post/scripts/audio.py" voice vo.wav vo_clean.wav
else skip audio-post "no ffmpeg"; fi
t captions bash -c "python3 '$S/captions/scripts/captions.py' build '$S/captions/fixtures/sample_words.json' caps.ass --style pop --aspect 9:16 && grep -q Dialogue caps.ass"
t brand-kit bash -c "python3 '$S/brand-kit/scripts/brandkit.py' init --name Test --accent '#E4572E' --alt '#2E4057' --out brand.json && python3 '$S/brand-kit/scripts/brandkit.py' export brand.json --outdir brand && test -s brand/brand.css"
t seo-audit bash -c "python3 '$S/seo-audit/scripts/seo_audit.py' '$S/seo-audit/fixtures/bad-site' --site-url https://example.com --out seo; test -s seo/report.md"
t ads-campaigns python3 "$S/ads-campaigns/scripts/ads.py" validate "$S/ads-campaigns/examples/plan.yaml"
t ads-editor python3 "$S/ads-campaigns/scripts/ads.py" editor "$S/ads-campaigns/examples/plan.yaml" --outdir editor
t social-calendar python3 "$S/social-publishing/scripts/social.py" calendar "$S/social-publishing/examples/plan.yaml" --out cal.csv --ics cal.ics
t mcp-config python3 "$S/mcp-setup/scripts/check_mcp.py" "$S/mcp-setup/mcp.json.example"
if have node && node -e "require('playwright')" 2>/dev/null; then
  cp "$S/business-ops/examples/"*.yaml .
  t business-ops-invoice python3 "$S/business-ops/scripts/bizdocs.py" invoice invoice.yaml --out docs
  t business-ops-proposal python3 "$S/business-ops/scripts/bizdocs.py" proposal proposal.yaml --out docs
  t social-graphics node "$S/social-graphics/scripts/render.mjs" --template "$S/social-graphics/templates/announce.html" --data "$S/social-graphics/examples/announce.json" --sizes ig-portrait,story --out sg/announce
  pyhas matplotlib && t analytics-report python3 "$S/analytics-report/scripts/report.py" "$S/analytics-report/examples/report.yaml" --out report || skip analytics-report "no matplotlib"
else skip "pdf/graphics" "node + playwright missing"; fi
(cd "$S/seo-audit/fixtures/bad-site" && exec python3 -m http.server 8871 >/dev/null 2>&1) & SRV=$!; sleep 1
echo http://127.0.0.1:8871/ > urls.txt
t lead-gen python3 "$S/lead-gen/scripts/prospect.py" audit urls.txt --delay 0 --out leads.csv
kill $SRV 2>/dev/null

if [[ "${1:-}" == "--full" ]]; then
  PY=$(bash "$S/blender-3d/scripts/find_blender.sh" 2>/dev/null | tail -1)
  [[ -n "$PY" ]] && t blender-still $PY "$S/blender-3d/scripts/blender_studio.py" still --text TEST --out still.png --samples 8 || skip blender "no Blender/bpy"
  have npx && t motion-graphics bash "$S/motion-graphics/scripts/render_promo.sh" || skip motion-graphics "no node"
fi
echo; echo "passed $PASS, failed $FAIL, skipped $SKIP  (work dir $T)"
[[ $FAIL -eq 0 ]] || { printf '  %s\n' "${FAILED[@]}"; exit 1; }
