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
t captions-fit python3 - "$S/captions/scripts" <<'PY'
# long words must not overflow a 9:16 pop line (WrapStyle 2 never wraps), and "pre" + "-ground" must rejoin
import json, re, subprocess, sys
words, t = [], 0.0
for w in "pre -ground coffee does more than any expensive machine. Unbelievably extraordinary craftsmanship.".split():
    words.append({"text": w, "start": t, "end": t + 0.3}); t += 0.32
json.dump({"words": words}, open("fit.json", "w"))
subprocess.run([sys.executable, sys.argv[1] + "/captions.py", "build", "fit.json", "fit.ass", "--style", "pop", "--aspect", "9:16"], check=True)
lines = {re.sub(r"\{[^}]*\}", "", l.split(",", 9)[9]).strip() for l in open("fit.ass") if l.startswith("Dialogue")}
assert all(len(l) <= 16 or " " not in l for l in lines), lines
assert any("pre-ground" in l for l in lines) and not any(l.startswith("-") for l in lines), lines
PY
t tts-pause-tag python3 - "$S/voiceover/scripts/tts.py" <<'PY'
import re, sys
pat = re.search(r'PAUSE = re.compile\((r".*?"), re.I\)', open(sys.argv[1]).read()).group(1)
P = re.compile(eval(pat), re.I)
assert P.split("a [pause] b [pause 1.2] c") == ["a ", None, " b ", "1.2", " c"]   # a bare tag is a pause, not words to read aloud
PY
t brand-kit bash -c "python3 '$S/brand-kit/scripts/brandkit.py' init --name Test --accent '#E4572E' --alt '#2E4057' --out brand.json && python3 '$S/brand-kit/scripts/brandkit.py' export brand.json --outdir brand && test -s brand/brand.css"
t seo-audit bash -c "python3 '$S/seo-audit/scripts/seo_audit.py' '$S/seo-audit/fixtures/bad-site' --site-url https://example.com --out seo; test -s seo/report.md"
t ads-campaigns python3 "$S/ads-campaigns/scripts/ads.py" validate "$S/ads-campaigns/examples/plan.yaml"
t ads-editor python3 "$S/ads-campaigns/scripts/ads.py" editor "$S/ads-campaigns/examples/plan.yaml" --outdir editor
t social-calendar python3 "$S/social-publishing/scripts/social.py" calendar "$S/social-publishing/examples/plan.yaml" --out cal.csv --ics cal.ics
t skill-frontmatter python3 - "$ROOT" <<'PY'
import sys, pathlib, re
root = pathlib.Path(sys.argv[1]); bad = []
for f in sorted(list(root.glob("skills/*/SKILL.md")) + list(root.glob("third_party/skills/*/SKILL.md"))):
    m = re.match(r"---\n(.*?)\n---", f.read_text(), re.S)
    name = re.search(r"^name:\s*(\S+)", m.group(1), re.M) if m else None
    desc = re.search(r"^description:\s*(.+)", m.group(1), re.M) if m else None
    if not (name and desc and name.group(1) == f.parent.name): bad.append(str(f))
missing = [d for d in list(root.glob("skills/*/")) + list(root.glob("third_party/skills/*/")) if not (d / "SKILL.md").exists()]
print("checked", len(list(root.glob("skills/*/SKILL.md"))) + len(list(root.glob("third_party/skills/*/SKILL.md"))), "bad", bad, "missing", missing)
sys.exit(1 if bad or missing else 0)
PY
python3 - <<'PY'
import json
w=[]; t=1.0
for s in ["So welcome back.", "Why do most brands waste half their budget?", "It comes down to three mistakes.", "Target one customer, not everyone.", "Send traffic to a page that matches the ad.", "Judge ads after fifty conversions, not two days.", "Thanks for watching."]:
    for x in s.split(): w.append({"text": x, "start": round(t, 2), "end": round(t + 0.3, 2)}); t += 0.37
    t += 0.5
