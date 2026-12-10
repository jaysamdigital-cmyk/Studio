---
name: hyperframes-house
description: The agency's house HyperFrames template - turns the same promo.json used by motion-graphics (hook, points, stat, cta scenes) into a branded, editable HyperFrames (HTML + GSAP) video project in 9:16, 16:9, 1:1 or 4:5, with brand.json colours/fonts/logo, safe zones, colour-wipe transitions, optional music, editable copy variables, then lint/check/render to a versioned MP4 with a review contact sheet. Use for quick branded social promos and ad variants when an HTML-based pipeline is wanted (no React), or when the client copy must be swappable per render.
---

# HyperFrames house template

```bash
python3 skills/hyperframes-house/scripts/build.py promo.json --out projects/acme_promo \
   --format 9:16 --brand clients/acme/brand.json [--music assets/track.mp3 --music-volume 0.5]
bash skills/hyperframes-house/scripts/render.sh projects/acme_promo --quality draft --name acme_promo
# final: --quality delivery ; copy variants without rebuilding:
bash skills/hyperframes-house/scripts/render.sh projects/acme_promo --name acme_promo_b \
   --variables '{"s1_text":"New hook line","s4_text":"Order today"}'
```

**Spec** (`examples/promo.json`, same as motion-graphics): `format`, optional `brand` block, `scenes`:
`hook {text, accent?}` · `points {title?, items[]}` · `stat {value, prefix?, suffix?, label}` · `cta {text, sub?}`.
Colours from brand.json (`bg`, `ink`, `accent`, `alt`, …); font = `fonts.display` if HyperFrames bundles it (Inter, Montserrat, Outfit…) or `brand.fontFile` (copied in, `@font-face`). Logo copied to assets and shown on the CTA.

**What build.py guarantees** (HyperFrames contract): one composition per scene in `compositions/`, each with its own paused GSAP timeline registered on `window.__timelines`; every timed element has `class="clip"` + `data-start`/`data-duration`; scenes overlap 0.4 s with a clip-path colour wipe; hold times follow motion-craft (0.5 s + 0.3 s/word); text inside the 80% title-safe width (`fit_px`); 9:16 keeps content above the bottom fifth (bottom padding 22%) and off the right edge (10% side padding); GSAP 3.14.2 vendored locally (CDNs may be blocked; cached in `.cache/`, gitignored). Refuses to write into a non-empty folder without `--force`.

**Editable copy:** `data-composition-variables` on index.html — `sN_text` (hook/CTA), `sN_label` (stat), `sN_sub` (CTA line 2). Plain text uses `data-var-text`; the hook's per-word animation rebuilds its spans in JS (a `data-var-text` on the split heading would duplicate it, found in review). Note for HyperFrames 0.10.x: inside a scene, `getVariables()` only returns that scene's scope, so the template also merges the global `--variables` map.

**render.sh:** telemetry off (`DO_NOT_TRACK=1`, `HYPERFRAMES_NO_TELEMETRY=1`), pinned `hyperframes@0.10.29`, `lint` → `check --json` (stops on errors) → render to `renders/<name>_vN.mp4` (never overwrites) → 9-frame contact sheet in `renders/<name>_vN_review/`. Look at the sheet and score it out of 10 before delivery.

Then: SFX/music mix with `audio-post`, export per platform with `video-edit export`. For bespoke HyperFrames work beyond these four scenes, see `third_party/skills/hyperframes*` (official skills).

## Tested
Ubuntu, Node 22, Chromium headless shell, CPU only: 4-scene 12.4 s 9:16 and 16:9 promos render at draft quality in ~25 s. Review found and fixed: duplicated hook text (data-var-text on split words), CLI variable overrides not reaching scene scripts, double word gaps, small landscape list. Override test (`s1_text`, `s3_label`) renders the new copy.