json.dump({"words": w}, open("lts_words.json", "w"))
PY
t hyperframes-build bash -c "python3 '$S/hyperframes-house/scripts/build.py' '$S/hyperframes-house/examples/promo.json' --out hfb --format 1:1 && test -s hfb/index.html && ! grep -q 'data-var-text=\"s1_text' hfb/compositions/s1-hook.html && ! grep -q 's1-text .w' hfb/compositions/s1-hook.html"
have node && python3 -c "import PIL" 2>/dev/null && t hyperframes-ui bash -c "python3 '$S/hyperframes-house/scripts/build.py' '$S/hyperframes-house/examples/product_demo.json' --out hfui && grep -q 'id=\"s2-cam\"' hfui/compositions/s2-ui.html && grep -q 'x: ' hfui/compositions/s2-ui.html && ! grep -q 's2-cur\", {left' hfui/compositions/s2-ui.html"
t email-build bash -c "python3 '$S/email-marketing/scripts/email_tool.py' build '$S/email-marketing/examples/promo.yaml' --brand brand.json --out em && python3 '$S/email-marketing/scripts/email_tool.py' lint em/promo.html --site northfield.coffee"
t email-auth bash -c "python3 '$S/email-marketing/scripts/email_tool.py' auth northfield.example --records '$S/email-marketing/fixtures/dns_good.json' && ! python3 '$S/email-marketing/scripts/email_tool.py' auth oldshop.example --records '$S/email-marketing/fixtures/dns_bad.json'"
t gigpack bash -c "python3 '$S/lead-gen/scripts/gigpack.py' build '$S/lead-gen/examples/gigs.yaml' --out gp && grep -q 'I will' gp/fiverr.md && test -s gp/gigs.csv && sed 's/3d visualization]/3d product visualization]/' '$S/lead-gen/examples/gigs.yaml' > bad.yaml && ! python3 '$S/lead-gen/scripts/gigpack.py' lint bad.yaml"
t local-seo bash -c "E='$S/seo-audit/examples/local'; L='$S/seo-audit/scripts/local_seo.py'; python3 \$L nap \$E/business.yaml \$E/citations.csv --out nap.json | grep -q '3/6' && python3 \$L schema \$E/business.yaml --out lschema >/dev/null && python3 -c \"import json; assert json.load(open('lschema/leeds.jsonld'))['address']['postalCode']=='LS2 7DJ'\" && python3 \$L pages \$E/business.yaml \$E/site --out pages.json | grep -q 'doorway' && python3 \$L report \$E/business.yaml --nap nap.json --pages pages.json --out lseo.md >/dev/null && grep -q 'Top 5 fixes' lseo.md"
have node && t meta-capi node "$S/ads-campaigns/capi-worker/test/worker.test.mjs"
have node && t google-ads-scripts bash -c "cd '$S/ads-campaigns/google-ads-scripts' && node test_harness.mjs"
have node && t n8n-code node "$S/n8n-workflows/test/code.test.mjs"
t n8n-lint bash -c "python3 '$S/n8n-workflows/scripts/lint_workflow.py' '$S/n8n-workflows/workflows/'*.json && ! python3 '$S/n8n-workflows/scripts/lint_workflow.py' --ready '$S/n8n-workflows/workflows/lead-intake.json' >/dev/null && python3 -c \"import json,sys; w=json.load(open(sys.argv[1])); w['nodes'][1]['parameters']['jsCode']='const t = \\'xoxb-1234567890-abcdefghijkl\\'; return [];'; w['connections']['Valid?']['main'][0].append({'node':'Gone','type':'main','index':0}); json.dump(w,open('bad.json','w'))\" '$S/n8n-workflows/workflows/lead-intake.json' && ! python3 '$S/n8n-workflows/scripts/lint_workflow.py' bad.json > bad.log && grep -q 'Slack token' bad.log && grep -q 'unknown node' bad.log"
python3 -c "import PIL, yaml" 2>/dev/null && t image-gen-log bash -c "A='python3 $S/image-gen/scripts/ai_asset_log.py'; python3 -c \"from PIL import Image; from PIL.PngImagePlugin import PngInfo as P; import os; os.makedirs('ig/d',exist_ok=True); Image.new('RGB',(8,8)).save('ig/d/a.png'); i=P(); i.add_text('XMP','trainedAlgorithmicMedia'); Image.new('RGB',(8,8),(9,9,9)).save('ig/d/b.png',pnginfo=i)\" && \$A add ig/d/a.png --log ig/log.csv --client t --provider openai --model gpt-image --realistic --real-person | grep -q 'label required' && ! \$A check ig/d --log ig/log.csv > ig/c.txt && grep -q 'UNLOGGED b.png' ig/c.txt && \$A add ig/d/b.png --log ig/log.csv --client t --provider bfl --model flux --no-eu >/dev/null && \$A check ig/d --log ig/log.csv | grep -q PASS && \$A estimate gpt-image-high --images 2 | grep -q 'approval'" || skip image-gen-log "needs Pillow + PyYAML"
if [ -n "${N8N_HOME:-}" ]; then t n8n-schema node "$S/n8n-workflows/scripts/validate_n8n.cjs" "$S/n8n-workflows/workflows/"*.json; t n8n-live node "$S/n8n-workflows/test/n8n_live.mjs"; else skip n8n-live "set N8N_HOME to an n8n install"; fi
python3 -c "import numpy, PIL" 2>/dev/null && t illustration bash -c "python3 '$ROOT/third_party/vendor/claude-drawing/examples/moon_river.py' ink.png --stages inkst/ && test -s ink.png && ls inkst/*.png >/dev/null"
t diagram-selfcheck python3 "$ROOT/third_party/skills/diagram-design/scripts/self_check.py" "$ROOT/third_party/skills/diagram-design/assets/example-architecture.html"
if have gs && have pdffonts && have npx && python3 -c "import pypdf" 2>/dev/null; then
  sed -e 's/{{name}}/Test Name/;s/{{role}}/Role/;s/{{email}}/a@example.com/;s/{{phone}}/0000/;s/{{web}}/example.com/' "$S/print-ready/templates/business-card.html" > card.html
  t print-ready bash -c "python3 '$S/print-ready/scripts/printpdf.py' build card.html --size bc-uk --out card.pdf --marks --cmyk && python3 '$S/print-ready/scripts/printpdf.py' check card.pdf --size bc-uk && python3 '$S/print-ready/scripts/printpdf.py' build card.html --size bc-uk --out rgb.pdf && python3 '$S/print-ready/scripts/printpdf.py' check rgb.pdf --size bc-uk | grep -q 'WARN  colour'"
else skip print-ready "needs ghostscript, poppler-utils, pypdf, node"; fi
t shorts-find bash -c "python3 '$S/longform-to-shorts/scripts/shorts.py' find lts_words.json --count 2 --min 5 --max 12 --out moments.json && python3 -c \"import json; m=json.load(open('moments.json')); assert m and not any('Thanks' in x['text'] or 'welcome' in x['text'] for x in m), m\""
t sfx-library python3 -c "import json; d=json.load(open('$S/audio-post/sfx/library.json')); import os; assert len(d['sounds'])>=100 and all(os.path.exists(os.path.join('$S/audio-post/sfx', s['file'])) for s in d['sounds'])"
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
  [[ -n "$PY" ]] && t blender-still $PY "$S/blender-3d/scripts/blender_studio.py" still --out still.png --samples 4 --width 320 --height 240 || skip blender "no Blender/bpy"
  if [[ -n "$PY" ]]; then
    mkdir -p pbrset && python3 -c "from PIL import Image; import numpy as n; [Image.fromarray((n.random.rand(256,256,3)*255).astype('uint8')).save(f'pbrset/T_{k}.jpg') for k in ('Color','NormalGL','Roughness')]"
    t blender-pbr $PY "$S/blender-3d/scripts/blender_studio.py" pbr --maps pbrset --out pbr.png --width 320 --height 240 --samples 4
  fi
  MPY=${MANIM_PYTHON:-$HOME/.venvs/manim/bin/python}
  [[ -x "$MPY" ]] && t manim-explainer $MPY "$S/manim-explainer/scripts/explainer.py" "$S/manim-explainer/examples/spec.json" --out manim.mp4 --quality l || skip manim-explainer "no manim venv (set MANIM_PYTHON)"
  VPY=${VISION_PYTHON:-$HOME/.venvs/vision/bin/python}
  if [[ -x "$VPY" ]] && "$VPY" -c "import cv2, rembg" 2>/dev/null; then
    "$VPY" -c "from skimage import data; from PIL import Image; Image.fromarray(data.coffee()).save('cup.png'); Image.fromarray(data.astronaut()).save('face.png')"
    t cutout bash -c "'$VPY' '$S/cutout/scripts/cutout.py' image cup.png --out cut --square --size 600 --bg '#FFFFFF' --shadow && test -s cut/cup_cutout.png"
    ffmpeg -v error -y -f lavfi -i color=c=gray:s=1280x720:r=25:d=4 -loop 1 -t 4 -i face.png -filter_complex "[1]scale=300:-1[f];[0][f]overlay=x='100+t*200':y=200" -t 4 -pix_fmt yuv420p mov.mp4
    t speaker-track bash -c "'$VPY' '$S/longform-to-shorts/scripts/track.py' auto mov.mp4 mov_916.mp4 && python3 -c \"import json; d=json.load(open('mov_916.track.json')); assert d['face_coverage']>0.9 and d['samples'][-1]['cx']>d['samples'][0]['cx']+300, d['face_coverage']\""
  else skip cutout+speaker-track "no vision venv (set VISION_PYTHON)"; fi
  APY=${AUDIO_PYTHON:-$HOME/.venvs/audio/bin/python}
  if [[ -x "$APY" ]] && "$APY" -c "import kokoro_onnx, faster_whisper" 2>/dev/null; then
    t voiceover-roundtrip bash -c "'$APY' '$S/voiceover/scripts/tts.py' say 'Fresh coffee at your door in two days.' --out kvo.wav --voice af_heart --words && python3 -c \"import json; w=' '.join(x['text'] for x in json.load(open('kvo.words.json'))['words']).lower(); assert 'coffee' in w and 'door' in w, w\""
  else skip voiceover "no audio venv (set AUDIO_PYTHON)"; fi
  SPY=${STEMS_PYTHON:-$HOME/.venvs/stems/bin/python}
  if [[ -x "$SPY" ]] && "$SPY" -c "import demucs, soundfile" 2>/dev/null; then
    ffmpeg -v error -y -f lavfi -i "sine=f=440:d=4" -f lavfi -i "anoisesrc=d=4:a=0.05" -filter_complex amix=2 -ac 2 -ar 44100 tone.wav
    t stems bash -c "'$SPY' '$S/audio-post/scripts/stems.py' split tone.wav --two vocals --out st && test -s st/tone/no_vocals.wav"
  else skip stems "no stems venv (set STEMS_PYTHON)"; fi
  if have npx; then
    mkdir -p site && tar -C "$ROOT/skills/web-build/template" --exclude node_modules --exclude dist --exclude .astro -cf - . | tar -C site -xf -
    python3 -c "import json; p='site/src/site.json'; d=json.load(open(p)); d['analytics'].update(ga4='G-TEST', metaPixel='123', plausibleDomain='example.com'); json.dump(d, open(p, 'w'))"
    t web-consent bash -c "cd site && npm ci --no-audit --no-fund >/dev/null 2>&1 && npm run build >/dev/null 2>&1 && test -s dist/privacy/index.html && test -s dist/cookies/index.html && test -s dist/vendor/draco/draco_decoder.wasm && NODE_PATH=\$(npm root -g) node '$ROOT/skills/web-build/scripts/consent_check.cjs' dist --port 8890"
  fi
  have npx && t hyperframes-house bash -c "python3 '$S/hyperframes-house/scripts/build.py' '$S/hyperframes-house/examples/promo.json' --out hfh && bash '$S/hyperframes-house/scripts/render.sh' hfh --quality draft --name t && ls hfh/renders/t_v1.mp4" || skip hyperframes-house "no node"
  have npx && t motion-graphics bash "$S/motion-graphics/scripts/render_promo.sh" "$S/motion-graphics/template/src/promo.json" promo.mp4 --frames=0-20 || skip motion-graphics "no node"
fi
echo; echo "passed $PASS, failed $FAIL, skipped $SKIP  (work dir $T)"
[[ $FAIL -eq 0 ]] || { printf '  %s\n' "${FAILED[@]}"; exit 1; }
